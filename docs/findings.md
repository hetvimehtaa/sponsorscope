# SponsorScope findings (draft, preliminary)

> **Preliminary.** Skill tags come from the regex extractor. The LLM extractor scored higher on
> the silver set but had not finished tagging every ad when the Gemini free-tier quota ran out.
> The analyses rerun automatically once it does, and this page will be updated. Every number
> below comes from `make compare`, `make pay` and `make evaluate` on 2026-12-03.

**Question.** For UK graduate-level data and analytics roles, do employers on the Home Office
Register of Licensed Sponsors ask for different skills, or advertise different pay, than other
employers? And which skills go with higher advertised pay?

**Data.** Job ads come from the Reed.co.uk Jobseeker API, collected 2-3 December 2026. Sponsor
status comes from the Home Office Register of Licensed Sponsors (workers), dated 2026-12-02.
There were 6,794 clean ads, of which 3,367 are in data and analytics role families. 622 of
those were posted by direct employers, and 354 of the direct ads are non-senior (entry or mid
level); these 354 are the main population. Employer names were matched to the register: silver
precision is 84% (95% CI 70.5% to 93.8%), estimated against LLM labels, not people.

## 1. Skills: no robust sponsor difference once one employer is set aside

- At first glance, sponsor ads in the main population look different. After Benjamini-Hochberg
  correction with employer-clustered tests, 12 of 33 tested skills differ (q < 0.05). The
  largest gaps are AWS (44.8% of sponsor ads vs 3.3% of non-sponsor ads), stakeholder
  management (63.2% vs 37.3%), consulting (31.3% vs 9.2%) and machine learning (18.9% vs 2.0%).
- **But one employer drives this.** Capgemini posted 123 of the 201 sponsor ads (61%). Without
  it, 0 of 20 tested skills differ at q < 0.05. Most of the gaps either shrink (stakeholder
  management +16.6 pp, q = 0.77) or the skill becomes too rare to test (AWS, machine learning).
- The pattern is the same under strict and lenient match definitions (`docs/skills_findings.md`).
  The concentration check is what changes the conclusion.
- **Answer:** in this snapshot, sponsor and non-sponsor ads for non-senior data roles look
  different mainly because one large consultancy dominates the sponsor ads. There is no evidence
  that sponsors in general ask for different skills.

## 2. Pay: no detectable sponsor premium, but small samples

- Only 17.0% of direct-employer ads disclose a usable salary, against 70.4% of agency ads.
  Disclosure is lower among sponsor ads (7.7%) than among non-sponsor ads (35.7%). The pay
  comparison is therefore thin: 106 direct ads, 32 of them from sponsors, from 69 employers.
- With controls for role family, seniority, region, contract type and full-time status, sponsor
  ads advertise +6.1% more than similar non-sponsor ads, but the interval is wide (95% CI
  -10.8% to +26.2%, p = 0.50). **We cannot tell whether a sponsor pay gap exists.**

## 3. Skills associated with higher advertised pay

These figures use all 2,038 in-scope ads with a disclosed salary, including agency ads, with an
agency control. They come from log-salary OLS with employer-clustered intervals; LightGBM SHAP
estimates are given alongside as a cross-check.

| skill | OLS % (95% CI) | SHAP % |
|---|---|---:|
| LLMs/GenAI | +14.2% (+6.4% to +22.6%) | +7.5% |
| C++/C# | +13.9% (+4.7% to +24.1%) | +8.9% |
| MLOps | +13.1% (+5.4% to +21.4%) | +7.0% |
| Leadership | +12.1% (+7.5% to +16.8%) | +11.0% |
| Tableau | +10.0% (+3.3% to +17.1%) | +3.5% |
| Spark | +8.7% (+1.9% to +16.1%) | +5.1% |
| Attention to detail | -8.1% (-11.8% to -4.1%) | -4.6% |
| Communication | -3.9% (-6.9% to -0.8%) | -2.6% |

Mentions of SQL, Python, Excel and Power BI show no clear pay association once role and
seniority are controlled. These p-values are not corrected for multiple testing (43 skills).

Model fit is weak. Under 5-fold cross-validation grouped by employer, LightGBM gets R² 0.22
(± 0.65) on log salary with MAE £9,395, and OLS gets R² -0.92 (± 2.79) with MAE £10,691: OLS
breaks down on some held-out employers. Read the skill estimates as descriptive associations,
not predictions.

## 4. The evidence assistant

A hybrid search (BGE embeddings plus BM25, with cross-encoder reranking) covers 11,624 chunks
from 3,367 ads. On a 40-question silver test set it answers 88% correctly. It refuses 60% of the
unanswerable questions, and every refusal it made was correct. The LLM judge for faithfulness
and citation accuracy has **not been run yet (daily quota exhausted)**. Until the quota resets,
answers list the best-matching ads rather than an LLM summary.

## Limitations

- **One job board, one snapshot (2-3 December 2026).** Reed caps each search, so coverage of
  small employers is partial.
- **A licensed sponsor is not necessarily sponsoring the advertised role.** The sponsor flag
  comes from name matching, which has errors. Agency ads name the agency, not the client, so
  sponsor status is only measured for direct employers.
- **Very few entry-level ads.** Only 11 direct ads are entry level by title, too few for
  separate tests.
- **Silver metrics.** Skill tags, match quality and assistant accuracy are measured against
  LLM-made labels. Fill the sheets in `docs/human_validation/` and run `make revalidate` to
  get gold (human-labelled) numbers.
- **Associations, not causes.** Nothing here is careers or immigration advice.

Sources: Reed.co.uk Jobseeker API; Home Office Register of Licensed Sponsors (Open Government
Licence).
