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

## D3 (2026-12-02): LightGBM on macOS without Homebrew libomp

The LightGBM 4.7.0 macOS wheel loads `@rpath/libomp.dylib`, and Homebrew's libomp is not installed. Installing it would change the system outside this project, so I didn't. `make pay` instead sets `DYLD_LIBRARY_PATH` to the libomp copy that scikit-learn bundles inside `.venv`, and LightGBM loaded and trained correctly that way. This applies only to the pay target, so that two OpenMP runtimes (torch and scikit-learn) are never loaded into the same process.

## D4 (2026-12-02): Analysis scope is data and analytics role families

Reed's keyword search matches the whole ad text, so terms like "junior analyst" also return out-of-scope jobs. A sample of ads with role_family "other" included trainee network engineers, sales executives and field service engineers. The analyses (Phases 4 to 7) and the retrieval index therefore keep only ads whose title falls in a data or analytics role family: data_scientist, ml_ai_engineer, business_analyst, data_analyst, consulting, finance_fintech, technology_analyst and other_analyst.

Ingestion, cleaning and matching still run on all ads, and data_quality.md reports every ad collected. Job titles and employer names are HTML-unescaped during cleaning (for example `&amp;` becomes `&`).

## D5 (2026-12-03): Reframe the main analysis around direct employers (option A)

**Context.** After Phase 2, only 694 direct-employer ads were in data or analytics roles. Only 14 of them were entry level by title, and only 65 disclosed a salary. Two names accounted for 65% of them: eFinancialCareers, which is a job board, and Capgemini.

**Decision (option A).** Chosen because it is reversible: options B and C remain open if needed.
1. **More direct-employer ads.** I run 24 extra searches restricted to direct employers (`DIRECT_TERMS` in the collector): data, analytics, BI, insight, reporting, MI, product, marketing, commercial, pricing, risk, research, operations and financial analyst, plus SQL, Power BI, Python, graduate scheme and graduate programme. Each is capped at 1,000 results.
2. **Job boards are agencies.** eFinancialCareers reposts other firms' ads under its own name, so its ads are classed as agency (`JOB_BOARDS` in cleaning).
3. **Main population.** Non-senior ads (entry or mid) from direct employers in data and analytics roles, with seniority as a control. Ads that are entry level by title are reported as a subgroup with their real n. Senior ads are a comparison group.
4. **Skill-pay question.** "Which skills are associated with higher pay" uses every data or analytics ad that discloses a salary, agency ads included, controlling for poster type. This does not need the sponsor flag.
5. **Sponsor pay comparison.** Uses direct-employer ads only, with honest, wide intervals.

## D6. Silver skill labels use gemini-3.5-flash-lite (2026-12-03)

The preferred silver annotator (`gemini-3.5-flash`, served as gemini-3.6-flash) reached its free-tier
cap of 20 requests per day. `gemini-3.1-flash-lite`, `gemini-3.7-flash` and `gemini-3.8-flash` all
returned 503 (overloaded) on three probes 20 s apart. So the silver set is annotated by
`gemini-3.5-flash-lite`, the same model as the LLM extractor, using a different prompt that requires
a verbatim quote for every skill. Mitigations:

- The LLM extractor must beat regex by 0.05 F1 to be chosen.
- The report states the bias.
- The human gold sheet (`make revalidate`) is the final check.

Set `SILVER_MODELS` to rerun with another model when quota allows. Every Gemini call now also has a
180-second request timeout (`LLM_TIMEOUT_S`), after one run hung on a dropped connection.

## D7. Employer-concentration check in Phase 4 (2026-12-03)

Capgemini posted 61% of the sponsor ads in the main population. Phase 4 now reruns the main
comparison without the employer that has the most sponsor ads and reports which differences
survive. With regex skills, none survive. The findings therefore state that the apparent
sponsor differences mostly describe one employer.

## D8. Fast path with regex skills while quota is exhausted (2026-12-03)

To get results sooner, Phases 3 to 10 were first run with
`SKILLS_METHOD=regex`. The Phase 3 comparison still selects the LLM extractor. All outputs built
on regex tags carry a "Preliminary" banner, generated from
`data/processed/phase3_summary.json`. The 08:30 UTC job reruns everything with the chosen
method.

## D9. LLM skill tags are final (2026-12-08)

On 2026-12-08 the Mac was on power and Gemini answered again (about 4 s per call). The
remaining 88 batches were tagged, so the Phase 3 choice (LLM extractor, silver micro-F1 0.804
against 0.741 for regex) now stands with no override. The preliminary regex results from
2026-12-03 (D8) are superseded.

The caveat from D6 still applies: the silver labels come from the same model, so the LLM's
lead is inflated. Human gold labels (`make revalidate`) should confirm the choice. To compare,
rerun with `SKILLS_METHOD=regex SKILLS_FINAL=1 make skills compare pay`.
