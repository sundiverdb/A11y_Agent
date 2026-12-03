# Getting started with A11y Agent on a Mac

**English** | [Français](Getting%20started%20for%20Mac.fr.md)

A11y Agent checks web pages and PDFs for accessibility problems. You type a web address, choose a few options,
and it shows you what it found. Everything runs on your own computer.

**You don't need Claude** to use it this way. (Claude can also run the agent for you, but that setup is
for technical users. See the main [README](README.md).)

This guide is for a Mac. On a Windows PC, use [Getting started for PC](Getting%20started%20for%20PC.md) instead.
Setup takes about 10 minutes, and **you don't need to type any commands**.

## Before you start: what to install

Here's everything in one list, so you can get it ready first. Only Python is required. The agent installs the rest
of what it needs (including the browser axe uses) by itself the first time you start it.

| What | Needed for | Where to get it |
|---|---|---|
| **Python** 3.11 or newer | The agent itself (required) | [python.org/downloads](https://www.python.org/downloads/) (step 1) |
| **WAVE API key** | WAVE results (optional, paid) | [wave.webaim.org/api](https://wave.webaim.org/api/) |
| **Google Chrome** | Lighthouse results (optional) | [google.com/chrome](https://www.google.com/chrome/) |
| **Node.js** (LTS version) | Lighthouse results (optional) | [nodejs.org](https://nodejs.org/) |
| **Java** (Temurin, LTS version) | PDF checks (optional) | [adoptium.net](https://adoptium.net/) |
| **veraPDF** (Greenfield) | PDF checks (optional) | [verapdf.org/software](https://verapdf.org/software/) |

You also need a Mac with an internet connection, and the A11y Agent folder (step 2). The optional items are
explained in [Optional extras](#optional-extras); you can add them any time.

## Step 1: Install Python

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the yellow **Download Python** button.
2. Open the file you downloaded and follow the installer. Click **Continue** and **Agree** until it's done.
3. When it finishes, open **Applications**, then the **Python 3** folder (for example **Python 3.13**), and
   double-click **Install Certificates.command**. A window opens, runs for a moment, and says it's done.
   You can close it. (The installer sometimes opens this folder for you.)

You need Python 3.11 or newer. The download button always gives you the latest version.

## Step 2: Get the A11y Agent folder

1. Go to the project's page: [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent).
   You don't need a GitHub account.
2. Click the green **Code** button, then **Download ZIP**.
3. Open your **Downloads** folder and double-click the ZIP file to unzip it.
4. Rename the new folder to **A11y_Agent** (it may be called `A11y_Agent-main`).
5. In Finder, choose **Go > Home**, and move the **A11y_Agent** folder there.

Why your home folder? If iCloud syncs your Desktop and Documents, it would also sync the thousands of small files
the agent installs, and that can break it. Your home folder isn't synced.

**If you use VS Code,** you can clone the project instead. Then you can get updates with one click later.

1. Open VS Code. Press **Command + Shift + P**, type **Git: Clone**, and press **Return**.
2. Paste `https://github.com/sundiverdb/A11y_Agent.git` and press **Return**.
3. Choose where to save it: a folder for code projects that iCloud doesn't sync, such as **developer/GitHub** in your
   home folder. Select **Open** when it's done.

If your Mac asks to install the **command line developer tools** (Git needs them), select **Install**, wait for it
to finish, then try again.

## Step 3: Start the agent (it installs itself the first time)

1. Open your **A11y_Agent** folder in Finder.
2. Double-click **Start A11y Agent.command**.

The first time, your Mac may say it can't open the file because it's from the internet. If it does:

1. Open **System Settings**, then **Privacy & Security**.
2. Scroll down and click **Open Anyway** next to the message about **Start A11y Agent.command**.
3. Double-click the file again and confirm with **Open** or **Open Anyway**.

A Terminal window opens. **The first time, it installs what the agent needs.** This takes a few minutes, and lots of
text scrolling by is normal. When it's done, it lists which optional extras are set up, and the agent opens in your
web browser.

**Keep that Terminal window open** while you use the agent. Close it when you're done.

If Python isn't installed yet, the window says so and opens python.org for you. Do step 1, then double-click the
start file again.

## Step 4: Run your first audit

1. Choose **English** or **Français** at the top. The agent remembers your choice.
2. Under **What to audit**, choose:
   - **One page** to check a single web address,
   - **A whole site** to check every page in the site's sitemap. The page explains where to find the sitemap, or
   - **One PDF** to check a PDF, by its web address or with **Choose File** for a PDF on your computer
     (needs the PDF extra).
3. Type or paste the address.
4. Check the tools you want to use. Uncheck **WAVE API** or **Lighthouse** if you haven't set them up.
5. Select **Audit page**, **Audit site** or **Check PDF**. (The tool checkboxes are hidden for a PDF.)

Results appear below. **Export PDF** saves them as a report.

**PDFs on your pages:** after a one-page audit, any PDFs the page links to are listed with a **Check this PDF**
button. A whole-site audit checks linked PDFs on its own after the pages are done, unless you uncheck
**Also check PDFs the pages link to**. PDF results cover only what a machine can check; reading order, alt text
and tables still need a check with a screen reader.

A whole-site audit takes a while: about a minute per page with all three tools, and faster with axe alone. You can
keep working while it runs, or select **Stop audit** to end it early. What was checked so far is kept.

## Every time after that

Double-click **Start A11y Agent.command**. That's it.

**Getting updates:** download the ZIP again and replace your folder, keeping your **a11y_agent.env** file if you
added a WAVE key. If you cloned with VS Code, open the folder in VS Code, go to **Source Control**, and choose
**Pull** from the **...** menu. Then close the agent's Terminal window and start it again. If an update needs new
packages, the start file installs them on its own.

## Optional extras

The agent works without these. Add any of them whenever you like.

### WAVE (paid, from WebAIM)

WAVE costs a small amount per page.

1. Get a key at [wave.webaim.org/api](https://wave.webaim.org/api/).
2. In your **A11y_Agent** folder, right-click **a11y_agent.env** and choose **Open With > TextEdit**.
   (The file appears after the agent's first start.)
3. After `WAVE_API_KEY=`, paste your key with no spaces. Save and close the file.

Keep this file private. It's your key, and the folder is set up so it never gets uploaded to GitHub.

### Lighthouse (free, from Google)

Lighthouse runs in your own copy of Google Chrome, and it's the one extra that needs a command.

1. Install [Google Chrome](https://www.google.com/chrome/) if you don't have it.
2. Go to [nodejs.org](https://nodejs.org/) and download and install the version marked **LTS**.
3. Press **Command + Space**, type **Terminal**, and press **Return**. Paste this and press **Return**:

   ```bash
   npm install -g lighthouse
   ```

### PDF checks (free, with veraPDF)

veraPDF needs Java.

1. Go to [adoptium.net](https://adoptium.net/) and download and install the latest **LTS** version
   (it may be called Temurin). Choose the installer that matches your Mac (Apple chip or Intel).
2. Go to [verapdf.org/software](https://verapdf.org/software/) and download the installer for the latest
   version. Open the ZIP file it downloads.
3. In the folder that opens, double-click **verapdf-install**. If your Mac blocks it, open **System Settings**,
   go to **Privacy & Security**, and select **Open Anyway**.
4. When the installer asks which parts to install, keep **veraPDF Greenfield**. Keep the suggested install folder
   (**verapdf** in your home folder) so the agent finds it on its own.

After adding an extra, close the agent's Terminal window and start the agent again. It lists what's ready.

## Good to know

- **Automated tools find only some problems.** A clean result doesn't mean a site is fully accessible.
  Menus, pop-ups, forms and checkout still need testing by hand, with a keyboard and a screen reader.
- **Check only sites you own or have permission to test.** A whole-site audit visits many pages.
- **WAVE costs money per page.** On a whole site, **One page of each type** keeps the cost low.
  The agent warns you if a run might use more WAVE credits than you have.
- **Full results are saved** in a folder called `.a11y_agent/runs` in your home folder. The page shows
  the exact location after a whole-site audit.

## If something goes wrong

| What you see | What to do |
|---|---|
| "A11y Agent needs Python 3.11 or newer" | Do step 1, then double-click the start file again. |
| "Setup stopped before this step finished" | Usually a dropped internet connection. Double-click the start file again; it picks up where it left off. |
| "Could not reach the audit server" | The agent's Terminal window was closed. Double-click **Start A11y Agent.command** again. |
| Double-clicking the start file does nothing | Press **Command + Space**, type **Terminal**, press **Return**, then type `chmod +x ` (with a space at the end), drag **Start A11y Agent.command** into the window, and press **Return**. Try again. |
| "WAVE_API_KEY is not configured" | Add your key (see **WAVE** above), or uncheck **WAVE API**. |
| "Lighthouse CLI not found" | Set up Lighthouse (above), or uncheck **Lighthouse**. |
| "EACCES: permission denied" when installing Lighthouse | Paste `sudo npm install -g lighthouse` instead, press **Return**, and type your Mac password (nothing shows as you type). |
| A Lighthouse error about Chrome ("No Chrome installations found") | Install [Google Chrome](https://www.google.com/chrome/), then try again. |
| "veraPDF not found" | Set up PDF checks (above). If you installed veraPDF somewhere else, add a line like `VERAPDF_PATH=/Applications/verapdf/verapdf` to **a11y_agent.env**. |
