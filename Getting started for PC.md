# Getting started with A11y Agent on a Windows PC

A11y Agent checks web pages for accessibility problems. You type a web address, choose a few options,
and it shows you what it found. Everything runs on your own computer.

**You don't need Claude** to use it this way. (Claude can also run the agent for you, but that setup is
for technical users. See the main [README](README.md).)

This guide is for Windows 10 and 11. On a Mac, use [Getting started for Mac](Getting%20started%20for%20Mac.md)
instead. Setup takes about 15 minutes, and you only do it once.

## What you need

- A Windows 10 or 11 PC with an internet connection
- The A11y Agent folder, as a ZIP file (step 2)
- Optional: a WAVE key from WebAIM, if you want WAVE results (step 5)
- Optional: Google Chrome and Node.js, if you want Lighthouse results (step 6)
- Optional: Java and veraPDF, if you want to check PDFs (after step 6)

Everything else, including the browser the agent uses for axe (Playwright with Chromium), is installed in step 4.

On a work laptop, your company may block installing programs. If an installer won't run, ask your IT team.

## Step 1: Install Python

Python is the free program the agent runs on.

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the yellow **Download Python** button.
2. Open the file you downloaded.
3. **Important:** on the first screen, check the box at the bottom that says **Add python.exe to PATH**.
   This is the step people most often miss, and nothing works without it.
4. Click **Install Now** and wait until it says **Setup was successful**. Then click **Close**.

You need Python 3.11 or newer. The download button always gives you the latest version.

## Step 2: Get the A11y Agent folder

1. Save the **A11y_Agent.zip** file you were sent. (Or, if you have access to the project on GitHub, go to
   [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent), click the green **Code**
   button, then **Download ZIP**.)
2. Open your **Downloads** folder, right-click the ZIP file and choose **Extract All**, then **Extract**.
3. If the new folder has a different name (such as `A11y_Agent-main`), rename it to **A11y_Agent**.
4. Move the **A11y_Agent** folder to your **Documents** folder.

## Step 3: Open Command Prompt in the folder

Command Prompt is a Windows app where you type commands. You'll only need it for the next step.

1. Open the **A11y_Agent** folder in File Explorer.
2. Click in the address bar at the top of the window (where the folder's location is shown).
3. Type **cmd** and press **Enter**.

A black window opens, already pointed at the A11y_Agent folder.

## Step 4: Install what the agent needs

Copy each line below, paste it into the Command Prompt window (right-click or **Ctrl + V**), and press
**Enter**. Wait for each one to finish (the blinking cursor comes back) before you paste the next.

```bat
py -m venv .venv
```

```bat
.venv\Scripts\pip install -r requirements.txt
```

```bat
.venv\Scripts\playwright install chromium
```

The last two download several files and can take a few minutes. Lots of text scrolling by is normal.

If you see **"'py' is not recognized"**, Python isn't installed correctly. Go back to step 1, run the
installer again, and make sure **Add python.exe to PATH** is checked. Then close Command Prompt and open it
again as in step 3.

## Step 5 (optional): Add your WAVE key

WAVE is one of the three checking tools. It's run by WebAIM and costs a small amount per page. You can
skip this step and use the other two tools for free.

1. Get a key at [wave.webaim.org/api](https://wave.webaim.org/api/).
2. In the same Command Prompt window, paste these two lines, one at a time:

   ```bat
   copy .env.example a11y_agent.env
   ```

   ```bat
   notepad a11y_agent.env
   ```

3. Notepad opens. After `WAVE_API_KEY=`, paste your key with no spaces. Press **Ctrl + S** to save, then close Notepad.

Use these commands rather than creating the file yourself: Notepad would otherwise save it as
`a11y_agent.env.txt`, and the agent wouldn't find your key.

Keep this file private. It's your key, and the folder is set up so it never gets uploaded to GitHub.

## Step 6 (optional): Add Lighthouse

Lighthouse is Google's free checking tool. It needs Node.js, and it runs in your own copy of
[Google Chrome](https://www.google.com/chrome/), so install Chrome first if you don't have it.

1. Go to [nodejs.org](https://nodejs.org/), download the version marked **LTS**, and install it with the
   standard options.
2. Close Command Prompt, open a new one in the folder (step 3), then paste this and press **Enter**:

   ```bat
   npm install -g lighthouse
   ```

If you skip this, just uncheck **Lighthouse** when you run an audit.

## Also optional: check PDFs

The agent can check PDFs for accessibility with **veraPDF**, a free tool. It needs Java.

1. Go to [adoptium.net](https://adoptium.net/) and download and install the latest **LTS** version
   (it may be called Temurin). In the installer, turn on **Set JAVA_HOME variable** and
   **Add to PATH** if you see them.
2. Go to [verapdf.org/software](https://verapdf.org/software/) and download the installer for the latest
   version. Right-click the ZIP file it downloads, choose **Extract All**, then open the extracted folder.
3. Double-click **verapdf-install.bat**. If Windows shows "Windows protected your PC," select **More info**,
   then **Run anyway**.
4. When the installer asks which parts to install, keep **veraPDF Greenfield**. Keep the suggested install folder
   (**verapdf** in your user folder) so the agent finds it on its own.

If you skip this, the agent still works; it just tells you PDFs weren't checked. On Windows, the free
[PAC](https://pac.pdf-accessibility.org/) app is also worth having for checking PDFs by hand.

## Step 7: Start the agent

1. In the **A11y_Agent** folder, double-click **Start A11y Agent.bat**.
   Windows may hide the ".bat" part. If you see two files called **Start A11y Agent**, pick the one whose
   type is **Windows Batch File**. (The other one is for Macs.)
2. A black window opens, and then the agent opens in your web browser.

**Keep that black window open** while you use the agent. Close it when you're done.

The first time, Windows may show a blue box saying **"Windows protected your PC."** If it does:

1. Click **More info**.
2. Click **Run anyway**.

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

A whole-site audit takes a while: about a minute per page with all three tools, and faster with axe alone.
You can keep working while it runs, or select **Stop audit** to end it early. What was checked so far is kept.

## Every time after that

Double-click **Start A11y Agent.bat**. That's it.

## Good to know

- **Automated tools find only some problems.** A clean result doesn't mean a site is fully accessible.
  Menus, pop-ups, forms and checkout still need testing by hand, with a keyboard and a screen reader.
- **Check only sites you own or have permission to test.** A whole-site audit visits many pages.
- **WAVE costs money per page.** On a whole site, **One page of each type** keeps the cost low.
  The agent warns you if a run might use more WAVE credits than you have.
- **Full results are saved** in a folder called `.a11y_agent\runs` in your user folder (for example
  `C:\Users\YourName\.a11y_agent\runs`). The page shows the exact location after a whole-site audit.
- **If your Documents folder is in OneDrive,** setup copies many small files into it, which OneDrive will
  sync. That's fine, just slower. To avoid it, put the A11y_Agent folder somewhere OneDrive doesn't sync.

## If something goes wrong

| What you see | What to do |
|---|---|
| "Could not reach the audit server" | The black window from step 7 was closed. Double-click **Start A11y Agent.bat** again. |
| "'py' is not recognized" | Python isn't installed, or **Add python.exe to PATH** wasn't checked. Redo step 1, then open a new Command Prompt. |
| "Can't find the .venv folder" when you start the agent | Step 4 hasn't been done in this folder. Do step 4, then try again. |
| An axe error about Playwright or Chromium | Step 4 didn't finish. Paste its lines into Command Prompt again. |
| "WAVE_API_KEY is not configured" | Do step 5, or uncheck **WAVE API**. |
| "Lighthouse CLI not found" | Do step 6, or uncheck **Lighthouse**. |
| A Lighthouse error about Chrome ("No Chrome installations found") | Install [Google Chrome](https://www.google.com/chrome/), then try again. |
| "veraPDF not found" | Do the **check PDFs** steps after step 6. If you installed veraPDF somewhere else, add a line like `VERAPDF_PATH=C:\veraPDF\verapdf.bat` to **a11y_agent.env** (step 5 shows how to open it). |
| "'npm' is not recognized" in step 6 | Node.js isn't installed, or Command Prompt was opened before installing it. Install Node.js, then open a new Command Prompt. |
| The installer or the start file is blocked by your company | Ask your IT team. Some work laptops only allow approved programs. |
