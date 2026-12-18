"""Privacy Requests - finds companies in a Google Takeout Gmail .mbox file and
opens a separate Australian Privacy Act request email (in Gmail, in Chrome)
for each ticked company. Nothing is sent by this app and no login is used."""
import html, json, os, queue, re, shutil, subprocess, sys, threading, urllib.request, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog
from collections import Counter
from datetime import date
from email.parser import BytesHeaderParser
from email.header import decode_header, make_header
from email.utils import getaddresses, parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse

APP = "Privacy Requests"
VERSION = "1.8"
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
    "tick": "Tick the companies to email. Click a box to tick / untick.\nTicks are saved – unsent ones stay ticked for next time.",
    "name": "Company name put in the email. Double-click to change it.",
    "addr": "Where the email goes (their reply-to or sender address).\n"
            "'add address' = they only use no-reply addresses, which bounce.\n"
            "Find the privacy email in their privacy policy, then double-click to type it.\n"
            "Picks privacy@ / support@ / help@ type addresses over a staff member's own one.\n"
            "Right-click → Find email to see every address found (your emails + their website),\n"
            "tick the ones to use: 1st ticked = To, the rest = CC ('+2' = 2 CC addresses).",
    "n": "How many emails you got from them. More = you dealt with them more.",
    "first": "Date of their first email to you.",
    "last": "Date of their latest email to you. Old date = you've stopped using them.",
    "cust": "How many purchase emails were found (orders, invoices, receipts, shipping,\n"
            "bookings, refunds, accounts…). Any number = they likely hold your name,\n"
            "address or payment details. The list starts with shops you bought from but\n"
            "rarely hear from; ones you use a lot (e.g. Amazon) sit lower.",
    "status": "Which email was opened for you to send, and when:\n"
              "'AU' = Australian email, 'World' = worldwide email.",
}

MULTI = {"com.au", "net.au", "org.au", "edu.au", "gov.au", "asn.au", "id.au", "co.uk", "org.uk",
         "co.nz", "net.nz", "org.nz", "com.sg", "co.jp", "com.hk", "co.za", "com.br", "co.in"}
PERSONAL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com",
            "yahoo.com", "yahoo.com.au", "icloud.com", "me.com", "mac.com", "bigpond.com",
            "bigpond.net.au", "optusnet.com.au", "iinet.net.au", "tpg.com.au", "aol.com",
            "protonmail.com", "proton.me", "gmx.com", "outlook.com.au", "hotmail.com.au"}
NOREPLY = re.compile(r"(no[-_.]?reply|do[-_.]?not[-_.]?reply|mailer-daemon|bounce|postmaster|notification)", re.I)
CUSTOMER = re.compile(
    r"\b(orders?|order (history|number|no|update|status|confirmation|posted)|receipts?|invoices?|tax invoice|"
    r"purchased?|purchases|payments?|paid|transaction|checkout|your cart|bookings?|booked|reservations?|"
    r"confirm(ed|ation)?|shipped|shipping|shipment|dispatched|posted|on its way|out for delivery|deliver(y|ed)|"
    r"tracking|track your|parcel|package|click ?& ?collect|ready for (pick ?up|collection)|refunds?|returns?|"
    r"exchange|warranty|e-?tickets?|tickets?|itinerary|boarding pass|membership|subscriptions?|renew(al|ed)?|"
    r"billing|bill|statement|account (created|details|statement|activity)|your account|welcome|verify|"
    r"registration|sign[- ]?up|quote|layby|afterpay|zip pay)\b", re.I)
SEP = re.compile(rb"^From \S+\s+\w{3} \w{3} ")
ADDR_RE = re.compile(rb"[A-Za-z0-9._%+-]{1,40}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# preferred kinds of address, best first; anything else (e.g. a staff member's own address) comes last
ROLE = ["privacy", "dataprotection", "dpo", "gdpr", "legal", "compliance", "support", "help", "customerservice",
        "customercare", "care", "service", "enquiries", "enquiry", "hello", "contact", "info", "sales", "admin", "accounts"]


def addr_rank(a):
    local = a.split("@")[0].replace("-", "").replace("_", "").replace(".", "")
    for i, w in enumerate(ROLE):
        if w in local:
            return i
    return 100


def addr_ok(a):
    local = a.split("@")[0]
    return (not NOREPLY.search(a) and len(local) <= 30 and "+" not in local and "=" not in local
            and sum(ch.isdigit() for ch in local) <= 4)


EMAIL_OK = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

TEMPLATES = {
    "au": ("template_au.txt", """Subject: Privacy Act request - personal information linked to this email address

Hello {company} Privacy Officer,

I have dealt with {company} in the past using this email address.

1. Under Australian Privacy Principle 12 of the Privacy Act 1988 (Cth), please send me a list of all the personal information you hold that is linked to this email address.

2. After sending me that list, please delete all of that personal information (Australian Privacy Principle 11.2) and email me back to confirm it has been deleted.

3. If there is any information you have to keep, please tell me what it is, why you have to keep it, and how long you will keep it for.

Thank you
"""),
    "world": ("template_world.txt", """Subject: Request to access and delete my personal data linked to this email address

Hello {company} Privacy Team,

I have dealt with {company} in the past using this email address.

1. Please send me a list of all the personal information you hold that is linked to this email address.

2. After sending me that list, please delete all of that personal information and email me back to confirm it has been deleted.

3. If there is any information you have to keep, please tell me what it is, why you have to keep it, and how long you will keep it for.

I make this request under any privacy law that applies to you, including the EU/UK General Data Protection Regulation (right of access, Article 15, and right to erasure, Article 17), US state privacy laws such as the California Consumer Privacy Act (CCPA), Canada's PIPEDA and Australia's Privacy Act 1988. If no law requires it, I still ask that you do this.

Thank you
"""),
}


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
            return None
        labels = [x.strip().lower() for x in dec(m.get("X-Gmail-Labels", "")).split(",")]
        if "sent" in labels or "spam" in labels:
            return None
        frm = getaddresses([dec(m.get("From", ""))])
        if not frm or "@" not in frm[0][1]:
            return None
        name, addr = frm[0][0].strip().strip('"'), frm[0][1].strip().lower()
        dom = base_domain(addr.split("@")[1])
        if dom in PERSONAL or "." not in dom:
            return None
        e = g.setdefault(dom, {"names": Counter(), "reply": Counter(), "from": Counter(), "body": Counter(),
                               "n": 0, "first": None, "last": None, "buy": 0})
        e["n"] += 1
        if name and "@" not in name:
            e["names"][re.sub(r"\s+via\s+.*$", "", name, flags=re.I)] += 1
        if addr_ok(addr):
            e["from"][addr] += 1
        for _, ra in getaddresses([dec(m.get("Reply-To", ""))]):
            ra = ra.strip().lower()
            if "@" in ra and addr_ok(ra) and base_domain(ra.split("@")[1]) not in PERSONAL:
                e["reply"][ra] += 1
        try:
            d = parsedate_to_datetime(m.get("Date")).date().isoformat()
            e["first"] = min(e["first"] or d, d)
            e["last"] = max(e["last"] or d, d)
        except Exception:
            pass
        if CUSTOMER.search(dec(m.get("Subject", ""))):
            e["buy"] += 1
        return dom, e

    with open(path, "rb") as f:
        buf, in_head, prev_blank, cur = [], False, True, None
        for line in f:
            blank = line in (b"\n", b"\r\n")
            if prev_blank and line.startswith(b"From ") and SEP.match(line):
                prev_blank = False
                if in_head and buf:
                    handle(b"".join(buf))
                buf, in_head, cur = [], True, None
                continue
            prev_blank = blank
            if in_head:
                if blank:
                    in_head = False
                    cur = handle(b"".join(buf)) if buf else None
                    buf = []
                else:
                    buf.append(line)
            elif cur and b"@" in line:
                # other addresses at the same company in the email text (signatures, footers, privacy@...)
                dom, e = cur
                for raw in ADDR_RE.findall(line):
                    a = raw.decode("ascii", "ignore").lower().strip(".")
                    if a.split("@")[1].endswith(dom) and base_domain(a.split("@")[1]) == dom and addr_ok(a):
                        e["body"][a] += 1
        if in_head and buf:
            handle(b"".join(buf))
    prog(count)

    out = {}
    for dom, e in g.items():
        seen = Counter()
        for c in (e["reply"], e["from"], e["body"]):
            seen.update(c)
        alts = sorted(seen, key=lambda a: (addr_rank(a), -seen[a]))[:10]
        addr = alts[0] if alts else ""
        name = e["names"].most_common(1)[0][0] if e["names"] else dom.split(".")[0].capitalize()
        out[dom] = {"name": name, "addr": addr, "n": e["n"], "first": e["first"],
                    "last": e["last"], "buy": e["buy"], "alts": alts}
    return out, count


# ---------- find an address on the company's own website ----------
TXT_ADDR = re.compile(r"[A-Za-z0-9._%+-]{1,40}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
JUNK = re.compile(r"(example\.|sentry|wixpress|\.(png|jpe?g|gif|svg|webp)$|@2x|yourname|youremail|name@|email@)", re.I)
PAGES = ["/privacy", "/privacy-policy", "/legal/privacy", "/privacy-statement", "/policies/privacy-policy",
         "/pages/privacy-policy", "/contact", "/contact-us"]


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/126.0 Safari/537.36", "Accept-Language": "en-AU,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return r.geturl(), r.read(1_500_000).decode("utf-8", "ignore")


def cf_decode(h):
    try:
        k = int(h[:2], 16)
        return "".join(chr(int(h[i:i + 2], 16) ^ k) for i in range(2, len(h), 2))
    except Exception:
        return ""


def page_emails(text):
    found = re.findall(r'data-cfemail="([0-9a-fA-F]+)"', text) + re.findall(r"email-protection#([0-9a-fA-F]+)", text)
    out = [cf_decode(h) for h in found]
    t = html.unescape(text).replace("%40", "@")
    t = re.sub(r"\s*[\[(]\s*at\s*[\])]\s*", "@", t, flags=re.I)
    t = re.sub(r"\s*[\[(]\s*dot\s*[\])]\s*", ".", t, flags=re.I)
    out += TXT_ADDR.findall(t)
    return [a.lower().strip(".") for a in out if "@" in a and not JUNK.search(a)]


def find_emails(dom):
    """Reads the company's home page plus its privacy / contact pages and returns addresses, best first."""
    found, seen, todo, home = Counter(), set(), [], None
    for start in (f"https://www.{dom}", f"https://{dom}"):
        try:
            home, text = fetch(start)
            break
        except Exception:
            continue
    if not home:
        return [], "Couldn't reach their website"
    found.update(page_emails(text))
    seen.add(home)
    for href in re.findall(r"""href=["']([^"'#]+)["']""", text):
        if re.search(r"privacy|contact|legal", href, re.I):
            u = urljoin(home, href)
            if base_domain(urlparse(u).hostname or "") == dom:
                todo.append(u)
    site = f"{urlparse(home).scheme}://{urlparse(home).netloc}"
    todo += [site + p for p in PAGES]
    for u in todo:
        if len(seen) >= 10:
            break
        if u in seen:
            continue
        seen.add(u)
        try:
            found.update(page_emails(fetch(u)[1]))
        except Exception:
            pass
    good = [a for a in found if addr_ok(a) and base_domain(a.split("@")[1]) not in PERSONAL]
    good.sort(key=lambda a: (addr_rank(a), base_domain(a.split("@")[1]) != dom, -found[a]))
    return good[:8], None


VIA = {"gmail": "Gmail", "outlook": "Outlook", "yahoo": "Yahoo", "thunderbird": "Thunderbird"}


def compose_url(via, to, cc, subject, body):
    q = lambda v, safe="": quote(v, safe=safe)
    if via == "outlook":
        return ("https://outlook.live.com/mail/0/deeplink/compose?to=" + q(to, "@") + ("&cc=" + q(cc, "@,") if cc else "")
                + "&subject=" + q(subject) + "&body=" + q(body))
    if via == "yahoo":
        return ("https://compose.mail.yahoo.com/?to=" + q(to, "@") + ("&cc=" + q(cc, "@,") if cc else "")
                + "&subject=" + q(subject) + "&body=" + q(body))
    return ("https://mail.google.com/mail/?view=cm&fs=1&to=" + q(to, "@") + ("&cc=" + q(cc, "@,") if cc else "")
            + "&su=" + q(subject) + "&body=" + q(body))


def thunderbird_path():
    if sys.platform == "win32":
        for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)")):
            if base and (Path(base) / "Mozilla Thunderbird" / "thunderbird.exe").exists():
                return str(Path(base) / "Mozilla Thunderbird" / "thunderbird.exe")
        return None
    if sys.platform == "darwin":
        p = Path("/Applications/Thunderbird.app/Contents/MacOS/thunderbird")
        return str(p) if p.exists() else None
    return shutil.which("thunderbird") or shutil.which("thunderbird-esr")


GUESSES = ["privacy", "support", "customersupport", "customerservice", "help", "members"]


class AddrWin:
    """Find email window: addresses from your emails + their website + common guesses, tick to use."""

    def __init__(self, app, d):
        self.app, self.d, self.r = app, d, app.rows[d]
        self.r.setdefault("src", {a: "Emails" for a in self.r.get("alts", [])})
        chosen = [self.r["addr"]] + self.r.get("cc", []) if self.r["addr"] else []
        self.ticks = {a: True for a in chosen}
        w = self.win = tk.Toplevel(app.root)
        w.title(f"Find email – {self.r['name']}")
        w.configure(bg=BG)
        w.geometry("620x420")
        w.minsize(560, 320)
        top = ttk.Frame(w, padding=(8, 8, 8, 4))
        top.pack(fill="x")
        for text, cmd, tip in (("Select all", lambda: self.all(True), "Tick every address."),
                               ("Clear", lambda: self.all(False), "Untick every address."),
                               ("Search Google", lambda: app.open_url("https://www.google.com/search?q="
                                                                       + quote(f"{d} privacy policy email")),
                                "Opens a Google search for their privacy email in Chrome.\n"
                                "Found one? Close this window and double-click the Email to cell to type it."),
                               ("Save", self.save, "Use the ticked addresses: 1st ticked = To, the rest = CC.")):
            b = ttk.Button(top, text=text, command=cmd)
            b.pack(side="left", padx=(0, 6))
            app.tip.attach(b, tip)
        mid = ttk.Frame(w, padding=(8, 0, 8, 0))
        mid.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(mid, columns=("t", "a", "s"), show="headings", selectmode="none")
        for c, h, wd, anc in (("t", "✓", 40, "center"), ("a", "Address", 360, "w"), ("s", "Found in", 130, "w")):
            self.tree.heading(c, text=h, anchor=anc)
            self.tree.column(c, width=wd, minwidth=wd, stretch=(c == "a"), anchor=anc)
        self.tree.tag_configure("guess", foreground=WARN)
        ys = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)
        self.tree.bind("<ButtonPress-1>", self.click)
        tips = {"t": "Tick to use. 1st ticked = To, the rest = CC.",
                "a": "Email address. Best kind first (privacy@, support@, help@…).",
                "s": "Emails = seen in your emails. Website = on their website.\n"
                     "Guess = common address, not checked – may bounce (orange)."}
        self.tree.bind("<Motion>", lambda e: app.tip.show(tips[("t", "a", "s")[int(self.tree.identify_column(e.x)[1:]) - 1]],
                                                          e.x_root, e.y_root)
                       if self.tree.identify_region(e.x, e.y) == "heading" else app.tip.hide())
        self.tree.bind("<Leave>", lambda e: app.tip.hide())
        self.status = ttk.Label(w, width=70, anchor="w", style="Dim.TLabel", padding=(8, 4, 8, 8))
        self.status.pack(fill="x")
        self.refresh()
        self.status.configure(text=f"Checking {d} website…")
        fq = queue.Queue()
        threading.Thread(target=lambda: fq.put(find_emails(d)), daemon=True).start()
        self.wait(fq)

    def rows_now(self):
        src = self.r["src"]
        for g in GUESSES:
            src.setdefault(f"{g}@{self.d}", "Guess")
        order = {"Emails": 0, "Website": 0, "Guess": 1}
        return sorted(src, key=lambda a: (order[src[a]], addr_rank(a), a))

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for a in self.rows_now():
            s = self.r["src"][a]
            self.tree.insert("", "end", iid=a, values=("☑" if self.ticks.get(a) else "☐", a, s),
                             tags=("guess",) if s == "Guess" else ())

    def click(self, e):
        a = self.tree.identify_row(e.y)
        if a and self.tree.identify_region(e.x, e.y) == "cell":
            self.ticks[a] = not self.ticks.get(a)
            self.refresh()

    def all(self, on):
        self.ticks = {a: on for a in self.rows_now()}
        self.refresh()

    def wait(self, fq):
        try:
            addrs, err = fq.get_nowait()
        except queue.Empty:
            if self.win.winfo_exists():
                self.win.after(300, lambda: self.wait(fq))
            return
        if not self.win.winfo_exists():
            return
        for a in addrs:
            if self.r["src"].get(a) in (None, "Guess"):
                self.r["src"][a] = "Website"
        self.refresh()
        self.status.configure(text=f"Found {len(addrs)} on their website" if addrs
                              else (err or "None on their website") + " – try Search Google")

    def save(self):
        picked = [a for a in self.rows_now() if self.ticks.get(a)]
        self.r["addr"] = picked[0] if picked else ""
        self.r["cc"] = picked[1:]
        self.r["addr_set"] = True
        self.app.save()
        self.app.update_row(self.d)
        self.app.msg(f"{self.r['name']}: To + {len(picked) - 1} CC" if picked else f"{self.r['name']}: no address")
        self.win.destroy()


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
        old = DATA / "template.txt"   # v1.0 – v1.4 single template becomes the Australian one
        if old.exists() and not (DATA / TEMPLATES["au"][0]).exists():
            old.rename(DATA / TEMPLATES["au"][0])
        for name, text in TEMPLATES.values():
            if not (DATA / name).exists():
                (DATA / name).write_text(text, encoding="utf-8")
        self.set_path = DATA / "settings.json"
        self.co_path = DATA / "companies.json"
        self.settings = self.load(self.set_path, {})
        self.rows = self.load(self.co_path, {})
        for r in self.rows.values():
            r.setdefault("tick", False)
            r.setdefault("buy", 1 if r.pop("cust", False) else 0)
        self.sort_col, self.sort_rev = None, False
        self.order = self.default_order()
        self.q = queue.Queue()
        self.drag = None
        self.tip = Tip(root)
        self.style()
        self.build()
        self.refresh()
        self.msg("Open your Google Takeout .mbox file" if not self.rows else "Ready")

    def default_order(self):
        # purchase companies first; within them, the ones you hear from least come first
        return sorted(self.rows, key=lambda d: (self.rows[d]["buy"] == 0, self.rows[d]["n"]))

    # ---------- storage ----------
    def load(self, p, default):
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return default

    def save(self):
        self.co_path.write_text(json.dumps(self.rows, indent=1), encoding="utf-8")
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
        s.configure("TMenubutton", background=PANEL, foreground=FG, padding=(10, 4), arrowcolor=FG)
        s.map("TMenubutton", background=[("pressed", ACC), ("active", "#3a3d42")], foreground=[("active", FG)])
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
             "Pick your mail file: the .mbox from Google Takeout, or one exported from Thunderbird\n"
             "(Hotmail / Yahoo users – see the README). It's read on this PC only – nothing is uploaded."),
            ("Tick all", lambda: self.tick_all(True), "Tick every company in the list."),
            ("Untick all", lambda: self.tick_all(False), "Untick every company."),
            ("Send AU", lambda: self.send("au"),
             f"Opens the Australian email (Privacy Act), one per ticked company.\n"
             f"Use for Australian companies. {BATCH} per click, {DAILY} a day.\n"
             f"Wording: template_au.txt in the PrivacyRequests_data folder.\n"
             f"Nothing is sent until you press Send on each one."),
            ("Send World", lambda: self.send("world"),
             f"Opens the worldwide email (GDPR, US and other laws), one per ticked company.\n"
             f"Use for overseas companies. {BATCH} per click, {DAILY} a day.\n"
             f"Wording: template_world.txt in the PrivacyRequests_data folder.\n"
             f"Nothing is sent until you press Send on each one."),
        ]
        for text, cmd, tip in buttons:
            b = ttk.Button(bar, text=text, command=cmd)
            b.pack(side="left", padx=(0, 6))
            self.tip.attach(b, tip)
        self.via = self.settings.get("via", "gmail")
        self.via_btn = ttk.Menubutton(bar, text=VIA[self.via], width=12)
        vm = tk.Menu(self.via_btn, tearoff=0, bg=PANEL, fg=FG, activebackground=ACC, activeforeground=FG,
                     selectcolor=FG, bd=0)
        self.via_var = tk.StringVar(value=self.via)
        for k, name in VIA.items():
            vm.add_radiobutton(label=name if k != "outlook" else "Outlook (Hotmail)", value=k,
                               variable=self.via_var, command=self.set_via)
        self.via_btn["menu"] = vm
        self.via_btn.pack(side="left", padx=(0, 6))
        self.tip.attach(self.via_btn, "Which email service opens the emails:\n"
                                      "Gmail, Outlook (Hotmail / Live), Yahoo, or the Thunderbird app.\n"
                                      "Be signed in to it first (in Chrome, or in Thunderbird).")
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
        cc = f"  +{len(r['cc'])}" if r.get("cc") else ""
        return ("☑" if r["tick"] else "☐", r["name"], (r["addr"] + cc) if r["addr"] else "add address", r["n"],
                nice(r["first"]), nice(r["last"]), r["buy"] or "", r.get("status", ""))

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
            self.save()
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
        key = {"tick": lambda r: r["tick"], "n": lambda r: r["n"], "cust": lambda r: r["buy"],
               "first": lambda r: r["first"] or "", "last": lambda r: r["last"] or "",
               "status": lambda r: r.get("status", "")}.get(c, lambda r: str(r[c]).lower())
        self.order.sort(key=lambda d: key(self.rows[d]), reverse=self.sort_rev)
        self.refresh()

    def head_menu(self, e):
        reg = self.tree.identify_region(e.x, e.y)
        if reg in ("cell", "tree"):
            d = self.tree.identify_row(e.y)
            if d:
                self.tree.selection_set(d)
                m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=FG, activebackground=ACC,
                            activeforeground=FG, bd=0)
                m.add_command(label="Send AU email", command=lambda: self.send_list([d], "au"))
                m.add_command(label="Send World email", command=lambda: self.send_list([d], "world"))
                m.add_separator()
                m.add_command(label="Find email", command=lambda: AddrWin(self, d))
                m.tk_popup(e.x_root, e.y_root)
            return
        if reg != "heading":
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

    def find(self, d):
        self.msg(f"Checking {d} website…")
        fq = queue.Queue()
        threading.Thread(target=lambda: fq.put(find_emails(d)), daemon=True).start()

        def wait():
            try:
                addrs, err = fq.get_nowait()
            except queue.Empty:
                self.root.after(300, wait)
                return
            if not addrs:
                self.msg((err or "No address on their website") + " – try Search Google")
                return
            r = self.rows[d]
            r["alts"] = addrs + [a for a in r.get("alts", []) if a not in addrs]
            if not r["addr"]:
                r["addr"] = addrs[0]
            self.save()
            self.update_row(d)
            self.msg(f"Found {len(addrs)} – right-click → Email to, to pick")
        self.root.after(300, wait)

    def set_via(self):
        self.via = self.via_var.get()
        self.via_btn.configure(text=VIA[self.via])
        self.settings["via"] = self.via
        self.save()
        self.msg(f"Emails will open in {VIA[self.via]}")

    def open_thunderbird(self, tb, to, cc, subject, body, i):
        folder = DATA / "thunderbird"
        folder.mkdir(exist_ok=True)
        f = folder / f"email_{i}.txt"
        f.write_text(body, encoding="utf-8")
        clean = lambda v: v.replace("'", "’")
        arg = f"to='{to}'," + (f"cc='{','.join(cc)}'," if cc else "") + f"subject='{clean(subject)}',message='{f}'"
        subprocess.Popen([tb, "-compose", arg])

    def set_addr(self, d, a):
        self.rows[d]["addr"], self.rows[d]["addr_set"] = a, True
        self.save()
        self.update_row(d)

    def tick_all(self, on):
        for d in self.rows:
            self.rows[d]["tick"] = on
        self.save()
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
                for k in ("status", "name_set", "addr_set", "tick", "cc"):
                    if k in old:
                        r[k] = old[k]
            r.setdefault("tick", False)
            src = (old or {}).get("src", {})
            for a in r.get("alts", []):
                src.setdefault(a, "Emails")
            r["src"] = src
            self.rows[d] = r
        self.order = self.default_order()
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

    def send(self, kind):
        ticked = [d for d in self.order if self.rows[d]["tick"]]
        if not ticked:
            self.msg("Tick some companies first")
            return
        self.send_list(ticked, kind)

    def send_list(self, ticked, kind):
        left = DAILY - self.today_count()
        if left <= 0:
            self.msg(f"{DAILY} a day reached – send more tomorrow")
            return
        ready = [d for d in ticked if self.rows[d]["addr"]]
        noaddr = len(ticked) - len(ready)
        if not ready:
            self.msg("No address – double-click 'add address' first")
            return
        batch = ready[:min(BATCH, left)]
        tb = None
        if self.via == "thunderbird":
            tb = thunderbird_path()
            if not tb:
                self.msg("Thunderbird not found – install it or pick another service")
                return
        name, default = TEMPLATES[kind]
        try:
            tpl = (DATA / name).read_text(encoding="utf-8")
        except Exception:
            tpl = default
        first, _, body = tpl.partition("\n")
        subject = first.replace("Subject:", "", 1).strip()
        body = body.lstrip("\n")
        stamp = ("AU " if kind == "au" else "World ") + date.today().strftime("%d %b").lstrip("0")
        for i, d in enumerate(batch):
            r = self.rows[d]
            subj, text, cc = subject.replace("{company}", r["name"]), body.replace("{company}", r["name"]), r.get("cc", [])
            if tb:
                self.root.after(i * 1500, lambda a=(tb, r["addr"], cc, subj, text, i): self.open_thunderbird(*a))
            else:
                url = compose_url(self.via, r["addr"], ",".join(cc), subj, text)
                self.root.after(i * 1500, lambda u=url: self.open_url(u))
            r["status"], r["tick"] = stamp, False
            self.update_row(d)
        self.settings["today"] = self.today_count() + len(batch)
        self.save()
        self.counts()
        t = f"Opened {len(batch)} {'AU' if kind == 'au' else 'World'} in {VIA[self.via]} – press Send on each"
        if noaddr:
            t += f" · {noaddr} need address"
        if len(ready) > len(batch):
            t += f" · {len(ready) - len(batch)} left"
        self.msg(t)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
