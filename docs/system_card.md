# System card: SponsorScope

## Intended use
SponsorScope is a research instrument. It describes how UK graduate-level data and analytics job ads on one job board differ between employers on the Home Office register of licensed sponsors and other employers. It covers the skills the ads ask for and the pay they advertise. The audience is recruiters and analysts who want evidence about the job market.

**Not intended for:** careers advice, immigration or visa advice, or judging whether an individual employer will sponsor a candidate. The assistant refuses questions of this kind.

## Data sources
- **Job ads:** the Reed.co.uk Jobseeker API, one snapshot. Collection dates and search terms are recorded in `data/manifest.md`. Raw ads are stored only locally and are never published or committed.
- **Sponsor register:** the Home Office "Register of licensed sponsors: workers" from GOV.UK, dated in `data/manifest.md`. It is published under the Open Government Licence v3.0.

## Components
- Ingestion and cleaning: salary cleaning, a recruitment-agency flag, deduplication and PII redaction.
- Employer-to-register matching: rapidfuzz, with LLM adjudication of uncertain cases (silver).
- Skill extraction: compares regex, LLM and embedding extractors.
- Statistical analysis: proportions with BH correction, and log-salary OLS with LightGBM and SHAP.
- Retrieval assistant: hybrid BM25 and dense search with RRF fusion and a cross-encoder reranker. A Gemini answer is generated when a key is configured; otherwise the answer is extractive.

## Known failure modes
- **Name matching:** brand names and legal entity names differ, so some sponsors are missed and some similar names are falsely matched. See `docs/match_report.md` for the silver-label precision and recall.
- **Licence vs sponsorship:** a licensed sponsor is not necessarily sponsoring the advertised role.
- **Agency ads:** these name the agency, not the hiring client.
- **Extraction errors:** skill extraction makes errors, which are largest for rare and ambiguous skills (for example R and SAS). See `docs/skills_evaluation.md`.
- **Pay coverage:** pay results cover only ads with a disclosed annual salary, which is a selected subset.
- **Retrieval:** the assistant may retrieve plausible but irrelevant ads. It refuses when the reranker score is low, but this threshold is heuristic. See `docs/evaluation.md`.
- **Aggregate questions:** these go to a computed-statistics route that recognises only the skills in the taxonomy plus salary.

## Safety and guardrails
- **Recruiter PII:** emails, phone numbers and named contacts are redacted (`guardrails/pii.py`) before storage in the clean table, indexing, display or any LLM call.
- **Prompt injection:** ad text is untrusted. Instruction-like phrases are neutralised, ads are wrapped in delimiters that cannot be closed from inside the ad, and the system prompt tells the model to treat them as data (`guardrails/injection.py`).
- **Input validation:** user questions are length-limited and screened for injection attempts. API requests are validated with Pydantic.
- **Output validation:** LLM outputs are parsed against Pydantic schemas. Citations are kept only if they point to retrieved ads, and an answer with no valid citation is turned into a refusal.
- **Secrets:** read from `.env` and never printed or logged. Client objects hide keys in their string form, and `.env` is git-ignored and blocked by a pre-commit hook.
- **Tests:** every guardrail has tests in `tests/test_guardrails.py`, `tests/test_pii.py` and `tests/test_assistant.py`.

## UK GDPR note
Job ads can contain personal data about recruiters. The project removes it before any processing beyond local storage and keeps raw ads on the local machine only. The lawful basis is legitimate interests for non-commercial research, with data minimisation: only aggregate results, code, a data dictionary and a manifest are published. The sponsor register contains organisation names only. Ads are not combined with any other source about individuals. To remove data, delete `data/` and rebuild.

## Labels and metrics
Every evaluation metric is labelled **silver** (created by code or an LLM) or **gold** (verified by hand). Gold sheets are in `docs/human_validation/`. Sheets that contain ad text are stored locally only. `make revalidate` recomputes the metrics from gold labels.

## Measured performance (2026-12-08, all silver)

| component | metric | value |
|---|---|---|
| Employer matching | precision (95% CI) | 84.0% (70.5% to 93.8%) |
| Skill extraction (LLM, `gemini-3.5-flash-lite`) | micro-F1 against silver set of 100 ads | 0.804 |
| Retrieval (hybrid + rerank) | Recall@5 / MRR on 30 lookups | 0.97 / 0.92 |
| Assistant | correct, 40 questions | 90% |
| Assistant | refusal precision / recall | 82% / 90% |
| Assistant | LLM-judged faithful / citations correct (8 answers) | 88% / 88% |
| Guardrails | intended refusals in `docs/assistant_samples.md` | 5 of 5 (plus 3 real questions refused) |

The silver labels and the judge come from the same model family as the system, so these
figures are likely optimistic. Gold validation is still pending.
