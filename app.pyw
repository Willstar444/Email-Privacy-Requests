"""Privacy Requests - finds companies in a Google Takeout Gmail .mbox file and
opens a separate Australian Privacy Act request email (in Gmail, in Chrome)
for each ticked company. Nothing is sent by this app and no login is used."""
import json, os, queue, re, shutil, subprocess, sys, threading, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog
from collections import Counter
from datetime import date
from email.parser import BytesHeaderParser
from email.header import decode_header, make_header
from email.utils import getaddresses, parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote

APP = "Privacy Requests"
VERSION = "1.1"
FONT = {"win32": "Segoe UI", "darwin": "Helvetica Neue"}.get(sys.platform, "DejaVu Sans")
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "PrivacyRequests_data"
BATCH = 10          # emails opened per click
DAILY = 50          # emails opened per day

BG, PANEL, FG, DIM, ACC, WARN = "#1e1f22", "#2b2d31", "#e6e6e6", "#8a8f98", "#3b5b8a", "#d9a441"

COLS = ["tick", "name", "addr", "n", "first", "last", "cust", "status"]
HEAD = {"tick": "✓", "name": "Company", "addr": "Email to", "n": "Emails",
        "first": "First", "last": "Last", "cust": "Customer", "status": "Status"}
WIDTH = {"tick": 40, "name": 220, "addr": 260, "n": 75, "first": 110, "last": 110, "cust": 95, "status": 120}
TIPS = {
    "tick": "Tick the companies to email. Click a box to tick / untick.",
    "name": "Company name put in the email. Double-click to change it.",
    "addr": "Where the email goes (their reply-to or sender address).\n"
            "'add address' = they only use no-reply addresses, which bounce.\n"
            "Find the privacy email in their privacy policy, then double-click to type it.",
    "n": "How many emails you got from them. More = you dealt with them more.",
    "first": "Date of their first email to you.",
    "last": "Date of their latest email to you. Old date = you've stopped using them.",
    "cust": "✓ = an order, receipt, invoice, booking, account or welcome email was found,\n"
            "so they likely hold your name, address or payment details.",
    "status": "'Opened' + date = the email was opened in Gmail for you to send.",
}

MULTI = {"com.au", "net.au", "org.au", "edu.au", "gov.au", "asn.au", "id.au", "co.uk", "org.uk",
         "co.nz", "net.nz", "org.nz", "com.sg", "co.jp", "com.hk", "co.za", "com.br", "co.in"}
PERSONAL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com",
            "yahoo.com", "yahoo.com.au", "icloud.com", "me.com", "mac.com", "bigpond.com",
            "bigpond.net.au", "optusnet.com.au", "iinet.net.au", "tpg.com.au", "aol.com",
            "protonmail.com", "proton.me", "gmx.com", "outlook.com.au", "hotmail.com.au"}
NOREPLY = re.compile(r"(no[-_.]?reply|do[-_.]?not[-_.]?reply|mailer-daemon|bounce|postmaster|notification)", re.I)
CUSTOMER = re.compile(r"(order|receipt|invoice|purchase|payment|booking|confirm|your account|welcome|"
                      r"verify|shipped|delivery|dispatched|subscription|registration)", re.I)
SEP = re.compile(rb"^From \S+\s+\w{3} \w{3} ")
EMAIL_OK = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

DEFAULT_TEMPLATE = """Subject: Privacy Act request - personal information linked to this email address

Hello {company} Privacy Officer,

I have dealt with {company} using the email address this message is sent from.

1. Under Australian Privacy Principle 12 of the Privacy Act 1988 (Cth), please send me a list of all the personal information you hold that is linked to this email address.

2. After sending me that list, please delete all of that personal information (Australian Privacy Principle 11.2) and email me back to confirm it has been deleted.

3. If there is any information you have to keep, please tell me what it is, why you have to keep it, and how long you will keep it for.

Thank you
"""


def dec(s):
    try:
        return str(make_header(decode_header(s or "")))
    except Exception:
        return s or ""


def base_domain(d):
    p = d.lower().strip(". >").split(".")
    if len(p) >= 3 and ".".join(p[-2:]) in MULTI:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def nice(iso):
    if not iso:
        return ""
    return date.fromisoformat(iso).strftime("%d %b %Y").lstrip("0")


def scan_mbox(path, prog):
    """Reads headers only, streaming, so multi-GB files are fine."""
    g = {}
    hp = BytesHeaderParser()
    count = 0

    def handle(raw):
        nonlocal count
        count += 1
        if count % 2000 == 0:
            prog(count)
        try:
            m = hp.parsebytes(raw)
        except Exception:
            return
        labels = [x.strip().lower() for x in dec(m.get("X-Gmail-Labels", "")).split(",")]
        if "sent" in labels or "spam" in labels:
            return
        frm = getaddresses([dec(m.get("From", ""))])
        if not frm or "@" not in frm[0][1]:
            return
        name, addr = frm[0][0].strip().strip('"'), frm[0][1].strip().lower()
        dom = base_domain(addr.split("@")[1])
        if dom in PERSONAL or "." not in dom:
            return
        e = g.setdefault(dom, {"names": Counter(), "reply": Counter(), "from": Counter(),
                               "n": 0, "first": None, "last": None, "cust": False})
        e["n"] += 1
        if name and "@" not in name:
            e["names"][re.sub(r"\s+via\s+.*$", "", name, flags=re.I)] += 1
        if not NOREPLY.search(addr):
            e["from"][addr] += 1
        for _, ra in getaddresses([dec(m.get("Reply-To", ""))]):
            ra = ra.strip().lower()
            if "@" in ra and not NOREPLY.search(ra) and base_domain(ra.split("@")[1]) not in PERSONAL:
                e["reply"][ra] += 1
        try:
            d = parsedate_to_datetime(m.get("Date")).date().isoformat()
            e["first"] = min(e["first"] or d, d)
            e["last"] = max(e["last"] or d, d)
        except Exception:
            pass
        if CUSTOMER.search(dec(m.get("Subject", ""))):
            e["cust"] = True

    with open(path, "rb") as f:
        buf, in_head, started, prev_blank = [], False, False, True
        for line in f:
            blank = line in (b"\n", b"\r\n")
            if prev_blank and line.startswith(b"From ") and SEP.match(line):
                prev_blank = False
                if buf:
                    handle(b"".join(buf))
                buf, in_head, started = [], True, True
                continue
            prev_blank = blank
            if in_head:
                if line in (b"\n", b"\r\n"):
                    in_head = False
                else:
                    buf.append(line)
        if buf:
            handle(b"".join(buf))
    prog(count)

    out = {}
    for dom, e in g.items():
        addr = (e["reply"].most_common(1) or e["from"].most_common(1) or [("", 0)])[0][0]
        name = e["names"].most_common(1)[0][0] if e["names"] else dom.split(".")[0].capitalize()
        out[dom] = {"name": name, "addr": addr, "n": e["n"], "first": e["first"],
                    "last": e["last"], "cust": e["cust"]}
    return out, count


class Tip:
    def __init__(self, root):
        self.root, self.win, self.text = root, None, None

    def show(self, text, x, y):
        if text == self.text and self.win:
            return
        self.hide()
        self.text = text
        self.win = tk.Toplevel(self.root)
        self.win.wm_overrideredirect(True)
        self.win.configure(bg=ACC)
        tk.Label(self.win, text=text, bg=PANEL, fg=FG, justify="left", padx=8, pady=5,
                 font=(FONT, 9)).pack(padx=1, pady=1)
        self.win.geometry(f"+{x + 14}+{y + 16}")

    def hide(self):
        if self.win:
            self.win.destroy()
        self.win = self.text = None

    def attach(self, w, text):
        w.bind("<Enter>", lambda e: self.show(text, e.x_root, e.y_root), add="+")
        w.bind("<Leave>", lambda e: self.hide(), add="+")


class App:
    def __init__(self, root):
        self.root = root
        DATA.mkdir(parents=True, exist_ok=True)
        self.tpl_path = DATA / "template.txt"
        if not self.tpl_path.exists():
            self.tpl_path.write_text(DEFAULT_TEMPLATE, encoding="utf-8")
        self.set_path = DATA / "settings.json"
        self.co_path = DATA / "companies.json"
        self.settings = self.load(self.set_path, {})
        self.rows = self.load(self.co_path, {})
        for r in self.rows.values():
            r["tick"] = False
        self.sort_col, self.sort_rev = None, False
        self.order = sorted(self.rows, key=lambda d: (not self.rows[d]["cust"], -self.rows[d]["n"]))
        self.q = queue.Queue()
        self.drag = None
        self.tip = Tip(root)
        self.style()
        self.build()
        self.refresh()
        self.msg("Open your Google Takeout .mbox file" if not self.rows else "Ready")

    # ---------- storage ----------
    def load(self, p, default):
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return default

    def save(self):
        keep = {d: {k: v for k, v in r.items() if k != "tick"} for d, r in self.rows.items()}
        self.co_path.write_text(json.dumps(keep, indent=1), encoding="utf-8")
        self.set_path.write_text(json.dumps(self.settings, indent=1), encoding="utf-8")

    def today_count(self):
        if self.settings.get("day") != date.today().isoformat():
            self.settings["day"], self.settings["today"] = date.today().isoformat(), 0
        return self.settings["today"]

    # ---------- look ----------
    def style(self):
        self.root.configure(bg=BG)
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor="#3a3d42",
                    lightcolor=PANEL, darkcolor=PANEL,
                    focuscolor=BG, font=(FONT, 10))
        s.configure("TButton", background=PANEL, foreground=FG, padding=(10, 4), borderwidth=1)
        s.map("TButton", background=[("pressed", ACC), ("active", "#3a3d42")],
              foreground=[("active", FG)])
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                    rowheight=24, borderwidth=0)
        s.map("Treeview", background=[("selected", ACC)], foreground=[("selected", FG)])
        s.configure("Treeview.Heading", background="#26282c", foreground=FG, relief="flat",
                    font=(FONT, 10, "bold"))
        s.map("Treeview.Heading", background=[("active", "#34373c")], foreground=[("active", FG)])
        for o in ("Vertical", "Horizontal"):
            s.configure(f"{o}.TScrollbar", background="#3a3d42", troughcolor=BG, arrowcolor=FG,
                        bordercolor=BG, lightcolor="#3a3d42", darkcolor="#3a3d42")
            s.map(f"{o}.TScrollbar", background=[("active", "#4a4e55")])
        s.configure("TLabel", background=BG, foreground=FG)
        s.configure("Dim.TLabel", background=BG, foreground=DIM)

    def build(self):
        self.root.title(f"{APP} v{VERSION}")
        self.root.geometry("1060x640")
        self.root.minsize(900, 400)
        try:
            if sys.platform == "win32":
                self.root.iconbitmap(str(HERE / "PrivacyRequests.ico"))
            else:
                self._icon = tk.PhotoImage(file=str(HERE / "PrivacyRequests.png"))
                self.root.iconphoto(True, self._icon)
        except Exception:
            pass

        bar = ttk.Frame(self.root, padding=(8, 8, 8, 4))
        bar.pack(fill="x")
        buttons = [
            ("Open .mbox", self.open_mbox,
             "Pick the .mbox file from Google Takeout.\nIt's read on this PC only – nothing is uploaded."),
            ("Tick all", lambda: self.tick_all(True), "Tick every company in the list."),
            ("Untick all", lambda: self.tick_all(False), "Untick every company."),
            ("Send ticked", self.send,
             f"Opens one Gmail email per ticked company in Chrome.\n"
             f"{BATCH} per click, {DAILY} a day, so Gmail doesn't see it as bulk mail.\n"
             f"Nothing is sent until you press Send on each one."),
        ]
        for text, cmd, tip in buttons:
            b = ttk.Button(bar, text=text, command=cmd)
            b.pack(side="left", padx=(0, 6))
            self.tip.attach(b, tip)
        v = ttk.Label(bar, text=f"v{VERSION}", style="Dim.TLabel")
        v.pack(side="right")
        self.tip.attach(v, "App version.")

        mid = ttk.Frame(self.root, padding=(8, 0, 8, 0))
        mid.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(mid, columns=COLS, show="headings", selectmode="browse")
        for c in COLS:
            self.tree.heading(c, text=HEAD[c], anchor="center" if c in ("tick", "n", "cust") else "w")
            self.tree.column(c, width=WIDTH[c], minwidth=WIDTH[c], stretch=(c == "name"),
                             anchor="center" if c in ("tick", "n", "cust") else "w")
        disp = [c for c in self.settings.get("cols", COLS) if c in COLS]
        if "tick" not in disp:
            disp.insert(0, "tick")
        self.tree["displaycolumns"] = disp
        self.tree.tag_configure("sent", foreground=DIM)
        self.tree.tag_configure("noaddr", foreground=WARN)
        ys = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        xs = ttk.Scrollbar(mid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)
        self.tree.bind("<ButtonPress-1>", self.press)
        self.tree.bind("<ButtonRelease-1>", self.release)
        self.tree.bind("<Double-1>", self.edit)
        self.tree.bind("<Button-3>", self.head_menu)
        self.tree.bind("<Motion>", self.motion)
        self.tree.bind("<Leave>", lambda e: self.tip.hide())

        st = ttk.Frame(self.root, padding=(8, 4, 8, 8))
        st.pack(fill="x")
        self.l_count = ttk.Label(st, width=16, anchor="w")
        self.l_tick = ttk.Label(st, width=12, anchor="w")
        self.l_day = ttk.Label(st, width=14, anchor="w")
        self.l_msg = ttk.Label(st, width=60, anchor="w", style="Dim.TLabel")
        for w, t in ((self.l_count, "Companies found in your email."),
                     (self.l_tick, "Companies ticked to email."),
                     (self.l_day, f"Emails opened today out of the {DAILY} a day limit."),
                     (self.l_msg, "What the app just did.")):
            w.pack(side="left")
            self.tip.attach(w, t)

    def msg(self, t):
        self.l_msg.configure(text=t[:60])

    def counts(self):
        self.l_count.configure(text=f"Companies: {len(self.rows)}")
        self.l_tick.configure(text=f"Ticked: {sum(r['tick'] for r in self.rows.values())}")
        self.l_day.configure(text=f"Today: {self.today_count()}/{DAILY}")

    # ---------- table ----------
    def values(self, r):
        return ("☑" if r["tick"] else "☐", r["name"], r["addr"] or "add address", r["n"],
                nice(r["first"]), nice(r["last"]), "✓" if r["cust"] else "", r.get("status", ""))

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for d in self.order:
            r = self.rows[d]
            tag = "sent" if r.get("status") else ("noaddr" if not r["addr"] else "")
            self.tree.insert("", "end", iid=d, values=self.values(r), tags=(tag,))
        self.counts()

    def update_row(self, d):
        r = self.rows[d]
        tag = "sent" if r.get("status") else ("noaddr" if not r["addr"] else "")
        self.tree.item(d, values=self.values(r), tags=(tag,))
        self.counts()

    def col_at(self, x):
        c = self.tree.identify_column(x)
        try:
            disp = list(self.tree["displaycolumns"])
            if disp == ["#all"]:
                disp = COLS
            return disp[int(c[1:]) - 1]
        except Exception:
            return None

    def press(self, e):
        reg = self.tree.identify_region(e.x, e.y)
        if reg == "heading":
            self.drag = (self.col_at(e.x), e.x)
            return "break"
        if reg == "cell" and self.col_at(e.x) == "tick":
            d = self.tree.identify_row(e.y)
            self.rows[d]["tick"] = not self.rows[d]["tick"]
            self.update_row(d)

    def release(self, e):
        if not self.drag:
            return
        src, x0 = self.drag
        self.drag = None
        if abs(e.x - x0) < 8:
            self.sort(src)
            return
        tgt = self.col_at(e.x)
        if tgt and src and tgt != src:
            disp = list(self.tree["displaycolumns"])
            j = disp.index(tgt)
            disp.remove(src)
            disp.insert(j, src)
            self.set_cols(disp)

    def set_cols(self, disp):
        self.tree["displaycolumns"] = disp
        self.settings["cols"] = disp
        self.save()

    def sort(self, c):
        if not c:
            return
        self.sort_rev = (not self.sort_rev) if self.sort_col == c else c in ("n", "cust", "last", "tick")
        self.sort_col = c
        key = {"tick": lambda r: r["tick"], "n": lambda r: r["n"], "cust": lambda r: r["cust"],
               "first": lambda r: r["first"] or "", "last": lambda r: r["last"] or "",
               "status": lambda r: r.get("status", "")}.get(c, lambda r: str(r[c]).lower())
        self.order.sort(key=lambda d: key(self.rows[d]), reverse=self.sort_rev)
        self.refresh()

    def head_menu(self, e):
        if self.tree.identify_region(e.x, e.y) != "heading":
            return
        c = self.col_at(e.x)
        disp = list(self.tree["displaycolumns"])
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=FG, activebackground=ACC,
                    activeforeground=FG, selectcolor=FG, bd=0)
        for col in COLS:
            var = tk.BooleanVar(value=col in disp)

            def tog(col=col, var=var):
                d = list(self.tree["displaycolumns"])
                if var.get() and col not in d:
                    d.append(col)
                elif not var.get() and col in d:
                    d.remove(col)
                self.set_cols(d)
            m.add_checkbutton(label=HEAD[col] if col != "tick" else "Tick box", variable=var, command=tog,
                              state="disabled" if col == "tick" else "normal")
        if c:
            i = disp.index(c)
            m.add_separator()
            m.add_command(label="Move left", state="normal" if i > 0 else "disabled",
                          command=lambda: self.set_cols(disp[:i - 1] + [c, disp[i - 1]] + disp[i + 1:]))
            m.add_command(label="Move right", state="normal" if i < len(disp) - 1 else "disabled",
                          command=lambda: self.set_cols(disp[:i] + [disp[i + 1], c] + disp[i + 2:]))
        m.tk_popup(e.x_root, e.y_root)

    def motion(self, e):
        if self.tree.identify_region(e.x, e.y) == "heading":
            c = self.col_at(e.x)
            if c:
                self.tip.show(TIPS[c], e.x_root, e.y_root)
                return
        self.tip.hide()

    def edit(self, e):
        if self.tree.identify_region(e.x, e.y) != "cell":
            return
        c, d = self.col_at(e.x), self.tree.identify_row(e.y)
        if c not in ("name", "addr") or not d:
            return
        x, y, w, h = self.tree.bbox(d, self.tree.identify_column(e.x))
        ent = tk.Entry(self.tree, bg=BG, fg=FG, insertbackground=FG, relief="flat",
                       highlightthickness=1, highlightbackground=ACC, highlightcolor=ACC,
                       selectbackground=ACC, selectforeground=FG, font=(FONT, 10))
        ent.insert(0, self.rows[d][c])
        ent.select_range(0, "end")
        ent.place(x=x, y=y, width=w, height=h)
        ent.focus_set()

        def done(_=None):
            v = ent.get().strip()
            ent.destroy()
            if c == "addr" and v and not EMAIL_OK.match(v):
                self.msg("Not an email address – not changed")
                return
            if c == "addr" and v and NOREPLY.search(v):
                self.msg("That's a no-reply address – it will bounce")
                return
            if c == "name" and not v:
                return
            self.rows[d][c] = v.lower() if c == "addr" else v
            self.rows[d][c + "_set"] = True
            self.save()
            self.update_row(d)
        ent.bind("<Return>", done)
        ent.bind("<FocusOut>", done)
        ent.bind("<Escape>", lambda _: ent.destroy())

    def tick_all(self, on):
        for d in self.rows:
            self.rows[d]["tick"] = on
        self.refresh()

    # ---------- scan ----------
    def open_mbox(self):
        p = filedialog.askopenfilename(title="Google Takeout mail file",
                                       filetypes=[("Mail file", "*.mbox"), ("All files", "*.*")])
        if not p:
            return
        self.msg("Scanning…")
        threading.Thread(target=self.scan_thread, args=(p,), daemon=True).start()
        self.root.after(200, self.poll)

    def scan_thread(self, p):
        try:
            res, n = scan_mbox(p, lambda c: self.q.put(("prog", c)))
            self.q.put(("done", (res, n)))
        except Exception as ex:
            self.q.put(("err", str(ex)))

    def poll(self):
        try:
            while True:
                kind, v = self.q.get_nowait()
                if kind == "prog":
                    self.msg(f"Scanning… {v:,} emails")
                elif kind == "err":
                    self.msg(f"Couldn't read file: {v}")
                    return
                else:
                    self.merge(*v)
                    return
        except queue.Empty:
            pass
        self.root.after(200, self.poll)

    def merge(self, res, n):
        for d, r in res.items():
            old = self.rows.get(d)
            if old:
                r["name"] = old["name"] if old.get("name_set") else r["name"]
                r["addr"] = old["addr"] if (old.get("addr_set") or not r["addr"]) and old["addr"] else r["addr"]
                for k in ("status", "name_set", "addr_set"):
                    if k in old:
                        r[k] = old[k]
            r["tick"] = False
            self.rows[d] = r
        self.order = sorted(self.rows, key=lambda d: (not self.rows[d]["cust"], -self.rows[d]["n"]))
        self.save()
        self.refresh()
        self.msg(f"Scanned {n:,} emails – {len(res)} companies")

    # ---------- send ----------
    def chrome(self):
        for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"),
                     os.environ.get("LOCALAPPDATA")):
            if base:
                p = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
                if p.exists():
                    return str(p)
        return None

    def open_url(self, url):
        try:
            if sys.platform == "win32":
                ch = self.chrome()
                if ch:
                    subprocess.Popen([ch, url])
                    return
            elif sys.platform == "darwin":
                if Path("/Applications/Google Chrome.app").exists() or \
                        (Path.home() / "Applications/Google Chrome.app").exists():
                    subprocess.Popen(["open", "-a", "Google Chrome", url])
                    return
            else:
                for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
                    ch = shutil.which(name)
                    if ch:
                        subprocess.Popen([ch, url])
                        return
        except Exception:
            pass
        webbrowser.open(url)

    def send(self):
        ticked = [d for d in self.order if self.rows[d]["tick"]]
        if not ticked:
            self.msg("Tick some companies first")
            return
        left = DAILY - self.today_count()
        if left <= 0:
            self.msg(f"{DAILY} a day reached – send more tomorrow")
            return
        ready = [d for d in ticked if self.rows[d]["addr"]]
        noaddr = len(ticked) - len(ready)
        batch = ready[:min(BATCH, left)]
        try:
            tpl = self.tpl_path.read_text(encoding="utf-8")
        except Exception:
            tpl = DEFAULT_TEMPLATE
        first, _, body = tpl.partition("\n")
        subject = first.replace("Subject:", "", 1).strip()
        body = body.lstrip("\n")
        stamp = "Opened " + date.today().strftime("%d %b").lstrip("0")
        for i, d in enumerate(batch):
            r = self.rows[d]
            url = ("https://mail.google.com/mail/?view=cm&fs=1&to=" + quote(r["addr"], safe="@")
                   + "&su=" + quote(subject.replace("{company}", r["name"]), safe="")
                   + "&body=" + quote(body.replace("{company}", r["name"]), safe=""))
            self.root.after(i * 1500, lambda u=url: self.open_url(u))
            r["status"], r["tick"] = stamp, False
            self.update_row(d)
        self.settings["today"] = self.today_count() + len(batch)
        self.save()
        self.counts()
        t = f"Opened {len(batch)} in Gmail – press Send on each tab"
        if noaddr:
            t += f" · {noaddr} need address"
        if len(ready) > len(batch):
            t += f" · {len(ready) - len(batch)} left ticked"
        self.msg(t)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
