# Getting started with A11y Agent on a Mac

**English** | [Français](Getting%20started%20for%20Mac.fr.md)

A11y Agent checks web pages for accessibility problems. You type a web address, choose a few options,
and it shows you what it found. Everything runs on your own computer.

**You don't need Claude** to use it this way. (Claude can also run the agent for you, but that setup is
for technical users. See the main [README](README.md).)

This guide is for a Mac. On a Windows PC, use [Getting started for PC](Getting%20started%20for%20PC.md) instead. Setup takes about 15 minutes, and you only do it once.

## What you need

- A Mac with an internet connection
- The A11y Agent folder (step 2)
- Optional: a WAVE key from WebAIM, if you want WAVE results (step 5)
- Optional: Google Chrome and Node.js, if you want Lighthouse results (step 6)
- Optional: Java and veraPDF, if you want to check PDFs (after step 6)

Everything else, including the browser the agent uses for axe (Playwright with Chromium), is installed in step 4.

## Step 1: Install Python

Python is the free program the agent runs on.

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the yellow **Download Python** button.
2. Open the file you downloaded and follow the installer. Click **Continue** and **Agree** until it's done.
3. When it finishes, open **Applications**, then the **Python 3** folder (for example **Python 3.13**), and
   double-click **Install Certificates.command**. A window opens, runs for a moment, and says it's done.
   You can close it. (The installer sometimes opens this folder for you.)

You need Python 3.11 or newer. The download button always gives you the latest version.

## Step 2: Get the A11y Agent folder

1. Go to the project's page on GitHub: [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent).
   If the page says it can't be found, ask Dave for access or for a copy of the folder.
2. Click the green **Code** button, then **Download ZIP**.
3. Open your **Downloads** folder and double-click the ZIP file to unzip it.
4. Rename the new folder to **A11y_Agent** (it may be called `A11y_Agent-main`).
5. Move the **A11y_Agent** folder into your **Documents** folder.

**If you use VS Code and Dave gave you GitHub access,** clone the project instead of downloading the ZIP.
That way you can get Dave's updates with one click later.

1. Open VS Code. Press **Command + Shift + P**, type **Git: Clone**, and press **Return**.
2. Choose **Clone from GitHub**. If VS Code asks you to sign in to GitHub, allow it.
3. Pick **sundiverdb/A11y_Agent**. (Or paste `https://github.com/sundiverdb/A11y_Agent.git`.)
4. When it asks where to save it, choose the folder where you keep code projects, outside iCloud. If you don't have
   one, make it first: in Finder, choose **Go > Home**, create a folder named **developer**, and inside it a folder
   named **GitHub**. Select it, then select **Open** when the clone is done.

If your Mac asks to install the **command line developer tools** (Git needs them), select **Install**, wait for it
to finish, then try again.

Your folder is now **~/developer/GitHub/A11y_Agent** (or wherever you chose), not Documents. Everywhere this guide
says `cd ~/Documents/A11y_Agent`, use `cd ~/developer/GitHub/A11y_Agent` instead. Easier still: use VS Code's own
Terminal (**Terminal > New Terminal**), which opens in the project folder, and skip the `cd` lines.

## Step 3: Open Terminal

Terminal is a Mac app where you type commands. You'll use it in step 4 and in the optional steps after it.

1. Press **Command + Space**, type **Terminal**, and press **Return**.
2. A window opens with a blinking cursor.

## Step 4: Install what the agent needs

Copy each line below, paste it into Terminal, and press **Return**. Wait for each one to finish
(the cursor comes back) before you paste the next.

```bash
cd ~/Documents/A11y_Agent
```

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/playwright install chromium
```

The last two download several files and can take a few minutes. Lots of text scrolling by is normal.

If you see **"No such file or directory"** after the first line, the folder isn't in Documents or has a
different name. Go back to step 2.

## Step 5 (optional): Add your WAVE key

WAVE is one of the three checking tools. It's run by WebAIM and costs a small amount per page. You can
skip this step and use the other two tools for free.

1. Get a key at [wave.webaim.org/api](https://wave.webaim.org/api/).
2. Paste these two lines into Terminal, one at a time:

   ```bash
   cd ~/Documents/A11y_Agent
   ```

   ```bash
   cp .env.example a11y_agent.env && open -e a11y_agent.env
   ```

3. A text file opens. After `WAVE_API_KEY=`, paste your key with no spaces, then save and close the file.

Keep this file private. It's your key, and the folder is set up so it never gets uploaded to GitHub.

## Step 6 (optional): Add Lighthouse

Lighthouse is Google's free checking tool. It needs Node.js, and it runs in your own copy of
[Google Chrome](https://www.google.com/chrome/), so install Chrome first if you don't have it.

1. Go to [nodejs.org](https://nodejs.org/) and download and install the version marked **LTS**.
2. Paste this into Terminal and press **Return**:

   ```bash
   npm install -g lighthouse
   ```

If you skip this, just uncheck **Lighthouse** when you run an audit.

## Also optional: check PDFs

The agent can check PDFs for accessibility with **veraPDF**, a free tool. It needs Java.

1. Go to [adoptium.net](https://adoptium.net/) and download and install the latest **LTS** version
   (it may be called Temurin). Choose the installer that matches your Mac (Apple chip or Intel).
2. Go to [verapdf.org/software](https://verapdf.org/software/) and download the installer for the latest
   version. Open the ZIP file it downloads.
3. In the folder that opens, double-click **verapdf-install**. If your Mac blocks it, open **System Settings**,
   go to **Privacy & Security**, and select **Open Anyway**.
4. When the installer asks which parts to install, keep **veraPDF Greenfield**. Keep the suggested install folder
   (**verapdf** in your home folder) so the agent finds it on its own.

If you skip this, the agent still works; it just tells you PDFs weren't checked.

## Step 7: Start the agent

1. Open your **A11y_Agent** folder in Finder.
2. Double-click **Start A11y Agent.command**.
3. A Terminal window opens, and then the agent opens in your web browser.

**Keep that Terminal window open** while you use the agent. Close it when you're done.

The first time, your Mac may say it can't open the file because it's from the internet. If it does:

1. Open **System Settings**, then **Privacy & Security**.
2. Scroll down and click **Open Anyway** next to the message about **Start A11y Agent.command**.
3. Double-click the file again and confirm with **Open** or **Open Anyway**.

You only have to do this once.

## Step 8: Run your first audit

1. Choose **English** or **Français** at the top. The agent remembers your choice.
2. Under **What to audit**, choose:
   - **One page** to check a single web address,
   - **A whole site** to check every page in the site's sitemap. The page explains where to find the sitemap, or
   - **One PDF** to check a PDF file's address (needs the **check PDFs** setup above).
3. Type or paste the address.
4. Check the tools you want to use. If you skipped steps 5 or 6, uncheck **WAVE API** or **Lighthouse**.
5. Select **Audit page**, **Audit site** or **Check PDF**. (The tool checkboxes are hidden for a PDF.)

Results appear below. **Export PDF** saves them as a report.

**PDFs on your pages:** after a one-page audit, any PDFs the page links to are listed with a **Check this PDF**
button. A whole-site audit checks linked PDFs on its own after the pages are done, unless you uncheck
**Also check PDFs the pages link to**. PDF results cover only what a machine can check; reading order, alt text
and tables still need a check with a screen reader.

A whole-site audit takes a while: about a minute per page with all three tools, and faster with axe alone. You can keep working while it runs,
or select **Stop audit** to end it early. What was checked so far is kept.

## Every time after that

Double-click **Start A11y Agent.command**. That's it.

**Getting updates (if you cloned with VS Code):** open the A11y_Agent folder in VS Code, go to **Source Control**,
and choose **Pull** from the **...** menu (or select the sync arrows at the bottom left). Then stop the agent and start
it again. If an update needs a new setup step, such as installing a new tool, Dave will tell you; when
**requirements.txt** changes, run the step 4 lines again.

## Good to know

- **Automated tools find only some problems.** A clean result doesn't mean a site is fully accessible.
  Menus, pop-ups, forms and checkout still need testing by hand, with a keyboard and a screen reader.
- **Check only sites you own or have permission to test.** A whole-site audit visits many pages.
- **WAVE costs money per page.** On a whole site, **One page of each type** keeps the cost low.
  The agent warns you if a run might use more WAVE credits than you have.
- **If iCloud syncs your Documents folder** (System Settings > your name > iCloud > iCloud Drive > **Desktop & Documents
  Folders**), the thousands of small files setup adds to the A11y_Agent folder will sync too, and **Optimize Mac Storage**
  can remove local copies and break the agent. To avoid that, keep the A11y_Agent folder somewhere iCloud doesn't sync,
  such as a **developer** folder in your home folder, and use that path in the `cd` lines.
- **Full results are saved** in a folder called `.a11y_agent/runs` in your home folder. The page shows
  the exact location after a whole-site audit.

## If something goes wrong

| What you see | What to do |
|---|---|
| "Could not reach the audit server" | The Terminal window from step 7 was closed. Double-click **Start A11y Agent.command** again. |
| "command not found: python3" in step 4 | Python isn't installed. Go back to step 1, then open a new Terminal window. |
| An axe error about Playwright or Chromium | Step 4 didn't finish. Paste its lines into Terminal again. |
| "WAVE_API_KEY is not configured" | Do step 5, or uncheck **WAVE API**. |
| "Lighthouse CLI not found" | Do step 6, or uncheck **Lighthouse**. |
| "EACCES: permission denied" in step 6 | Paste `sudo npm install -g lighthouse` instead, press Return, and type your Mac password (nothing shows as you type). |
| A Lighthouse error about Chrome ("No Chrome installations found") | Install [Google Chrome](https://www.google.com/chrome/), then try again. |
| "veraPDF not found" | Do the **check PDFs** steps after step 6. If you installed veraPDF somewhere else, add a line like `VERAPDF_PATH=/Applications/verapdf/verapdf` to **a11y_agent.env**. |
| Double-clicking the start file does nothing | In Terminal, paste `cd ~/Documents/A11y_Agent` and press Return, then paste `chmod +x "Start A11y Agent.command"` and press Return. Try again. |
