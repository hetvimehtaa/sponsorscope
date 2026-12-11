# SponsorScope

**Question.** For UK graduate-level data and analytics roles, do employers on the Home Office
Register of Licensed Sponsors ask for different skills, or advertise different pay, than other
employers? And which skills go with higher advertised pay?

**Short answer:** not in any robust way. Sponsor ads seem to ask for different skills only
because one employer posted 61% of them, and there is no detectable sponsor pay gap.

![Sponsor vs non-sponsor skill gaps, with and without the top sponsor employer](docs/figures/readme_headline.png)

*Non-senior direct-employer data ads, Reed.co.uk, 2 to 3 December 2026. The 14 skills shown
are those still testable without Capgemini; the other differing skills (AWS, consulting,
machine learning and more) become too rare to test once it is removed. Made by
`scripts/make_readme_figure.py`.*

**Answer in detail (one Reed.co.uk snapshot, December 2026).**

- **Skills:** sponsor ads look different at first. 10 of 27 skills differ after correction, for
  example AWS appears in 27.9% of sponsor ads against 3.9% of others. But one employer,
  Capgemini, posted 61% of the sponsor ads. Without it, **none** of the 14 skills that can still
  be tested differ.
- **Pay:** there is no detectable sponsor pay gap. The adjusted difference is +6.1%, but the 95%
  CI runs from -10.8% to +26.2%, on only 106 direct-employer ads that disclose a salary.
- **Skills with higher advertised pay:** Tableau (+13.8%), C++/C# (+13.5%), leadership
  (+10.4%), ETL/data pipelines (+10.0%) and LLMs/GenAI (+8.4%). SQL, Python, Excel and Power BI
  show no clear premium once role and seniority are controlled.

These are associations only, not careers or immigration advice. The full write-up is in
[docs/findings.md](docs/findings.md).

## Architecture

```mermaid
flowchart LR
  R[Reed Jobseeker API] -->|throttled, cached| C[Collector]
  H[Home Office sponsor register CSV] --> W
  C --> W[(DuckDB warehouse<br/>pandera checks, PII redaction)]
  W --> M[Employer matching<br/>exact, alias, fuzzy, LLM review]
  W --> S[Skill extraction<br/>regex / embedding / LLM, compared on silver set]
  M --> A[Analysis<br/>skills: clustered logit + BH<br/>pay: OLS + LightGBM/SHAP, MLflow]
  S --> A
  W --> I[Hybrid index<br/>BGE + FAISS, BM25, cross-encoder]
  A --> Q[Assistant<br/>routing, refusal, citations, guardrails]
  I --> Q
  Q --> API[FastAPI]
  Q --> UI[Streamlit app]
  A --> UI
```

## Results (every number comes from a script output)

| stage | metric | value | label |
|---|---|---|---|
| Collection | clean ads (data and analytics scope) | 6,794 (3,367) | - |
| Collection | main population: non-senior direct-employer ads | 354 | - |
| Employer matching | precision (95% CI) | 84.0% (70.5% to 93.8%) | silver |
| Employer matching | recall, conservative lower bound | about 78% | silver |
| Skill extraction | micro-F1: LLM (chosen) / regex / embedding | 0.804 / 0.741 / 0.398 | silver |
| Skills | skills differing, sponsor vs not (BH q < 0.05) | 10 of 27 | - |
| Skills | same, without the top sponsor employer | 0 of 14 | - |
| Pay | adjusted sponsor difference (95% CI) | +6.1% (-10.8% to +26.2%) | - |
| Pay | 5-fold GroupKFold by employer: LightGBM R², MAE | 0.15 ± 0.69, £9,705 | - |
| Retrieval | hybrid + rerank: Recall@5, MRR (30 queries) | 0.97, 0.92 | silver |
| Assistant | correct answers (40 questions) | 90% | silver |
| Assistant | refusals: precision, recall | 82%, 90% | silver |
| Assistant | LLM judge: faithful, citations correct (8 answers) | 88%, 88% | silver |
| Tests | pytest coverage | 71.6% (100 tests) | - |

"Silver" means the metric is measured against LLM-made labels, not people. The sheets in
`docs/human_validation/` turn these into gold metrics: fill them in, then run `make revalidate`.

Detailed reports:

- [skills_evaluation.md](docs/skills_evaluation.md)
- [skills_findings.md](docs/skills_findings.md)
- [pay_findings.md](docs/pay_findings.md)
- [match_report.md](docs/match_report.md)
- [evaluation.md](docs/evaluation.md)
- [data_quality.md](docs/data_quality.md)

Design choices are recorded in [decisions.md](docs/decisions.md) and the method in
[methodology.md](docs/methodology.md).

## How to run

```bash
make setup
```

Create a `.env` file from `.env.example` with `REED_API_KEY` and, optionally, `GEMINI_API_KEY`.
Without a Gemini key, the LLM steps are recorded as "not run: no LLM key".

```bash
make preflight
```

```bash
make register collect warehouse quality
```

```bash
make match skills compare pay index evaluate
```

```bash
make app
```

```bash
make api
```

`make check-phase0` to `make check-phase9` verify each phase. `make test` runs the unit tests
on synthetic data. Raw ads stay in `data/`, which is git-ignored.

## Limitations

- **One job board, one snapshot** (2 to 3 December 2026), and searches are capped, so coverage is
  partial.
- **Sponsor status is approximate.** "Licensed sponsor" comes from matching employer names, and
  it does not mean the advertised role is sponsored. Agency ads cannot be matched to the hiring
  client.
- **Small samples.** Only 11 direct ads are entry level by title. Few direct employers disclose
  pay.
- **Skill tags come from the LLM extractor (decision D9).** Its silver lead over regex is
  inflated because the same model made the labels, and the accuracy metrics stay silver until
  someone labels the gold sheets.
- **The Docker image is untested.**

## Next steps

1. Fill in the gold sheets and run `make revalidate`.
2. Validate the LLM judge against `judge_gold.csv`, and test the Docker image.
3. Repeat the collection monthly to get more than one snapshot.
4. Add a second job board to reduce dependence on one large employer.

Sources: Reed.co.uk Jobseeker API (job ads); Home Office Register of Licensed Sponsors: workers
(Open Government Licence).
