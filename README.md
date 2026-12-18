# Email Privacy Requests

A free app for **Windows, Mac and Linux** that finds the companies in your Gmail and opens a ready-written privacy request email to each one, asking them:

1. what personal information they hold that is linked to your email address,
2. to delete it and confirm by email that it has been deleted, and
3. what information they have to keep, why, and for how long.

The emails are worded for the **Australian Privacy Act 1988** (Australian Privacy Principles 12 and 11.2).

**Your privacy:**
- The app **never asks for your Gmail login** and never connects to Google.
- It reads a copy of your email that **you** download from Google, **on your own computer**. Nothing is uploaded anywhere.
- It **never sends anything by itself**. Each email opens in Gmail for you to check, and you press **Send**.

---

## What you need

- A computer running Windows, Mac or Linux
- **Python** (free – step 2 below shows how to install it)
- A **Gmail** account
- **Google Chrome** is recommended (if you don't have it, the emails open in your normal web browser)

---

## Step 1 – Download a copy of your Gmail

1. Go to **https://takeout.google.com** (Google's own site) and sign in.
2. Click **Deselect all**.
3. Scroll down and tick **Mail**.
4. *(Optional, smaller download)* Click **All Mail data included**, untick **Include all messages in Mail**, tick only **Inbox**, then click **OK**.
5. Scroll to the bottom and click **Next step**.
6. Leave **Send download link via email**, **Export once** and **.zip** as they are, and click **Create export**.
7. Wait for Google's email – it can take a few minutes up to a day. Click the link in it and download the file.
8. Unzip it (Windows: right-click → **Extract All**). Inside, in **Takeout → Mail**, you'll find a file ending in **.mbox** (e.g. `Inbox.mbox`). That's the file the app reads.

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

1. Click **Releases** on the right of this page (or the **v1.1** link under it).
2. Under **Assets**, click **PrivacyRequests_v1.1.zip** to download it.
3. Make a folder somewhere you'll keep it, e.g. **Documents → Email Privacy Requests**.
4. Unzip the download into that folder. You'll get a folder called **PrivacyRequests_v1.1**.
5. Make a desktop icon (once only):
   - **Windows:** open the **PrivacyRequests_v1.1** folder and double-click **Make_Icon.pyw**. A **Privacy Requests** icon appears on your Desktop and in the Start menu.
   - **Mac / Linux:** open **Terminal**, type `python3 ` (with a space after it), drag **Make_Icon.pyw** into the Terminal window, and press **Enter**. On Mac the app appears in your Applications folder and on the Desktop; on Linux in your apps menu.
6. Open the app with the new **Privacy Requests** icon.

> **Updating later:** unzip the new version (e.g. `PrivacyRequests_v1.2`) into the same folder, next to the old one. The same icon always opens the newest version, and your list of companies is kept.

---

## Step 4 – Find your companies

1. In the app, click **Open .mbox** and choose the `.mbox` file from Step 1.
2. Wait while it scans (a big mailbox can take a minute or two – the bottom of the window shows progress).
3. You'll get a list of every company that has emailed you:

| Column | What it means |
|---|---|
| **✓** | Tick box – tick the companies you want to email |
| **Company** | Name used in the email (double-click to change it) |
| **Email to** | Where the email will go (double-click to change it) |
| **Emails** | How many emails they've sent you |
| **First / Last** | Dates of their first and latest email |
| **Customer** | ✓ = an order, receipt, invoice, booking or account email was found, so they likely hold your name, address or payment details |
| **Status** | Shows **Opened** and the date once you've emailed them |

**Tips**
- Hover over any heading or button for a short explanation.
- Click a heading to sort by it (e.g. click **Customer** to put companies you bought from at the top).
- Right-click a heading to show, hide or move columns; drag a heading to move it.

---

## Step 5 – "add address" (orange rows)

Some companies only email you from **no-reply** addresses, which bounce. The app never emails those. They show in **orange** as **add address**.

To email one of them:
1. Search the web for **"[company name] privacy policy"**.
2. Find their privacy email (often `privacy@…`) in the policy.
3. In the app, double-click **add address** on that row, type the email, and press **Enter**.

---

## Step 6 – Send the emails

1. Make sure you're signed in to **Gmail** in Chrome (or your web browser).
2. Tick the companies you want.
3. Click **Send ticked**.
4. One Gmail email opens per company, in its own tab, already filled in with the company's name.
5. Check each one (make sure the **From** line is the right Gmail account), then press **Send**.

**Limits, to keep your Gmail safe from spam flags:** the app opens up to **10 emails per click** and **50 per day**. The rest stay ticked – just click **Send ticked** again (or come back tomorrow).

---

## Step 7 – What happens next

- Companies usually reply within **30 days**. Replies arrive in your Gmail as normal.
- If a company asks you to prove who you are, **never email copies of your licence or passport**. Use their official website, app or phone line.
- Some companies are allowed to keep certain records by law (for example tax records), but they must tell you what they keep and why.
- If a company doesn't reply or refuses, you can complain to the **Office of the Australian Information Commissioner (OAIC)** at **https://www.oaic.gov.au**.
- Small businesses (under $3 million turnover) generally aren't covered by the Privacy Act, so some may not have to reply.

---

## Changing the email wording

The email text is in a file called **template.txt** in the **PrivacyRequests_data** folder (next to your `PrivacyRequests_v…` folder). Open it in Notepad (or TextEdit on Mac) and change it.
- The first line is the subject (it must start with `Subject:`).
- `{company}` is replaced with each company's name.

---

## The email that is sent

> **Subject:** Privacy Act request - personal information linked to this email address
>
> Hello {company} Privacy Officer,
>
> I have dealt with {company} using the email address this message is sent from.
>
> 1. Under Australian Privacy Principle 12 of the Privacy Act 1988 (Cth), please send me a list of all the personal information you hold that is linked to this email address.
>
> 2. After sending me that list, please delete all of that personal information (Australian Privacy Principle 11.2) and email me back to confirm it has been deleted.
>
> 3. If there is any information you have to keep, please tell me what it is, why you have to keep it, and how long you will keep it for.
>
> Thank you

---

## Common questions

**Is it safe? Does it see my password?**
No. The app never logs in to anything. It only reads the email copy you downloaded, on your own computer. The code is all in this repository for anyone to check.

**Windows says it doesn't know how to open Make_Icon.pyw.**
Python isn't installed, or **Add python.exe to PATH** wasn't ticked. Reinstall Python (Step 2) and tick that box.

**Nothing happens when I click Send ticked.**
Tick some companies first, and check the bottom of the window for a message (for example, the 50-a-day limit).

**The emails open in the wrong Gmail account.**
If you have several Google accounts signed in, Gmail uses your main one. Check the **From** line before sending.

**I'm not in Australia.**
The app works anywhere, but the email quotes Australian law. Edit **template.txt** to suit your country's privacy law (e.g. GDPR in Europe/UK, CCPA in California).

---

## Licence

MIT – free to use, share and change.
