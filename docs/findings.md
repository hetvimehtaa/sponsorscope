# SponsorScope findings

Every number below comes from `make skills compare pay evaluate`, run on 2026-12-08. Skill tags
come from the LLM extractor (decision D9).

**Question.** For UK graduate-level data and analytics roles, do employers on the Home Office
Register of Licensed Sponsors ask for different skills, or advertise different pay, than other
employers? And which skills go with higher advertised pay?

**Data.**

- **Job ads:** Reed.co.uk Jobseeker API, collected 2 to 3 December 2026.
- **Sponsor status:** Home Office Register of Licensed Sponsors (workers), dated 2026-12-02.
- **Ad counts:**
  - 6,794 clean ads, of which 3,367 are in data and analytics role families.
  - 622 of those are from direct employers.
  - The main population is the 354 direct-employer ads that are non-senior (entry or mid
    level).
- **Employer matching:** names were matched to the register with a silver precision of 84%
  (95% CI 70.5% to 93.8%), measured against LLM labels, not people.

## 1. Skills: no robust sponsor difference once one employer is set aside

- **First look.** In the main population, 10 of 27 tested skills differ between sponsor and
  non-sponsor ads after Benjamini-Hochberg correction with employer-clustered tests (q < 0.05).

  | skill | sponsor ads | non-sponsor ads |
  |---|---:|---:|
  | AWS | 27.9% | 3.9% |
  | Consulting | 22.9% | 0.0% |
  | Stakeholder management | 42.3% | 22.9% |
  | Agile | 25.4% | 9.2% |
  | Machine learning | 19.4% | 3.9% |

- **One employer drives this.** Capgemini posted 123 of the 201 sponsor ads (61%). Without
  Capgemini, 0 of 14 tested skills differ at q < 0.05:
  - Stakeholder management falls to +7.9 pp (q = 0.88) and Agile to +1.1 pp.
  - AWS, consulting and machine learning become too rare to test.
- **The same pattern holds with the earlier regex tags** (2026-12-03 run: 12 of 33 skills
  differ, 0 of 20 without Capgemini). The conclusion does not depend on the extractor.
- **Answer:** in this snapshot, sponsor and non-sponsor ads for non-senior data roles look
  different because one large consultancy dominates the sponsor ads. There is no evidence that
  sponsors in general ask for different skills.

## 2. Pay: no detectable sponsor premium, but small samples

- **Disclosure is low and uneven.** 17.0% of direct-employer ads disclose a usable salary,
  against 70.4% of agency ads. Among direct ads, 7.7% of sponsor ads disclose a salary against
  35.7% of non-sponsor ads. So the sponsor comparison rests on 106 direct ads (32 from sponsors)
  from 69 employers.
- **Result.** With controls for role family, seniority, region, contract type and full-time
  status, sponsor ads advertise +6.1% more than similar non-sponsor ads. The 95% CI runs from
  -10.8% to +26.2% (p = 0.50). **We cannot tell whether a sponsor pay gap exists.**

## 3. Skills associated with higher advertised pay

**Sample and models.**

- All 2,038 in-scope ads with a disclosed salary, including agency ads, with an agency control.
- Log-salary OLS with employer-clustered intervals, plus LightGBM SHAP as a cross-check.
- The p-values are not corrected for 37 tests.

| skill | OLS % (95% CI) | SHAP % |
|---|---|---:|
| Tableau | +13.8% (+6.1% to +22.0%) | +4.0% |
| C++/C# | +13.5% (+6.1% to +21.4%) | +8.0% |
| Leadership | +10.4% (+1.8% to +19.6%) | +9.4% |
| ETL/data pipelines | +10.0% (+2.7% to +17.9%) | +5.7% |
| Consulting | +8.9% (+1.2% to +17.2%) | +5.5% |
| LLMs/GenAI | +8.4% (+0.6% to +16.7%) | +2.6% |
| Presentation | -10.1% (-15.8% to -4.0%) | -1.8% |
| Teamwork | -5.7% (-10.5% to -0.7%) | -3.0% |

- **Core tools carry no clear premium.** SQL (-0.6%), Python (+3.3%), Excel (-3.0%) and Power BI
  (-3.8%) all have 95% CIs that include zero once role and seniority are controlled.
- **Soft skills go with slightly lower advertised pay.** Ads that stress presentation, teamwork
  and communication advertise a little less.
- **Model fit is weak.** In 5-fold cross-validation grouped by employer:

  | model | R² (log salary) | MAE |
  |---|---|---:|
  | LightGBM | 0.15 ± 0.69 | £9,705 |
  | OLS | -0.89 ± 2.64 | £10,815 |

  Read the skill estimates as descriptive associations, not predictions.

## 4. The evidence assistant

**Search.** A hybrid search covers 11,624 chunks from 3,367 ads. It combines BGE embeddings
with BM25, then reranks with a cross-encoder. On 30 lookup queries, Recall@5 is 0.97.

**End to end.** On a 40-question silver test set:

- 90% of answers are correct.
- It refuses 90% of the unanswerable questions, and 82% of its refusals are correct.
- An LLM judge rated 88% of 8 judged answers faithful to their cited ads, and 88% as citing
  correctly. The judge is the same model family as the generator, so treat these as lenient.

## Limitations

- **One job board, one snapshot** (2 to 3 December 2026). Searches are capped, so coverage is
  partial.
- **Sponsor status is approximate.** A licensed sponsor is not necessarily sponsoring the
  advertised role. The sponsor flag comes from name matching, which makes errors. Agency ads
  name the agency, not the client, so sponsor status is measured for direct employers only.
- **Very few entry-level ads.** Only 11 direct ads are entry level by title.
- **Silver metrics.** Skill tags, match quality and assistant accuracy are measured against LLM
  labels. The LLM extractor's silver lead over regex (micro-F1 0.804 against 0.741) is inflated
  because the same model made the labels. Fill in `docs/human_validation/` and run
  `make revalidate` to get gold metrics.
- **Associations, not causes.** Nothing here is careers or immigration advice.

Sources: Reed.co.uk Jobseeker API; Home Office Register of Licensed Sponsors (Open Government
Licence).
