# A11y Agent

**English** | [Français](README.fr.md)

New to this? Start with the step-by-step Getting started guide for [Mac](Getting%20started%20for%20Mac.md) or [Windows PC](Getting%20started%20for%20PC.md). You don't need Claude to use the agent in your browser.

Audits web pages with axe-core, WAVE and Lighthouse, and PDFs with veraPDF. It works from a browser UI (`a11yagent.html`) or as an MCP server for Claude and other MCP clients.

Automated tools catch only part of WCAG. A clean result does not show conformance, and these tools don't exercise menus, dialogs or checkout flows.

## Set up the MCP server

Requires Python 3.11+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium
cp .env.example a11y_agent.env   # then add your WAVE key
```

Lighthouse is optional: `npm install -g lighthouse`.

Asqatasun is optional. It runs RGAA audits on a self-hosted [Asqatasun](https://asqatasun.org/) server. Set `ASQATASUN_URL`, `ASQATASUN_USER` and `ASQATASUN_PASSWORD` in `a11y_agent.env` (see `.env.example`), then check **RGAA (Asqatasun)** on the browser page, or add `asqatasun` to the tools in Claude. The server loads the page itself, so it must be able to reach it. Each page takes a minute or more, so it is sampled per template like WAVE and Lighthouse. Each failed test comes with its official RGAA title, in French, and a link to the test on the [official RGAA site](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/). That site only shows the current version, 4.1.2, so an RGAA 4.0 audit shows the 4.0 title but links to the matching 4.1.2 test.

PDF checks are optional: install Java and [veraPDF](https://verapdf.org/software/) (Greenfield). The agent looks for
`VERAPDF_PATH` (environment or `a11y_agent.env`), then `verapdf` on the PATH, then `~/verapdf/verapdf`
(`verapdf.bat` on Windows). Without it, PDF checks are skipped with a note.

Add this to your MCP client's settings. In the Claude desktop app that file is `claude_desktop_config.json`. Use absolute paths, then restart the app.

```json
{
  "mcpServers": {
    "a11y-agent": {
      "command": "/absolute/path/to/A11y_Agent/.venv/bin/python",
      "args": ["/absolute/path/to/A11y_Agent/mcp_server.py"]
    }
  }
}
```

## Tools

| Tool | What it does |
|---|---|
| `audit_url` | Audits one page; axe also lists the PDFs it links to |
| `check_pdf` | Checks one PDF (web address or local file) against PDF/UA-1 with veraPDF |
| `start_batch_audit` | Starts a background audit from a URL list or `sitemap_url`; with `check_pdfs` (on by default) it also checks the PDFs the pages link to |
| `get_batch_status` | Shows progress |
| `get_batch_report` | Summarizes results and writes `pages.csv`, `issues.csv` and, when PDFs were checked, `documents.csv` |
| `make_site_report` | Writes `site-report.pdf` (or `rapport-site.pdf` in French) into the run's folder: a summary, one finding per issue with its pages, code and a screenshot, then the W3C Easy Checks |
| `stop_batch_audit` | Stops after the current page |
| `resume_batch_audit` | Continues a run, skipping saved pages |
| `list_batch_audits` | Lists saved runs |
| `check_wave_credits` | Shows the WAVE credit balance saved from the last WAVE request (free); `live=True` makes a small paid WAVE request to refresh it |
| `list_access_topics` | Lists the access topics from Microsoft's Accessibility Considerations Toolkit |
| `get_access_consideration` | Returns one topic's checklist, assistive-tech models and test strategies, with required safeguards |
| `get_evaluation_guide` | Returns a methodology or heuristics document, such as the severity scale |
| `get_wcag_criterion` | Returns one WCAG 2.2 success criterion's text, for annotating findings |

Results are saved in `~/.a11y_agent/runs/<run_id>/`. Import the CSV files into Google Sheets or Excel. To read through a site audit, use **Open report (PDF)** on the agent's page (or ask Claude to run `make_site_report`). The PDF has one finding per issue, with the pages it was found on, a code example and a screenshot from the first page where it appeared. The W3C Easy Checks run on one page of each page type (up to 5). Screenshots are kept in the run's `evidence` folder.

## Accessibility Considerations Toolkit

The four toolkit tools cover what axe, WAVE and Lighthouse can't: keyboard, screen reader, zoom,
voice and cognitive checks, organized by EN 301 549. They read a pinned copy of
[Microsoft's toolkit](https://github.com/microsoft/Microsoft-Accessibility/tree/main/Accessibility-Considerations-Toolkit)
in `vendor/ms-act/`, so they work offline and don't change unless you update the copy.
See `vendor/ms-act/VENDORED.md` for the pinned commit, licenses and update steps.

## W3C Easy Checks

Single-page audits also run the nine bookmarklets from W3C WAI's
[Easy Checks – A First Review of Web Accessibility](https://www.w3.org/WAI/test-evaluate/easy-checks/)
(page title, language, headings, image alt text, color contrast, keyboard focus, skip link,
form field labels, required fields). Each runs unchanged on a fresh load of the page, and the
report shows a screenshot of each result for a person to review.

**Credit:** Easy Checks is by the W3C Web Accessibility Initiative (WAI), edited by Kevin White and
Shawn Lawton Henry. The bookmarklets were adapted by Kevin White (W3C) from work by Paul Adam,
Hinderling Volkart, Ian Lloyd and Jim Thatcher. Copyright © World Wide Web Consortium (W3C®), used
with attribution. The report credits them wherever the checks appear. See
`vendor/w3c-easy-checks/VENDORED.md` for full acknowledgements, the source commit and terms.

## Use the browser page

1. Double-click `Start A11y Agent.command` in Finder. The first time, it runs `setup_agent.py`
   (creates `.venv`, installs `requirements.txt` and Playwright's Chromium, and reinstalls when `requirements.txt`
   changes). It starts the local server and opens `a11yagent.html`; close its Terminal window to stop the server. (Or run
   `.venv/bin/python audit_server.py` and open the page yourself.)
2. Pick **English** or **Français** at the top. The choice is remembered, and the page opens in French when the
   browser is set to French.
3. Choose **One page** and enter a page address, **A whole site** and enter its sitemap
   (usually `/sitemap.xml`; WordPress uses `/wp-sitemap.xml`, or `/sitemap_index.xml` with Yoast SEO),
   or **One PDF** and enter a PDF's address or choose a PDF file on your computer. After a one-page audit, PDFs linked from the page are listed
   with a **Check this PDF** button.
4. For a whole site, choose where WAVE and Lighthouse run. **One page of each type** keeps WAVE
   credit use low; axe still checks every page.

Site audits use the same engine as the MCP batch tools: results are saved under
`~/.a11y_agent/runs/`, the page shows progress and a summary, and **Stop audit** ends the run
after the current page.

## Share the agent with people you trust

One Mac can run the agent for several people, who open it in a browser over [Tailscale](https://tailscale.com/)
with a free HTTPS certificate. Only the people you list get in, each person sees only their own results, WAVE is off
unless you allow it, and private network addresses are refused. The steps are in
[Sharing the agent](Sharing%20the%20agent.md).

## Batch behavior

- **Pacing:** one page at a time, with a 2-second delay by default.
- **WAVE credits:** WAVE and Lighthouse run on the first page of each template. Set `sampled_tools_per_template` to 0 to run them on every page. The start result shows the planned request count.
- **Blocking:** a page returning 403, 429 or 503 is retried once after 60 seconds. Five blocked pages in a row pause the run.
- **PDFs:** after the pages, up to 50 PDFs linked from them (or listed in the sitemap) are checked with veraPDF,
  one at a time. `documents.csv` has one row per PDF. veraPDF covers only the machine-checkable part of
  PDF/UA; WCAG numbers are approximate, and reading order, alt text quality and tables need a manual check.
- **Grouping:** `issues.csv` lists each rule once, with its affected page count and templates. Template names are guessed from URL paths.

## Test

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests/
```

## License

A11y Agent is released under the [MIT License](LICENSE). Anyone may fork, use and adapt it,
including in commercial work, as long as the copyright and license notice stay with the code.

The vendored Microsoft Accessibility Considerations Toolkit in `vendor/ms-act/` keeps its own
license: MIT from Microsoft, plus W3C document license terms for the WCAG and cognitive
accessibility material it adapts. See `vendor/ms-act/VENDORED.md` for details.

The W3C WAI Easy Checks bookmarklets in `vendor/w3c-easy-checks/` are W3C material, used
unchanged and with attribution under W3C's terms. See `vendor/w3c-easy-checks/VENDORED.md`.
