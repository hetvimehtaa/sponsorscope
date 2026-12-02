# Decisions log

## D1 (2026-12-02): Search terms and seniority

**Context.** I probed Reed's result counts with one call per term (see PROGRESS.md, 2026-12-02 18:42). Several graduate, junior and entry-level searches return very few ads: "graduate data analyst" 41, "graduate machine learning engineer" 3, "graduate fintech analyst" 0. The plain role terms return thousands.

**Decision.**
- Collect both sets of terms:
  - the 27 level-prefixed terms (graduate, junior and entry level × 9 roles)
  - the 9 plain role terms: data analyst, business analyst, analyst, data scientist, AI engineer, machine learning engineer, fintech analyst, consulting analyst, technology analyst
- Cap each term at 1,000 results.
- Derive `seniority` (entry, mid, senior) and `role_family` from the **job title** with transparent regex rules (`src/sponsorscope/ingest/titles.py`). Reed's keyword search matches the whole ad text, so the search term alone does not show a role's level.
- The **main analysis uses entry-level ads** (seniority = entry). Mid and senior ads are reported as a comparison.

**Rules.**
- Entry: graduate, grad, junior, jnr, entry level, trainee, intern, apprentice, placement, early careers.
- Senior: senior, snr, sr, lead, principal, head, manager, director, staff, chief, VP, architect, partner.
- Everything else is mid. Entry is checked first.

**Limitation.** Many genuinely junior roles carry no level word in the title, so they fall into "mid". Entry is therefore a conservative, high-precision subset rather than all junior roles.

## D2 (2026-12-02): LLM provider and model

- Every LLM step goes through `src/sponsorscope/llm.py`. When no GEMINI_API_KEY is set, those steps are skipped and logged as "not run: no LLM key", never faked.
- The default model is `gemini-3.5-flash-lite`. The first default, `gemini-2.5-flash`, returned HTTP 404 ("no longer available to new users"). The model can be overridden with `GEMINI_MODEL`.
- Temperature is 0, and every response is cached on disk.
