# Hand-off: A11y Agent

Last updated: November 26, 2026. Read this first when picking up work on the agent.

## Where things stand

- All work is on `main` (latest: French README, MIT license). 76 tests pass:
  `cd ~/developer/GitHub/A11y_Agent && .venv/bin/python -m pytest tests/unit tests/integration/test_audit_server.py`
- Two ways in:
  - **MCP server** `a11y-agent` (`mcp_server.py`), loaded by the Claude desktop app.
  - **Browser page** `a11yagent.html` with `audit_server.py`; double-click `Start A11y Agent.command` (Mac)
    or `Start A11y Agent.bat` (Windows). Beginner guides: `Getting started for Mac.md` (also in French) and
    `Getting started for PC.md`.
    One page, a whole site from its sitemap, or one PDF. English and French (switch at the top; strings live in the
    `STR` table in the page's script, so any new text needs both languages).
- Batch runs and results: `~/.a11y_agent/runs/`. WAVE balance: `~/.a11y_agent/wave_credits.json`
  (`check_wave_credits`). WAVE runs on one page per page type unless asked otherwise.
- Install: the Start launchers (.command and .bat) run `setup_agent.py` (stdlib only) with a Python 3.11+ they
  find: it creates `.venv`, installs requirements and Playwright Chromium, makes `a11y_agent.env`, and reinstalls
  when `requirements.txt` changes (marker in `.venv/a11y-setup.json`). The guides need no Terminal except Lighthouse.
- PDFs: `auditors/pdf_runner.py` runs veraPDF (PDF/UA-1, `--format mrr`). Site audits check up to 50 linked PDFs
  after the pages (`documents.csv`); MCP tool `check_pdf`; `POST /pdf` (web address) and `POST /pdf/upload` (raw PDF bytes + `X-File-Name`) for the page.
  Needs Java + veraPDF; skipped with a note if missing. The report parser was written from veraPDF's
  documented format and tested with sample XML: confirm against a real veraPDF run.
- Single-page audits: element screenshots + code snippets per violation, and the nine W3C WAI Easy Checks
  bookmarklets (vendor/w3c-easy-checks, run unchanged by auditors/easy_checks.py; always credit W3C WAI,
  Kevin White and the original authors: see VENDORED.md). Report = summary, findings, Easy Checks.
- Microsoft's Accessibility Considerations Toolkit is pinned in `vendor/ms-act/`; see its `VENDORED.md` before updating.

## Next up

1. **Reports for several standards** from one set of results: WCAG 2.2, Section 508, EN 301 549
   (Canada federal and EU), RGAA 4.1.2 (France, in French), SGQRI 008 3.0 (Quebec, in French).
   One mapping data file per standard, so RGAA 5 or a 508 update means swapping a file.
   Start with Section 508. Reports are drafts: anything based only on automated scans is marked "to confirm".
   Open choice for the page: radio buttons, dropdown, or checkboxes (clients often need two reports).
2. **Testing behind a login**: save a signed-in Playwright session after a manual login (MFA and SSO included),
   then recorded task flows that run axe at every step. WAVE's online API can't see signed-in pages.
   Never commit session files or credentials. Practice on the OrangeHRM demo, then a WordPress admin
   with an Editor test user. Only test real SaaS products with written permission.
3. Later: Storybook story audits, when a project needs them.

## Conventions

- Never push to `main`: use `claude/...` branches and pull requests.
- Terminal instructions start with `cd ~/developer/GitHub/A11y_Agent`.
- UI labels say what the user wants to do ("Audit site"), not the mechanics ("Run").
- The pages the agent produces must meet WCAG 2.2 AA themselves.
