# Phase 5: Pay, sponsor status and skills

> **Preliminary: regex skills.** Skill tags come from the regex extractor because the Gemini free-tier quota ran out before the chosen LLM extractor tagged every ad. These numbers will be replaced.

Generated 2026-12-03 18:06 UTC by `make pay`.

## Sample

- Data and analytics ads: 3,367. Ads with a usable annual GBP salary: **2,038** (60.5%), of which 106 are from direct employers.
- Disclosure rate by poster: agency 70.4%, direct 17.0%, unknown 100.0%
- Disclosure rate among direct-employer ads by sponsor_flag: non-sponsor 35.7%, sponsor 7.7%
- Disclosure rate by seniority: entry 97.7%, mid 46.7%, senior 42.6%
- **Bias:** employers that disclose pay may differ from those that do not, for example in sector, pay level or use of 'competitive salary'. Results describe disclosed-salary ads only.
- Skills included as features: 43 (those in at least 30 disclosed ads).

## Sponsor status and pay

Sponsor status can only be identified for direct employers, so this comparison uses direct-employer ads with a disclosed salary only.

- n = 106 ads (32 from sponsors) from 69 employers.
- Raw medians: sponsors £54,366, non-sponsors £50,000.
- With controls for role family, seniority, region, contract type and full-time: sponsor ads advertise +6.1% (95% CI -10.8% to +26.2%, p = 0.502) compared with similar non-sponsor ads.
- In the full skill model, which also includes agency ads, the sponsor coefficient is +6.7% (95% CI -8.5% to +24.4%).

## Model comparison (5-fold GroupKFold by employer)

| model | R² (log salary) | MAE (£) |
|---|---:|---:|
| ols | -0.923 ± 2.785 | £10,691 ± 3,762 |
| lgbm | 0.219 ± 0.647 | £9,395 ± 4,615 |

## Skill-pay associations

OLS: percentage difference in advertised salary when the skill is mentioned, holding the other features fixed (employer-clustered 95% CI). SHAP: LightGBM's average contribution with the skill minus without it, as a percentage.

| skill | OLS % (95% CI) | p | SHAP % |
|---|---|---:|---:|
| LLMs/GenAI | +14.2% (+6.4% to +22.6%) | 0.000 | +7.5% |
| C++/C# | +13.9% (+4.7% to +24.1%) | 0.003 | +8.9% |
| MLOps | +13.1% (+5.4% to +21.4%) | 0.001 | +7.0% |
| Leadership | +12.1% (+7.5% to +16.8%) | 0.000 | +11.0% |
| Tableau | +10.0% (+3.3% to +17.1%) | 0.003 | +3.5% |
| A/B testing | +8.9% (+1.7% to +16.6%) | 0.015 | +5.0% |
| Spark | +8.7% (+1.9% to +16.1%) | 0.012 | +5.1% |
| Requirements/process | +7.1% (+3.1% to +11.3%) | 0.000 | +2.6% |
| Finance | +6.7% (+2.5% to +11.0%) | 0.001 | +5.4% |
| PyTorch/TensorFlow | +6.6% (-12.0% to +29.1%) | 0.516 | +1.4% |
| Forecasting | +5.7% (+0.4% to +11.3%) | 0.036 | +4.9% |
| ETL/data pipelines | +5.3% (-0.2% to +11.1%) | 0.061 | +1.0% |
| Docker/Kubernetes | +4.8% (-5.8% to +16.5%) | 0.391 | -1.1% |
| Snowflake | +4.3% (-2.6% to +11.7%) | 0.227 | +5.7% |
| Statistics | +4.2% (-2.8% to +11.7%) | 0.249 | -1.7% |
| Stakeholder management | +3.9% (-0.3% to +8.3%) | 0.070 | +5.6% |
| GCP | +3.9% (-8.1% to +17.5%) | 0.543 | +6.6% |
| Python | +3.8% (-0.3% to +8.0%) | 0.067 | +4.1% |
| Machine learning | +3.6% (-1.6% to +9.1%) | 0.177 | +5.9% |
| JavaScript | +3.2% (-3.6% to +10.5%) | 0.362 | -1.4% |
| Fintech/payments | +2.7% (-2.8% to +8.5%) | 0.345 | +2.5% |
| Risk/compliance | +1.7% (-1.7% to +5.3%) | 0.325 | +0.6% |
| Teamwork | +0.7% (-3.0% to +4.6%) | 0.707 | +0.5% |
| Marketing analytics | +0.3% (-5.6% to +6.5%) | 0.934 | +0.7% |
| AWS | -0.7% (-6.1% to +5.1%) | 0.818 | -1.2% |
| SQL | -1.3% (-5.8% to +3.5%) | 0.590 | -1.9% |
| Power BI | -1.3% (-6.1% to +3.8%) | 0.613 | -0.3% |
| Healthcare | -1.3% (-6.6% to +4.2%) | 0.630 | +0.3% |
| Problem solving | -2.2% (-5.8% to +1.6%) | 0.253 | -2.1% |
| Azure | -2.4% (-7.3% to +2.6%) | 0.342 | +1.0% |
| Consulting | -2.6% (-9.4% to +4.6%) | 0.467 | -1.9% |
| Data modelling | -2.7% (-7.4% to +2.3%) | 0.292 | -0.3% |
| Data visualisation | -3.2% (-6.9% to +0.7%) | 0.110 | +0.2% |
| R | -3.7% (-11.1% to +4.2%) | 0.349 | -1.1% |
| Presentation | -3.8% (-7.6% to +0.3%) | 0.067 | -0.8% |
| Communication | -3.9% (-6.9% to -0.8%) | 0.013 | -2.6% |
| Excel | -4.3% (-9.0% to +0.6%) | 0.083 | -3.6% |
| Git | -6.3% (-11.3% to -0.9%) | 0.023 | -0.6% |
| Agile | -6.3% (-11.8% to -0.5%) | 0.035 | -4.0% |
| Attention to detail | -8.1% (-11.8% to -4.1%) | 0.000 | -4.6% |
| Deep learning | -8.7% (-27.7% to +15.4%) | 0.447 | +0.3% |
| scikit-learn | -9.7% (-30.5% to +17.3%) | 0.444 | -0.4% |
| NLP | -13.7% (-27.0% to +2.0%) | 0.085 | -2.3% |

![premia](figures/pay_skill_premia.png)

Skills significant at p < 0.05 (OLS, not corrected for multiple testing): LLMs/GenAI, C++/C#, MLOps, Leadership, Tableau, A/B testing, Spark, Requirements/process, Finance, Forecasting, Communication, Git, Agile, Attention to detail.

## Confounding and limitations

- These are associations. Skills cluster with employer type, sector and role content, so a skill 'premium' may reflect the kind of job that asks for it.
- Seniority and role family come from title rules, and region is coarse (London, remote, the most common towns, other UK), so residual confounding is likely.
- Salary is the midpoint of the advertised range, not actual pay.
- One job board and one snapshot. See docs/data_quality.md for collection details.
