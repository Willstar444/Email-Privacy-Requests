# Email Privacy Requests

A free app for **Windows, Mac and Linux** that finds the companies in your Gmail and opens a ready-written privacy request email to each one (an **Australian** email for Australian companies, or a **Worldwide** email for overseas companies), asking them:

1. what personal information they hold that is linked to your email address,
2. to delete it and confirm by email that it has been deleted, and
3. what information they have to keep, why, and for how long.

The **Australian** email quotes the **Australian Privacy Act 1988** (Australian Privacy Principles 12 and 11.2). The **Worldwide** email quotes Europe's GDPR, US state laws like California's CCPA, Canada's PIPEDA and Australia's Privacy Act.

**Your privacy:**
- The app **never asks for your Gmail login** and never connects to Google.
- It reads a copy of your email that **you** download from Google, **on your own computer**. Nothing is uploaded anywhere.
- It **never sends anything by itself**. Each email opens in Gmail for you to check, and you press **Send**.

---

## What you need

- A computer running Windows, Mac or Linux
- **Python** (free – step 2 below shows how to install it)
- A **Gmail**, **Hotmail / Outlook.com** or **Yahoo** account (Hotmail and Yahoo users: see **Hotmail / Yahoo users** below)
- **Google Chrome** is recommended (if you don't have it, the emails open in your normal web browser)

---

## Step 1 – Download a copy of your Gmail

*Hotmail / Outlook.com or Yahoo? Skip to **Hotmail / Yahoo users** below, then come back to Step 2.*

1. Go to **https://takeout.google.com** (Google's own site) and sign in.
2. Click **Deselect all**.
3. Scroll down and tick **Mail**.
4. *(Optional, smaller download)* Click **All Mail data included**, untick **Include all messages in Mail**, tick only **Inbox**, then click **OK**.
5. Scroll to the bottom and click **Next step**.
6. Leave **Send download link via email**, **Export once** and **.zip** as they are, and click **Create export**.
7. Wait for Google's email – it can take a few minutes up to a day. Click the link in it and download the file.
8. Unzip it (Windows: right-click → **Extract All**). Inside, in **Takeout → Mail**, you'll find a file ending in **.mbox** (e.g. `Inbox.mbox`). That's the file the app reads.

---

## Hotmail / Yahoo users

Hotmail and Yahoo don't give you a file the app can read, so use **Thunderbird** (a free email app from Mozilla) to make one:

1. Download and install Thunderbird from its official site: **https://www.thunderbird.net**
2. Open Thunderbird and add your Hotmail or Yahoo account (it asks the first time you open it – type your email address and follow the steps, signing in on Microsoft's or Yahoo's own page).
3. Wait until your emails have finished downloading (the bottom of the Thunderbird window shows progress).
4. Install the free **ImportExportTools NG** add-on: in Thunderbird click the menu (☰) → **Add-ons and Themes**, search for **ImportExportTools NG**, click **Add to Thunderbird**, then restart Thunderbird. (Official page: **https://addons.thunderbird.net/thunderbird/addon/importexporttools-ng/**)
5. Right-click your **Inbox** → **ImportExportTools NG** → **Export folder** → choose where to save it. You'll get a mail file the app can read.
6. In the app, click **Open .mbox** and pick that file. If you can't see it, change the file type at the bottom right of the window to **All files**.

When sending, click the **Gmail** button in the app's toolbar and choose **Outlook (Hotmail)**, **Yahoo** or **Thunderbird**.

---

## Step 2 – Install Python (once only)

**Windows**
1. Go to **https://www.python.org/downloads/** and click the yellow **Download Python** button.
2. Open the downloaded file.
3. **Important:** on the first screen, tick **Add python.exe to PATH**, then click **Install Now**.

**Mac**
1. Go to **https://www.python.org/downloads/** and click **Download Python**.
2. Open the downloaded file and follow the installer.

**Linux**
Python is usually already installed. You may need the window toolkit – open a Terminal and run:
- Ubuntu / Debian / Mint: `sudo apt install python3-tk`
- Fedora: `sudo dnf install python3-tkinter`

---

## Step 3 – Download and set up the app

1. Click **Releases** on the right of this page (or the **v2.0** link under it).
2. Under **Assets**, click **PrivacyRequests_v2.0.zip** to download it.
3. Make a folder somewhere you'll keep it, e.g. **Documents → Email Privacy Requests**.
4. Unzip the download into that folder. You'll get a folder called **PrivacyRequests_v2.0**.
5. Start the app – pick one:
   - **Quick:** open the **PrivacyRequests_v2.0** folder and double-click **app.pyw**.
   - **Desktop shortcut (once only):** double-click **Make_Icon.pyw**. A **Privacy Requests** icon appears on your Desktop and in the Start menu – from then on, just click that icon.
   - **Mac / Linux:** open **Terminal**, type `python3 ` (with a space after it), drag **app.pyw** (to start the app) or **Make_Icon.pyw** (to make the shortcut) into the Terminal window, and press **Enter**. On Mac the shortcut appears in your Applications folder and on the Desktop; on Linux in your apps menu.

> **Updating later:** unzip the new version (e.g. `PrivacyRequests_v2.1`) into the same folder, next to the old one. The same icon always opens the newest version, and your list of companies is kept.

---

## Step 4 – Find your companies

1. In the app, click **Open .mbox** and choose the `.mbox` file from Step 1.
2. Wait while it scans (a big mailbox can take a minute or two – the bottom of the window shows progress).
3. You'll get a list of every company that has emailed you:

| Column | What it means |
|---|---|
| **✓** | Tick box – tick the companies you want to email |
| **Company** | Name used in the email (double-click to change it) |
| **Local** | ✓ = the company's web address ends with your local ending (e.g. `.com.au` for **.au**). Choose your ending with the **.au** button at the top. Wrong? Right-click → **Mark as local** / **Mark as overseas** (e.g. kogan.com is Australian) |
| **Email to** | Where the email will go (`+2` = 2 CC addresses). The app also reads the email text (signatures, footers) and prefers addresses like privacy@, support@ or help@ over a staff member's own address, who may have left. Right-click → **Find email** to choose addresses, or double-click to type one |
| **Emails** | How many emails they've sent you |
| **First / Last** | Dates of their first and latest email |
| **Customer** | How many purchase emails were found (orders, invoices, receipts, shipping, bookings, refunds, accounts…). Any number = they likely hold your name, address or payment details |
| **Status** | Which email you sent and when – **AU** (Australian) or **World** (worldwide), e.g. `AU 18 Dec`. Companies you've sent to show in **green**, and stay green next time you open the app |

**Tips**
- Hover over any heading or button for a short explanation.
- **Local** companies are listed first. Then the list starts with companies you **bought from but rarely hear from** (the ones most worth emailing). Companies you use a lot, like Amazon, sit lower down.
- Click a heading to sort by it; click it again to reverse the order.
- Right-click a heading to show, hide or move columns; drag a heading to move it.

---

## Step 5 – "add address" (orange rows)

Some companies only email you from **no-reply** addresses, which bounce. The app never emails those. They show in **orange** as **add address**.

To email one of them (or to add more addresses for any company), right-click its row and choose **Find email**. A window opens that:
- lists every address found for that company in **your emails**,
- checks the company's **website** (home page, privacy policy and contact pages) and adds what it finds, and
- suggests common addresses like privacy@, support@ and customersupport@, shown in orange as **Guess** (these aren't checked and may bounce).

Tick the addresses you want (or **Select all**) and click **Save**. The **first** ticked address is **To** and the rest are **CC**. In the main list, `+2` after an address means 2 CC addresses.

Can't find one? Click **Search Google** in that window, then double-click the company's **Email to** cell to type the address yourself.

---

## Step 6 – Send the emails

1. Choose your email service with the button next to **Send World** (**Gmail**, **Outlook (Hotmail)**, **Yahoo** or **Thunderbird**), and make sure you're signed in to it – in Chrome for Gmail / Outlook / Yahoo, or in the Thunderbird app.
2. Click **Tick → Local**, then **Send AU** (the Australian email goes to your local companies).
3. Then click **Tick → Overseas**, then **Send World** (the worldwide email goes to everyone else).
   You can also tick companies one by one, or use **Tick → All** / **None**. Only companies not emailed yet get ticked.
4. One email opens per company (a Chrome tab, or a Thunderbird window), already filled in with the company's name.
5. Check each one (make sure the **From** line is the right Gmail account), then press **Send**.

**Just one company?** Right-click its row and choose **Send AU email** or **Send World email**.

**Limits, to keep your Gmail safe from spam flags:** the app opens up to **10 emails per click** and **50 per day**. The rest stay ticked – just click **Send AU** / **Send World** again, or come back tomorrow – your ticks are saved, so the ones you haven't sent yet are still ticked.

---

## Step 7 – What happens next

- Companies usually reply within **30 days**. Replies arrive in your Gmail as normal.
- If a company asks you to prove who you are, **never email copies of your licence or passport**. Use their official website, app or phone line.
- Some companies are allowed to keep certain records by law (for example tax records), but they must tell you what they keep and why.
- If a company doesn't reply or refuses, you can complain to the **Office of the Australian Information Commissioner (OAIC)** at **https://www.oaic.gov.au**.
- Small businesses (under $3 million turnover) generally aren't covered by the Privacy Act, so some may not have to reply.

---

## Changing the email wording

The two emails are in the **PrivacyRequests_data** folder (next to your `PrivacyRequests_v…` folder):
- **template_au.txt** – the Australian email
- **template_world.txt** – the Worldwide email

Open them in Notepad (or TextEdit on Mac) and change them.
- The first line is the subject (it must start with `Subject:`).
- `{company}` is replaced with each company's name.

---

## The emails that are sent

**Australian email (Send AU)**

> **Subject:** Privacy Act request - personal information linked to this email address
>
> Hello {company} Privacy Officer,
>
> I have dealt with {company} in the past using this email address.
>
> 1. Under Australian Privacy Principle 12 of the Privacy Act 1988 (Cth), please send me a list of all the personal information you hold that is linked to this email address.
>
> 2. After sending me that list, please delete all of that personal information (Australian Privacy Principle 11.2) and email me back to confirm it has been deleted.
>
> 3. If there is any information you have to keep, please tell me what it is, why you have to keep it, and how long you will keep it for.
>
> Thank you

**Worldwide email (Send World)**

> **Subject:** Request to access and delete my personal data linked to this email address
>
> Hello {company} Privacy Team,
>
> I have dealt with {company} in the past using this email address.
>
> 1. Please send me a list of all the personal information you hold that is linked to this email address.
>
> 2. After sending me that list, please delete all of that personal information and email me back to confirm it has been deleted.
>
> 3. If there is any information you have to keep, please tell me what it is, why you have to keep it, and how long you will keep it for.
>
> I make this request under any privacy law that applies to you, including the EU/UK General Data Protection Regulation (right of access, Article 15, and right to erasure, Article 17), US state privacy laws such as the California Consumer Privacy Act (CCPA), Canada's PIPEDA and Australia's Privacy Act 1988. If no law requires it, I still ask that you do this.
>
> Thank you

---

## Common questions

**Is it safe? Does it see my password?**
No. The app never logs in to anything. It only reads the email copy you downloaded, on your own computer. The code is all in this repository for anyone to check.

**Windows says it doesn't know how to open Make_Icon.pyw.**
Python isn't installed, or **Add python.exe to PATH** wasn't ticked. Reinstall Python (Step 2) and tick that box.

**Nothing happens when I click Send AU / Send World.**
Tick some companies first, and check the bottom of the window for a message (for example, the 50-a-day limit).

**The emails open in the wrong account.**
If you have several accounts signed in, your main one is used. Check the **From** line before sending.

**Do overseas companies have to do it?**
Companies covered by Europe's GDPR generally must. US laws like California's CCPA mostly protect residents of that state, so a US company may not have to – but many will still delete your data if you ask, which is why the email asks anyway.

**I'm not in Australia.**
Use **Send World**, or edit **template_world.txt** to put your own country's privacy law first.

---

## Licence

MIT – free to use, share and change.
