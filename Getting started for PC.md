# Getting started with A11y Agent on a Windows PC

**English** | [Français](Getting%20started%20for%20PC.fr.md)

A11y Agent checks web pages and PDFs for accessibility problems. You type a web address, choose a few options,
and it shows you what it found. Everything runs on your own computer.

**You don't need Claude** to use it this way. (Claude can also run the agent for you, but that setup is
for technical users. See the main [README](README.md).)

This guide is for Windows 10 and 11. On a Mac, use [Getting started for Mac](Getting%20started%20for%20Mac.md)
instead. Setup takes about 10 minutes, and **you don't need to type any commands**.

## Before you start: what to install

Here's everything in one list, so you can get it ready first. Only Python is required. The agent installs the rest
of what it needs (including the browser axe uses) by itself the first time you start it.

| What | Needed for | Where to get it |
|---|---|---|
| **Python** 3.11 or newer | The agent itself (required) | [python.org/downloads](https://www.python.org/downloads/) (step 1: check **Add python.exe to PATH**) |
| **WAVE API key** | WAVE results (optional, paid) | [wave.webaim.org/api](https://wave.webaim.org/api/) |
| **Google Chrome** | Lighthouse results (optional) | [google.com/chrome](https://www.google.com/chrome/) |
| **Node.js** (LTS version) | Lighthouse results (optional) | [nodejs.org](https://nodejs.org/) |
| **Java** (Temurin, LTS version) | PDF checks (optional) | [adoptium.net](https://adoptium.net/) |
| **veraPDF** (Greenfield) | PDF checks (optional) | [verapdf.org/software](https://verapdf.org/software/) |

You also need a Windows 10 or 11 PC with an internet connection, and the A11y Agent folder (step 2). The optional
items are explained in [Optional extras](#optional-extras); you can add them any time.

On a work laptop, your company may block installing programs. If an installer won't run, ask your IT team.

## Step 1: Install Python

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the yellow **Download Python** button.
2. Open the file you downloaded.
3. **Important:** on the first screen, check the box at the bottom that says **Add python.exe to PATH**.
   This is the step people most often miss, and nothing works without it.
4. Click **Install Now** and wait until it says **Setup was successful**. Then click **Close**.

You need Python 3.11 or newer. The download button always gives you the latest version.

## Step 2: Get the A11y Agent folder

1. Save the **A11y_Agent.zip** file you were sent. Or go to
   [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent), click the green **Code**
   button, then **Download ZIP**. You don't need a GitHub account.
2. Open your **Downloads** folder, right-click the ZIP file and choose **Extract All**, then **Extract**.
3. If the new folder has a different name (such as `A11y_Agent-main`), rename it to **A11y_Agent**.
4. Move the **A11y_Agent** folder to your user folder: in File Explorer, click the address bar, type
   **%USERPROFILE%**, press **Enter**, and drag the folder there.

Why your user folder? If OneDrive backs up your Desktop and Documents, it would also sync the thousands of small
files the agent installs. That's slow, and can cause problems. Your user folder isn't synced.

## Step 3: Start the agent (it installs itself the first time)

1. In the **A11y_Agent** folder, double-click **Start A11y Agent.bat**.
   Windows may hide the ".bat" part. If you see two files called **Start A11y Agent**, pick the one whose
   type is **Windows Batch File**. (The other one is for Macs.)

The first time, Windows may show a blue box saying **"Windows protected your PC."** If it does, click
**More info**, then **Run anyway**.

A black window opens. **The first time, it installs what the agent needs.** This takes a few minutes, and lots of
text scrolling by is normal. When it's done, it lists which optional extras are set up, and the agent opens in your
web browser.

**Keep that black window open** while you use the agent. Close it when you're done.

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

A whole-site audit takes a while: about a minute per page with all three tools, and faster with axe alone.
You can keep working while it runs, or select **Stop audit** to end it early. What was checked so far is kept.

## Every time after that

Double-click **Start A11y Agent.bat**. That's it.

**Getting updates:** download the new ZIP and replace your folder, keeping your **a11y_agent.env** file if you
added a WAVE key. Then start the agent again. If an update needs new packages, the start file installs them on its own.

## Optional extras

The agent works without these. Add any of them whenever you like.

### WAVE (paid, from WebAIM)

WAVE costs a small amount per page.

1. Get a key at [wave.webaim.org/api](https://wave.webaim.org/api/).
2. In your **A11y_Agent** folder, right-click **a11y_agent.env** and choose **Open with > Notepad**. (You may need
   **Choose another app** first. The file appears after the agent's first start.)
3. After `WAVE_API_KEY=`, paste your key with no spaces. Press **Ctrl + S** to save, then close Notepad.

Keep this file private. It's your key, and the folder is set up so it never gets uploaded to GitHub.

### Lighthouse (free, from Google)

Lighthouse runs in your own copy of Google Chrome, and it's the one extra that needs a command.

1. Install [Google Chrome](https://www.google.com/chrome/) if you don't have it.
2. Go to [nodejs.org](https://nodejs.org/), download the version marked **LTS**, and install it with the
   standard options.
3. Open the **Start** menu, type **cmd**, and press **Enter**. Paste this and press **Enter**:

   ```bat
   npm install -g lighthouse
   ```

### PDF checks (free, with veraPDF)

veraPDF needs Java.

1. Go to [adoptium.net](https://adoptium.net/) and download and install the latest **LTS** version
   (it may be called Temurin). In the installer, turn on **Set JAVA_HOME variable** and
   **Add to PATH** if you see them.
2. Go to [verapdf.org/software](https://verapdf.org/software/) and download the installer for the latest
   version. Right-click the ZIP file it downloads, choose **Extract All**, then open the extracted folder.
3. Double-click **verapdf-install.bat**. If Windows shows "Windows protected your PC," select **More info**,
   then **Run anyway**.
4. When the installer asks which parts to install, keep **veraPDF Greenfield**. Keep the suggested install folder
   (**verapdf** in your user folder) so the agent finds it on its own.

On Windows, the free [PAC](https://pac.pdf-accessibility.org/) app is also worth having for checking PDFs by hand.

After adding an extra, close the agent's black window and start the agent again. It lists what's ready.

## Good to know

- **Automated tools find only some problems.** A clean result doesn't mean a site is fully accessible.
  Menus, pop-ups, forms and checkout still need testing by hand, with a keyboard and a screen reader.
- **Check only sites you own or have permission to test.** A whole-site audit visits many pages.
- **WAVE costs money per page.** On a whole site, **One page of each type** keeps the cost low.
  The agent warns you if a run might use more WAVE credits than you have.
- **Full results are saved** in a folder called `.a11y_agent\runs` in your user folder (for example
  `C:\Users\YourName\.a11y_agent\runs`). The page shows the exact location after a whole-site audit.

## If something goes wrong

| What you see | What to do |
|---|---|
| "A11y Agent needs Python 3.11 or newer" | Do step 1, making sure **Add python.exe to PATH** is checked, then double-click the start file again. |
| "Setup stopped before this step finished" | Usually a dropped internet connection. Double-click the start file again; it picks up where it left off. |
| "Could not reach the audit server" | The agent's black window was closed. Double-click **Start A11y Agent.bat** again. |
| "WAVE_API_KEY is not configured" | Add your key (see **WAVE** above), or uncheck **WAVE API**. |
| "Lighthouse CLI not found" | Set up Lighthouse (above), or uncheck **Lighthouse**. |
| "'npm' is not recognized" | Node.js isn't installed, or Command Prompt was opened before installing it. Install Node.js, then open a new Command Prompt. |
| A Lighthouse error about Chrome ("No Chrome installations found") | Install [Google Chrome](https://www.google.com/chrome/), then try again. |
| "veraPDF not found" | Set up PDF checks (above). If you installed veraPDF somewhere else, add a line like `VERAPDF_PATH=C:\veraPDF\verapdf.bat` to **a11y_agent.env**. |
| The installer or the start file is blocked by your company | Ask your IT team. Some work laptops only allow approved programs. |
