# Phase 5: Pay, sponsor status and skills

Skill tags: `llm` extractor (see `docs/skills_evaluation.md`, decision D9).

Generated 2026-12-08 01:04 UTC by `make pay`.

## Sample

- Data and analytics ads: 3,367. Ads with a usable annual GBP salary: **2,038** (60.5%), of which 106 are from direct employers.
- Disclosure rate by poster: agency 70.4%, direct 17.0%, unknown 100.0%
- Disclosure rate among direct-employer ads by sponsor_flag: non-sponsor 35.7%, sponsor 7.7%
- Disclosure rate by seniority: entry 97.7%, mid 46.7%, senior 42.6%
- **Bias:** employers that disclose pay may differ from those that do not, for example in sector, pay level or use of 'competitive salary'. Results describe disclosed-salary ads only.
- Skills included as features: 37 (those in at least 30 disclosed ads).

## Sponsor status and pay

Sponsor status can only be identified for direct employers, so this comparison uses direct-employer ads with a disclosed salary only.

- n = 106 ads (32 from sponsors) from 69 employers.
- Raw medians: sponsors £54,366, non-sponsors £50,000.
- With controls for role family, seniority, region, contract type and full-time: sponsor ads advertise +6.1% (95% CI -10.8% to +26.2%, p = 0.502) compared with similar non-sponsor ads.
- In the full skill model, which also includes agency ads, the sponsor coefficient is +9.0% (95% CI -6.6% to +27.3%).

## Model comparison (5-fold GroupKFold by employer)

| model | R² (log salary) | MAE (£) |
|---|---:|---:|
| ols | -0.887 ± 2.636 | £10,815 ± 3,956 |
| lgbm | 0.151 ± 0.685 | £9,705 ± 4,609 |

## Skill-pay associations

OLS: percentage difference in advertised salary when the skill is mentioned, holding the other features fixed (employer-clustered 95% CI). SHAP: LightGBM's average contribution with the skill minus without it, as a percentage.

| skill | OLS % (95% CI) | p | SHAP % |
|---|---|---:|---:|
| Tableau | +13.8% (+6.1% to +22.0%) | 0.000 | +4.0% |
| C++/C# | +13.5% (+6.1% to +21.4%) | 0.000 | +8.0% |
| Leadership | +10.4% (+1.8% to +19.6%) | 0.016 | +9.4% |
| ETL/data pipelines | +10.0% (+2.7% to +17.9%) | 0.007 | +5.7% |
| Statistics | +9.3% (+0.4% to +19.1%) | 0.041 | +1.6% |
| Consulting | +8.9% (+1.2% to +17.2%) | 0.022 | +5.5% |
| LLMs/GenAI | +8.4% (+0.6% to +16.7%) | 0.034 | +2.6% |
| GCP | +8.1% (-3.9% to +21.7%) | 0.196 | +5.2% |
| Risk/compliance | +7.5% (-0.7% to +16.3%) | 0.073 | +6.3% |
| Forecasting | +6.4% (+0.6% to +12.7%) | 0.031 | +3.9% |
| Machine learning | +4.8% (-0.8% to +10.7%) | 0.091 | +5.6% |
| Stakeholder management | +4.2% (+1.0% to +7.6%) | 0.009 | +4.6% |
| PyTorch/TensorFlow | +4.1% (-8.6% to +18.6%) | 0.543 | +6.4% |
| Python | +3.3% (-1.0% to +7.8%) | 0.134 | +4.2% |
| Docker/Kubernetes | +3.2% (-6.0% to +13.4%) | 0.506 | -1.6% |
| Snowflake | +2.7% (-5.7% to +11.8%) | 0.539 | +5.0% |
| Data visualisation | +2.2% (-3.0% to +7.6%) | 0.411 | +0.6% |
| Finance | +1.5% (-2.8% to +5.9%) | 0.508 | +1.9% |
| Requirements/process | +1.4% (-2.9% to +5.8%) | 0.530 | +1.5% |
| Data modelling | +0.7% (-3.5% to +5.0%) | 0.754 | +1.3% |
| SQL | -0.6% (-4.6% to +3.7%) | 0.788 | -1.7% |
| Azure | -1.3% (-7.0% to +4.6%) | 0.656 | +0.9% |
| Agile | -1.4% (-5.9% to +3.3%) | 0.560 | -1.9% |
| AWS | -1.6% (-9.4% to +6.8%) | 0.694 | -0.4% |
| JavaScript | -1.8% (-9.3% to +6.3%) | 0.654 | -5.0% |
| Excel | -3.0% (-7.5% to +1.7%) | 0.204 | -2.3% |
| Problem solving | -3.7% (-7.7% to +0.4%) | 0.074 | -3.8% |
| Power BI | -3.8% (-8.1% to +0.6%) | 0.093 | -0.6% |
| Deep learning | -4.0% (-15.7% to +9.3%) | 0.534 | +1.0% |
| Git | -4.4% (-10.9% to +2.5%) | 0.203 | -0.2% |
| Attention to detail | -5.2% (-9.2% to -0.9%) | 0.018 | -3.3% |
| Communication | -5.2% (-9.2% to -1.0%) | 0.016 | -2.9% |
| Teamwork | -5.7% (-10.5% to -0.7%) | 0.027 | -3.0% |
| R | -8.5% (-14.9% to -1.5%) | 0.018 | -2.3% |
| NLP | -10.1% (-21.8% to +3.4%) | 0.136 | -6.3% |
| Presentation | -10.1% (-15.8% to -4.0%) | 0.001 | -1.8% |
| scikit-learn | -13.2% (-21.1% to -4.5%) | 0.004 | +0.1% |

![premia](figures/pay_skill_premia.png)

Skills significant at p < 0.05 (OLS, not corrected for multiple testing): Tableau, C++/C#, Leadership, ETL/data pipelines, Statistics, Consulting, LLMs/GenAI, Forecasting, Stakeholder management, Attention to detail, Communication, Teamwork, R, Presentation, scikit-learn.

## Confounding and limitations

- These are associations. Skills cluster with employer type, sector and role content, so a skill 'premium' may reflect the kind of job that asks for it.
- Seniority and role family come from title rules, and region is coarse (London, remote, the most common towns, other UK), so residual confounding is likely.
- Salary is the midpoint of the advertised range, not actual pay.
- One job board and one snapshot. See docs/data_quality.md for collection details.
