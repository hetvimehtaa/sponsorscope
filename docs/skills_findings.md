# Phase 4: Do sponsors ask for different skills?

Skill tags: `llm` extractor (see `docs/skills_evaluation.md`, decision D9).

Generated 2026-12-08 01:04 UTC by `python -m sponsorscope.analysis.skills_compare`. Tables are in data/processed/phase4_*.csv (local), and figures in docs/figures/.

## Populations

All populations are restricted to data and analytics role families (decision D4).
- Main: non-senior (entry or mid) ads from direct employers, n = 354. Of these, 201 are from licensed sponsors (56.8%, 95% CI 51.6% to 61.8%).
- Subgroup: entry level by job title, n = 11 (too small for most tests).
- Comparison: all direct-employer ads (any seniority), n = 622.
- Recruitment-agency ads, reported separately, n = 2,745. The agency name is matched, not the hiring client's, so this comparison is weak.
- Skills tested: those appearing in at least 20 ads of the population.

## Plain-language summary

- In the main population, 10 of 27 tested skills differ between sponsor and non-sponsor ads after Benjamini-Hochberg correction (q < 0.05, employer-clustered tests).
- The largest significant differences: AWS +23.9 pp (27.9% vs 3.9%); Consulting +22.9 pp (22.9% vs 0.0%); Stakeholder management +19.4 pp (42.3% vs 22.9%); Agile +16.2 pp (25.4% vs 9.2%); Machine learning +15.5 pp (19.4% vs 3.9%).
- These are associations in one job board at one point in time. A licensed sponsor is not necessarily sponsoring the advertised role.

## Top skills (main population)

| skill | share of ads |
|---|---:|
| Communication | 66.7% |
| Problem solving | 39.3% |
| Stakeholder management | 33.9% |
| Attention to detail | 30.5% |
| Azure | 24.6% |
| Excel | 19.2% |
| Agile | 18.4% |
| Teamwork | 17.8% |
| Python | 17.5% |
| AWS | 17.5% |
| SQL | 15.8% |
| Consulting | 13.0% |
| Machine learning | 12.7% |
| Power BI | 12.4% |
| Git | 11.6% |

![prevalence](figures/skills_prevalence_main.png)

## Sponsor vs non-sponsor: non-senior direct-employer ads (main)

| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |
|---|---:|---:|---|---:|---:|
| AWS | 27.9% | 3.9% | +23.9 pp (+16.7 to +30.8) | +0.71 | 0.012 |
| Consulting | 22.9% | 0.0% | +22.9 pp (+17.1 to +29.2) | +1.00 | 0.000 |
| Stakeholder management | 42.3% | 22.9% | +19.4 pp (+9.6 to +28.5) | +0.42 | 0.041 |
| Agile | 25.4% | 9.2% | +16.2 pp (+8.3 to +23.6) | +0.44 | 0.046 |
| Excel | 12.4% | 28.1% | -15.7 pp (-24.2 to -7.3) | -0.40 | 0.167 |
| Machine learning | 19.4% | 3.9% | +15.5 pp (+8.9 to +21.9) | +0.51 | 0.013 |
| Python | 23.9% | 9.2% | +14.7 pp (+7.0 to +22.0) | +0.41 | 0.022 |
| Attention to detail | 24.4% | 38.6% | -14.2 pp (-23.8 to -4.5) | -0.31 | 0.219 |
| GCP | 12.4% | 0.7% | +11.8 pp (+6.9 to +17.1) | +0.56 | 0.022 |
| Docker/Kubernetes | 12.4% | 1.3% | +11.1 pp (+6.0 to +16.5) | +0.49 | 0.021 |
| Problem solving | 43.8% | 33.3% | +10.4 pp (+0.2 to +20.3) | +0.22 | 0.219 |
| Git | 15.9% | 5.9% | +10.0 pp (+3.4 to +16.4) | +0.33 | 0.065 |
| Presentation | 13.9% | 4.6% | +9.4 pp (+3.2 to +15.3) | +0.33 | 0.041 |
| Azure | 28.4% | 19.6% | +8.8 pp (-0.3 to +17.3) | +0.21 | 0.541 |
| ETL/data pipelines | 10.4% | 2.6% | +7.8 pp (+2.6 to +13.1) | +0.33 | 0.041 |

![diff](figures/skills_sponsor_diff_main.png)

## Subgroup: entry level by title (n = 11)

(no skills met the minimum count)

## Comparison: all direct-employer ads

| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |
|---|---:|---:|---|---:|---:|
| AWS | 34.0% | 3.9% | +30.1 pp (+24.4 to +35.2) | +0.85 | 0.000 |
| Consulting | 29.4% | 2.9% | +26.5 pp (+21.2 to +31.3) | +0.80 | 0.000 |
| Machine learning | 24.8% | 4.8% | +20.0 pp (+14.5 to +24.9) | +0.60 | 0.000 |
| Stakeholder management | 50.8% | 30.9% | +19.9 pp (+11.8 to +27.5) | +0.41 | 0.030 |
| Attention to detail | 16.1% | 35.3% | -19.1 pp (-26.6 to -11.8) | -0.44 | 0.032 |
| Agile | 28.0% | 9.7% | +18.3 pp (+12.0 to +23.9) | +0.48 | 0.017 |
| GCP | 18.8% | 1.4% | +17.3 pp (+12.9 to +21.5) | +0.66 | 0.000 |
| Excel | 8.7% | 25.6% | -16.9 pp (-23.7 to -10.6) | -0.46 | 0.064 |
| Azure | 33.5% | 17.4% | +16.1 pp (+8.9 to +22.6) | +0.37 | 0.233 |
| Python | 23.9% | 9.7% | +14.2 pp (+8.0 to +19.6) | +0.39 | 0.003 |
| LLMs/GenAI | 18.1% | 5.3% | +12.8 pp (+7.5 to +17.4) | +0.41 | 0.174 |
| Docker/Kubernetes | 12.0% | 1.0% | +11.1 pp (+7.3 to +14.6) | +0.51 | 0.004 |
| Git | 15.9% | 6.3% | +9.6 pp (+4.4 to +14.2) | +0.31 | 0.030 |
| Requirements/process | 14.7% | 7.2% | +7.5 pp (+2.1 to +12.1) | +0.24 | 0.054 |
| ETL/data pipelines | 10.1% | 2.9% | +7.2 pp (+3.1 to +10.9) | +0.31 | 0.016 |

## Recruitment-agency ads (separate)

| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |
|---|---:|---:|---|---:|---:|
| Communication | 56.4% | 36.0% | +20.5 pp (+15.7 to +25.1) | +0.41 | 0.046 |
| Finance | 23.0% | 8.7% | +14.3 pp (+10.7 to +18.3) | +0.40 | 0.010 |
| Machine learning | 10.0% | 19.6% | -9.6 pp (-12.5 to -6.3) | -0.27 | 0.027 |
| Tableau | 1.9% | 11.1% | -9.2 pp (-10.8 to -7.2) | -0.40 | 0.050 |
| Azure | 8.6% | 17.7% | -9.1 pp (-11.8 to -6.0) | -0.27 | 0.063 |
| Risk/compliance | 10.6% | 1.5% | +9.0 pp (+6.6 to +12.0) | +0.41 | 0.000 |
| SQL | 20.9% | 29.9% | -8.9 pp (-12.7 to -4.8) | -0.21 | 0.216 |
| C++/C# | 11.3% | 2.5% | +8.8 pp (+6.3 to +11.9) | +0.37 | 0.005 |
| AWS | 6.9% | 14.3% | -7.4 pp (-9.8 to -4.5) | -0.24 | 0.027 |
| Attention to detail | 20.7% | 13.5% | +7.2 pp (+3.7 to +11.2) | +0.19 | 0.115 |

## Robustness to the match definition

Strict = exact or alias matches only. Lenient = also counts unadjudicated and LLM-rejected review-band pairs as sponsors.

| skill | default diff | strict diff (q) | lenient diff (q) |
|---|---:|---:|---:|
| AWS | +23.9 pp | +24.9 pp (0.005) | +20.7 pp (0.043) |
| Consulting | +22.9 pp | +24.3 pp (0.000) | +20.7 pp (0.000) |
| Stakeholder management | +19.4 pp | +18.1 pp (0.045) | +16.6 pp (0.108) |
| Agile | +16.2 pp | +17.4 pp (0.026) | +17.2 pp (0.043) |
| Machine learning | +15.5 pp | +15.9 pp (0.008) | +13.0 pp (0.043) |
| Python | +14.7 pp | +14.6 pp (0.015) | +14.6 pp (0.043) |
| GCP | +11.8 pp | +12.6 pp (0.015) | +10.5 pp (0.043) |
| Docker/Kubernetes | +11.1 pp | +12.0 pp (0.009) | +9.7 pp (0.043) |
| Presentation | +9.4 pp | +9.4 pp (0.029) | +8.5 pp (0.064) |
| ETL/data pipelines | +7.8 pp | +7.6 pp (0.044) | +7.6 pp (0.062) |

## Employer concentration

The largest sponsor employer in the main population (capgemini) posted 123 of the 201 sponsor ads (61%). The sponsor sample comes from 54 employers. Re-running the main comparison without that employer (n = 231, 78 sponsor ads):

| skill | default diff (q) | without top employer: diff (q) |
|---|---:|---:|
| AWS | +23.9 pp (0.012) | below minimum count |
| Consulting | +22.9 pp (0.000) | below minimum count |
| Stakeholder management | +19.4 pp (0.041) | +7.9 pp (0.882) |
| Agile | +16.2 pp (0.046) | +1.1 pp (0.882) |
| Machine learning | +15.5 pp (0.013) | below minimum count |
| Python | +14.7 pp (0.022) | +6.2 pp (0.882) |
| GCP | +11.8 pp (0.022) | below minimum count |
| Docker/Kubernetes | +11.1 pp (0.021) | below minimum count |
| Presentation | +9.4 pp (0.041) | below minimum count |
| ETL/data pipelines | +7.8 pp (0.041) | below minimum count |

Without it, 0 of 14 tested skills differ at q < 0.05. Differences that vanish here mostly describe one employer, not sponsors in general.

## Limitations

- Skills come from the Phase 3 extractor and contain errors; see docs/skills_evaluation.md.
- The sponsor flag comes from name matching (see docs/match_report.md) and means the employer is licensed, not that the role is sponsored.
- Ads are clustered within employers. The p-values account for this, but the Newcombe intervals shown do not, so they are somewhat too narrow.
- Differences may reflect employer size or sector rather than sponsor status.
