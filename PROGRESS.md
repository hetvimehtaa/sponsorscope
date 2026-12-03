# PROGRESS

Running log for SponsorScope. Each number below comes from a command that was actually run.

## 2026-12-02: Pre-flight (`make preflight`)

| Check | Result |
|---|---|
| Python | 3.11.18 (Homebrew `/opt/homebrew/bin/python3.11`; the default `python3` is Anaconda 3.13, which is not used) |
| git | 2.39.5 (Apple Git-154) |
| `.env` | **missing**: REED_API_KEY MISSING, GEMINI_API_KEY MISSING (only presence is checked; values are never printed) |
| data/raw | `sponsor_register.csv` (downloaded today, see below) |
| Internet | gov.uk 200; Reed API `/search` 401 without a key, so it is reachable and needs the key |
| Free disk | 208 GB |
| Docker | not installed, so Docker steps are skipped for now (Phase 9 Dockerfile will be marked untested) |
| Machine | macOS 26.3.1, Apple M4 (arm64) |

## 2026-12-02: Phase 0, scaffolding (status: PASS)

**Done.**
- Created the `.venv` virtual environment with python3.11.
- Pinned dependencies in `requirements.txt` (runtime) and `requirements-dev.txt` (dev). Packages are installed only into `.venv`.
- Created the repo folders from the brief, plus `data/cache` and `docs/figures`.
- Wrote `pyproject.toml`, which configures ruff and pytest and makes the package installable in editable mode.
- Added a Makefile with these targets: setup, lint, format, test, preflight, register, collect, warehouse, quality, run, revalidate (placeholder) and check-phase0 to check-phase3.
- Pre-commit runs ruff check and ruff format and blocks `.env`.
- Ran `git init` on branch `main`. Nothing is committed yet.
- `.gitignore` excludes `data/*` (except `data/manifest.md`), `.env`, `.venv`, caches and `mlruns`.
- `.env.example` lists the key names with empty values.

**Commands.** `make setup`, `make lint`, `make test`, `pre-commit run --all-files`

**Results.**
- `make lint`: all checks passed, 36 files formatted.
- `make test`: 30 passed. Every test uses synthetic data only, and the test files say so.

**Decisions.**
- Requirements are pinned for Phases 0 to 3 only. Heavier packages (torch, sentence-transformers, lightgbm, shap, mlflow, chromadb, fastapi, streamlit) will be added and pinned when their phases start. This keeps the setup fast and avoids pinning packages nothing uses yet.
- `pyproject` sets `pythonpath=["."]` so tests can share synthetic fixtures.
- DuckDB 2.0 raises an error if a result is left half-read. The code therefore always reads results with `fetchall()` and never with `fetchone()`.

## 2026-12-02: Phase 1, data collection and warehouse (status: code ready, waiting for REED_API_KEY)

**Done (no key needed).**
- **Sponsor register.** `make register` (`src/sponsorscope/ingest/register.py`) finds the latest CSV through the GOV.UK content API.
  - Downloaded the *Register of Worker and Temporary Worker licensed sponsors* dated **2026-12-02**: 10,906,518 bytes.
  - Provenance (URL, SHA-256, licence) is recorded in `data/manifest.md`.
- **Register in DuckDB.** `make warehouse` loaded table `sponsor_register` into `data/processed/sponsorscope.duckdb`.
  - It has **142,569 rows** and **127,199 distinct organisation names**, validated with pandera.
  - Largest routes: Skilled Worker 122,667; Global Business Mobility (Senior or Specialist Worker) 10,371.
- **Reed collector.** `src/sponsorscope/ingest/reed_collector.py`:
  - Uses the search endpoint, then the details endpoint for each unique job ID.
  - Pages through results 100 at a time, with a cap per search term (default 1,000).
  - Throttles to 0.5 s between calls and retries 429 and 5xx errors with exponential backoff, up to 6 attempts.
  - Caches each raw JSON response with an atomic write, so a re-run skips everything already fetched.
  - Runs a second, search-only pass with `postedByRecruitmentAgency=true` to tag agency ads.
  - Never prints or logs the key.
  - Search terms: graduate, junior and entry level × data analyst, business analyst, analyst, data scientist, AI engineer, machine learning engineer, fintech analyst, consulting analyst and technology analyst. That makes 27 terms.
- **Cleaning** (`ingest/cleaning.py`):
  - Takes salary from Reed's yearly fields.
  - Drops hourly, daily, non-GBP and implausible salaries (outside £10k to £300k), and keeps `salary_disclosed` with a `salary_reason`.
  - Strips HTML from the description.
  - Flags agency ads, from the Reed API filter first and then an employer-name pattern.
  - Removes duplicates: first by job ID, then by a content hash of employer, title, location and text.
  - Redacts recruiter emails, phone numbers and named contacts (`guardrails/pii.py`).
- **Validation.** pandera schemas are in `ingest/schemas.py`.
- **Quality report.** `make quality` writes `docs/data_quality.md` from real DuckDB counts.
- **Phase check.** `make check-phase1` checks the tables, the schema and the report, and reports the count against the 3,000 target.

**Not done yet.** These need `REED_API_KEY`: `make collect`, then `make warehouse quality check-phase1`. A full run makes about 27 terms × up to 10 search pages × 2 passes, plus one details call per unique ad. At 0.5 s per call, expect roughly 30 to 60 minutes. The run can be resumed if interrupted.

## 2026-12-02: Phase 2 and Phase 3 pieces that need no key (status: code and unit tests only)

- **Phase 2, matching** (`matching/normalise.py`, `matching/fuzzy.py`):
  - Normalises names: case, accents, `&`, bracketed notes, legal suffixes (Ltd, Limited, plc, LLP, UK and others).
  - Splits register names of the form "X t/a Y" into both names.
  - Blocks on the first token.
  - Scores with rapidfuzz, using `min(token_sort_ratio, ratio+15)` to avoid subset false positives.
  - Labels each match `exact`, `fuzzy` (score ≥ 92), `review` (80 to 92, for later adjudication) or `none`, and breaks ties between register entries using the town.
  - Thresholds are provisional and will be tuned on real ads.
- **Sanity run on the real register** (indexes 159,505 name variants in under 1 s):
  - "Deloitte" and "Accenture (UK) Ltd" match exactly.
  - "PwC", "Barclays" and "Lloyds Banking Group" find **no match**. The register lists legal entities, for example "Barclays Bank PLC" and "PricewaterhouseCoopers LLP".
  - **Known gap to fix in Phase 2:** brand names versus legal entities. Options are a brand-prefix rule and a small alias table. Precision and recall must then be measured on a silver sample.
- **Phase 3, taxonomy and regex extractor** (`skills/taxonomy.py`, `skills/regex_extractor.py`):
  - The taxonomy has 7 groups: languages, bi_tools, cloud_data, ml_ai, statistics, domain and soft_skills. It holds 55 skills.
  - Patterns guard against common false matches: R counts only in a language context, JavaScript does not count as Java, and SAS is matched case-sensitively.
- **LLM interface** (`src/sponsorscope/llm.py`):
  - Gemini review-band adjudication, Gemini extraction, generation and the judge all go through one client.
  - The provider is `gemini` when GEMINI_API_KEY is set and `none` otherwise. It can be forced with `LLM_PROVIDER=none`.
  - With `none`, a step raises `LLMUnavailable("... not run: no LLM key")`. It must be skipped and recorded here, never stubbed.
  - Calls are cached on disk, and token use is logged to `data/cache/llm/usage.jsonl`.
  - The default model is set by `GEMINI_MODEL` (`gemini-2.5-flash`). It must be confirmed as available once a key exists.

**LLM token use and cost so far:** 0 calls, £0.

## Next steps
1. Add `.env` with `REED_API_KEY` (and optionally `GEMINI_API_KEY`).
2. Run `make preflight`, `make collect`, `make warehouse`, `make quality` and `make check-phase1`. Record the real counts here.
3. Phase 2: close the brand vs legal-entity gap, tune the thresholds on real ads, build the silver sample and the gold sheet.

## 2026-12-02 18:42 UTC: Stopped before collection (Mac shutting down)

- `.env` exists. REED_API_KEY and GEMINI_API_KEY are both set (`make preflight`; values not printed).
- The Reed key works: an authenticated `/search` call returned HTTP 200.
- **The collection has not started.** `make collect` was never run, so `data/cache/reed/` is empty and nothing needs cleaning up.
- Before collecting, I checked Reed's result counts for each term (`resultsToTake=1`, 38 calls, not cached):
  - Several graduate, junior and entry-level terms return very few ads: "graduate data analyst" 41, "graduate machine learning engineer" 3, "graduate fintech analyst" 0, "entry level fintech analyst" 0.
  - The plain role terms return far more: "data analyst" 2,226, "business analyst" 2,873, "analyst" 3,844, "data scientist" 5,523, "technology analyst" 2,968.
  - Reed's `graduate=true` filter returns 253 for "data analyst" and 329 for "analyst".
  - **Decision pending:** keep the 27 level-prefixed terms, which reach the 3,000-ad target only through the junior and entry-level variants. The alternative is to add the plain role terms and derive seniority from the job title in cleaning. I recommend the alternative: it gives a larger sample and an explicit seniority control for Phase 5.
- **To resume:** `cd ~/Documents/sponsorscope && make collect && make warehouse quality check-phase1`. The collector is resumable, so an interrupted run continues from the cache.

## 2026-12-02 20:50 to 21:34 UTC: First collection run (partial)

- `make collect` with 36 terms (D1), capped at 1,000 results per term:
  - 15,981 search hits and **4,927 unique job IDs**.
  - Reed's agency filter tagged 3,927 IDs as posted by recruitment agencies.
- Details fetched: **1,696**. The other **3,231 failed with HTTP 403**: "You have exceeded your per-hour request limit". The limit was reached after roughly 2,000 calls in the hour (search plus details).
- **Fix:** the collector now recognises this 403, sleeps 10 minutes and retries the same ad, so nothing else fails in the meantime. It also fetches direct-employer ads before agency ads, because direct ads form the main analysis. A unit test covers this. The run resumes from the cache.

## 2026-12-03: Phase 1 complete (status: PASS)

- **Collection.** Three resumable runs between 2026-12-02 20:50 and 2026-12-03 02:22 UTC, slowed by Reed's hourly request limit:
  - 36 terms × 3 passes (all, agency-only, direct-only), capped at 1,000 per pass.
  - 17,275 search hits and **5,894 unique job IDs**. Every ad's details were fetched, with 0 failures in the final run.
- **Warehouse** (`make warehouse`):
  - One empty record was dropped (the ad was withdrawn before its details were fetched).
  - 573 content duplicates were removed, leaving **5,320 clean ads**.
  - pandera validation caught empty titles (fixed by dropping empty records) and NaN fields (cleaning is now NaN-safe).
- **Quality** (`docs/data_quality.md`):
  - Salary disclosure 63.5%. Disclosed midpoint: P10 £30,000, median £36,500, P90 £77,500.
  - Who posted the ad: agency 3,747 (2,850 from Reed's filter, 897 from the name pattern), direct 1,540, unknown 33.
  - One agency, ITOL Recruit, accounts for 855 ads.
- `make check-phase1`: **PASS** (5,320 rows, above the 3,000 target).

## 2026-12-03: Phase 2, entity resolution (status: PASS, silver)

- `python -m sponsorscope.matching.pipeline` matched **2,003** distinct employer-location pairs:
  - 281 exact, 3 fuzzy, 107 in the review band, 1,612 with no match.
  - Gemini (`gemini-3.5-flash-lite`) adjudicated the review band: 40 accepted, 67 rejected.
- **Ads flagged as licensed sponsors:**
  - 1,219 of 5,320 overall (22.9%).
  - 1,008 of 1,540 direct-employer ads (65.5%).
- **Accuracy** on a stratified silver sample of 101 pairs, weighted back to all pairs (silver-label estimates):
  - Precision 84.8% (95% CI 70.3% to 95.5%).
  - Recall 66.0% (95% CI 50.0% to 88.8%).
  - The llm_accept stratum agrees with silver only 55% of the time. Examples: Randstad Technologies matched to Randstad UK Holding, and Isio to Isio Group.
  - Known false positive: franchise "t/a" names (Costa Coffee matched to a franchisee).
- **Outputs:** gold sheet `docs/human_validation/employer_match_gold.csv` (employer names only, no ad text); `make revalidate` reads it.
- `make check-phase2`: **PASS**.
- **LLM use so far:** 13 calls, 28,053 input tokens, 5,377 output tokens (all on Gemini flash-lite). No billed cost has been confirmed.

## 2026-12-03: Sample-size problem found (decision needed)

- **Data and analytics roles:**
  - Direct-employer ads: 694. Non-senior: 433. Entry-level by title: **14**. Entry-level counting description signals as well: about 38.
  - Direct ads that disclose a salary: **65**.
- **Concentration:** eFinancialCareers (227 ads, a job board that reposts other employers' ads) and Capgemini (221) together make up 65% of direct data/analytics ads.
- **Agency ads** in data/analytics roles: 2,346, of which 1,903 disclose a salary. They cannot carry a sponsor flag, because they name the agency rather than the hiring client.
- **Consequence:** the planned main population (entry-level direct ads) is too small for the skills comparison, and direct ads alone are too small for the pay analysis.
