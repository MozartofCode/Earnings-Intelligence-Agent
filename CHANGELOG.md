# Changelog

## 1.3.0 — 2026-12-10
- **Lean mode.** `--brief` digests for facts, statements, insiders, filing diffs and earnings releases cut script output 4–9×; skills use them by default.
- **New tools.** `edgar.py releases` pulls guidance/KPI lines from the last N earnings releases in one call; `transcript-decoder/scripts/transcript_stats.py` splits a call into prepared remarks/questions/answers and scores tone, hedging and topic changes vs. the prior call.
- **Data fixes.** Stock-split restatement of per-share data and share counts; stale tags dropped; financing flows (debt issued/repaid, stock issued, RSU tax withholding); next-earnings estimate from the same quarter last year; next-day and event-day reaction averages.
- **Reports.** Second y-axis for charts (`"axis": "right"`); Markdown KPI deltas fixed.
- **Skill fixes** from live tests of 8 skills (tearsheet, statements, preview, guidance, KPIs, capital allocation, insiders, transcripts): just-reported checks, special dividends, sell-to-cover sales, 13D/13G subject checks, cost-guide scoring, discontinued KPIs, recalibrated tone thresholds.
- **Claude.ai zips rebuilt**; they now also bundle sibling reference docs.

## 1.2.0 — 2026-11-18
- **New skill: `short-report-check`.** It fact-checks a short-seller report against the company's SEC filings. Each allegation is split out, tested and labeled Supported / Partly supported / Contradicted / Not verifiable / Opinion, with citations and the events since the report. It is neutral by design.
- **New script: `evidence.py`.** It searches terms across several filings with per-filing mention counts, and scans for red-flag events (auditor changes, restatements, listing notices, late filings, executive departures and company responses).
- **Tests:** a new eval case (a synthetic Apple short report with known answers). Also a real end-to-end example on Hindenburg's 2024 Super Micro report.
- **Fixes:**
  - fetching an 8-K by accession keeps its main document
  - NT late-filing notices are readable
  - reaction fields renamed to `event_day_move_pct` / `next_day_move_pct`
  - report template no longer scrolls sideways with wide tables
- **Updated:** 21 skills in all docs, the banner and the demo video.

## 1.1.0 — 2026-11-18
Hardened by real end-to-end runs: a blind A/B against plain Claude (earnings-desk won 4 of 5, tied 1, lost 0) and a full 8-agent deep dive on MSFT. Over 40 issues found and fixed.
- **Proof:** eval suite for `claude plugin eval` plus blind A/B results (`plugins/earnings-desk/evals/`).
- **New example:** MSFT deep dive with its complete audit trail.
- **Data accuracy:**
  - fiscal labels (`FY27 Q1`) for every fiscal calendar
  - 16-week retail quarters (Costco-style)
  - lease-aware FCF (`fcf_incl_finance_leases`)
  - finance-lease debt in the DCF
  - Oracle-style debt tags; NVDA's switch to the `DebtSecuritiesCurrent` tag
  - SG&A fallback
  - ROIC on equity + debt
  - EDGAR history pages for heavy filers
  - insider window reporting
- **Analysis:**
  - implied revenue CAGR in the reverse DCF
  - a bank/insurer workflow
  - comps distortion flags
  - filing diffs that rejoin page-split paragraphs and return saved filing paths
  - `--accession` for releases
- **Skills:**
  - `${CLAUDE_SKILL_DIR}` paths
  - inline citations in every chat answer
  - project-local work folder
  - zsh-safe commands
  - no hard-coded answers in examples
- **Desk:** role-prefixed data files for parallel agents, one valuation convention, clearer conviction and kill-criteria rules.

## 1.0.1 — 2026-11-18
- Repository is now skills-only: removed the landing-page site, CI workflows and repo helper scripts.
- Install commands and plugin metadata point at MozartofCode/Earnings-Intelligence-Agent.

## 1.0.0 — 2026-11-16
First public release.
- 20 skills across six desks: orchestration, data & foundations, earnings season, forensics & quality, valuation & competition, thesis desk.
- 8 specialist subagents (data, earnings, forensics, valuation, industry, bull, bear, portfolio manager) orchestrated by `/earnings-desk:deep-dive`.
- Keyless SEC EDGAR toolkit: normalized XBRL financials with true quarterly cash flows, section-level filing text, 8-K earnings releases, Form 4 insiders.
- Tested analysis scripts: statements, forensic scores, reverse DCF, filing redlines, comps.
- Shared editorial HTML report template (light/dark, print-ready, charts, sources).
