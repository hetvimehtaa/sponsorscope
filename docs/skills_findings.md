# Phase 4: Do sponsors ask for different skills?

> **Preliminary: regex skills.** Skill tags come from the regex extractor because the Gemini free-tier quota ran out before the chosen LLM extractor tagged every ad. These numbers will be replaced.

Generated 2026-12-03 19:05 UTC by `python -m sponsorscope.analysis.skills_compare`. Tables are in data/processed/phase4_*.csv (local), and figures in docs/figures/.

## Populations

All populations are restricted to data and analytics role families (decision D4).
- Main: non-senior (entry or mid) ads from direct employers, n = 354. Of these, 201 are from licensed sponsors (56.8%, 95% CI 51.6% to 61.8%).
- Subgroup: entry level by job title, n = 11 (too small for most tests).
- Comparison: all direct-employer ads (any seniority), n = 622.
- Recruitment-agency ads, reported separately, n = 2,745. The agency name is matched, not the hiring client's, so this comparison is weak.
- Skills tested: those appearing in at least 20 ads of the population.

## Plain-language summary

- In the main population, 12 of 33 tested skills differ between sponsor and non-sponsor ads after Benjamini-Hochberg correction (q < 0.05, employer-clustered tests).
- The largest significant differences: AWS +41.5 pp (44.8% vs 3.3%); Stakeholder management +25.9 pp (63.2% vs 37.3%); Consulting +22.2 pp (31.3% vs 9.2%); Machine learning +16.9 pp (18.9% vs 2.0%); Agile +16.0 pp (23.9% vs 7.8%).
- These are associations in one job board at one point in time. A licensed sponsor is not necessarily sponsoring the advertised role.

## Top skills (main population)

| skill | share of ads |
|---|---:|
| Teamwork | 54.2% |
| Stakeholder management | 52.0% |
| Risk/compliance | 37.6% |
| Communication | 35.6% |
| AWS | 26.8% |
| Azure | 26.0% |
| Problem solving | 25.1% |
| Leadership | 24.3% |
| Consulting | 21.8% |
| Finance | 21.5% |
| Attention to detail | 20.6% |
| Excel | 19.8% |
| SQL | 19.2% |
| Python | 17.5% |
| Agile | 16.9% |

![prevalence](figures/skills_prevalence_main.png)

## Sponsor vs non-sponsor: non-senior direct-employer ads (main)

| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |
|---|---:|---:|---|---:|---:|
| AWS | 44.8% | 3.3% | +41.5 pp (+33.6 to +48.7) | +1.10 | 0.003 |
| Stakeholder management | 63.2% | 37.3% | +25.9 pp (+15.5 to +35.6) | +0.52 | 0.021 |
| Attention to detail | 10.9% | 33.3% | -22.4 pp (-31.0 to -13.8) | -0.56 | 0.101 |
| Consulting | 31.3% | 9.2% | +22.2 pp (+14.0 to +29.8) | +0.57 | 0.014 |
| Machine learning | 18.9% | 2.0% | +16.9 pp (+10.9 to +23.1) | +0.62 | 0.003 |
| Agile | 23.9% | 7.8% | +16.0 pp (+8.4 to +23.2) | +0.45 | 0.048 |
| Excel | 12.9% | 28.8% | -15.8 pp (-24.4 to -7.3) | -0.40 | 0.146 |
| Leadership | 30.8% | 15.7% | +15.2 pp (+6.3 to +23.5) | +0.36 | 0.069 |
| GCP | 17.4% | 2.6% | +14.8 pp (+8.7 to +20.9) | +0.54 | 0.025 |
| Python | 23.9% | 9.2% | +14.7 pp (+7.0 to +22.0) | +0.41 | 0.021 |
| Spark | 15.4% | 2.0% | +13.5 pp (+7.8 to +19.2) | +0.53 | 0.017 |
| Docker/Kubernetes | 12.9% | 1.3% | +11.6 pp (+6.5 to +17.1) | +0.51 | 0.018 |
| Requirements/process | 17.4% | 7.2% | +10.2 pp (+3.3 to +16.8) | +0.32 | 0.024 |
| LLMs/GenAI | 19.9% | 9.8% | +10.1 pp (+2.5 to +17.2) | +0.29 | 0.454 |
| Healthcare | 7.0% | 17.0% | -10.0 pp (-17.3 to -3.3) | -0.32 | 0.139 |

![diff](figures/skills_sponsor_diff_main.png)

## Subgroup: entry level by title (n = 11)

(no skills met the minimum count)

## Comparison: all direct-employer ads

| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |
|---|---:|---:|---|---:|---:|
| AWS | 44.3% | 3.4% | +41.0 pp (+35.1 to +46.1) | +1.09 | 0.000 |
| Consulting | 42.7% | 12.1% | +30.6 pp (+23.6 to +36.7) | +0.71 | 0.002 |
| Stakeholder management | 71.1% | 47.8% | +23.3 pp (+15.1 to +31.1) | +0.48 | 0.012 |
| LLMs/GenAI | 30.4% | 7.7% | +22.6 pp (+16.5 to +28.1) | +0.60 | 0.073 |
| Machine learning | 25.3% | 2.9% | +22.4 pp (+17.3 to +27.1) | +0.71 | 0.000 |
| Leadership | 48.0% | 25.6% | +22.3 pp (+14.4 to +29.6) | +0.47 | 0.012 |
| GCP | 24.6% | 3.4% | +21.2 pp (+16.0 to +25.9) | +0.67 | 0.002 |
| Attention to detail | 7.7% | 28.0% | -20.3 pp (-27.1 to -13.9) | -0.55 | 0.068 |
| Agile | 28.0% | 9.2% | +18.8 pp (+12.5 to +24.3) | +0.50 | 0.017 |
| Excel | 9.6% | 26.6% | -16.9 pp (-23.8 to -10.5) | -0.45 | 0.080 |
| Azure | 34.7% | 19.3% | +15.4 pp (+8.0 to +22.1) | +0.35 | 0.230 |
| Python | 24.1% | 9.2% | +14.9 pp (+8.8 to +20.3) | +0.41 | 0.002 |
| Healthcare | 5.5% | 18.8% | -13.3 pp (-19.5 to -7.9) | -0.42 | 0.078 |
| Docker/Kubernetes | 13.7% | 1.0% | +12.8 pp (+8.9 to +16.5) | +0.56 | 0.003 |
| Spark | 14.9% | 2.9% | +12.0 pp (+7.5 to +16.1) | +0.45 | 0.004 |

## Recruitment-agency ads (separate)

| skill | sponsor | non-sponsor | diff (95% CI) | Cohen's h | q (BH) |
|---|---:|---:|---|---:|---:|
| Finance | 44.3% | 15.0% | +29.4 pp (+24.9 to +33.9) | +0.66 | 0.003 |
| Risk/compliance | 40.3% | 12.8% | +27.5 pp (+23.2 to +32.0) | +0.64 | 0.003 |
| Teamwork | 41.8% | 19.8% | +22.1 pp (+17.6 to +26.6) | +0.49 | 0.082 |
| Stakeholder management | 59.9% | 42.9% | +17.0 pp (+12.3 to +21.6) | +0.34 | 0.234 |
| Communication | 33.6% | 18.4% | +15.2 pp (+10.9 to +19.6) | +0.35 | 0.127 |
| Consulting | 21.1% | 10.1% | +11.0 pp (+7.5 to +14.9) | +0.31 | 0.119 |
| Attention to detail | 18.4% | 8.9% | +9.6 pp (+6.2 to +13.3) | +0.28 | 0.083 |
| C++/C# | 11.9% | 2.5% | +9.4 pp (+6.8 to +12.5) | +0.39 | 0.003 |
| Tableau | 1.9% | 11.1% | -9.1 pp (-10.8 to -7.1) | -0.40 | 0.071 |
| SQL | 22.3% | 31.0% | -8.8 pp (-12.6 to -4.5) | -0.20 | 0.253 |

## Robustness to the match definition

Strict = exact or alias matches only. Lenient = also counts unadjudicated and LLM-rejected review-band pairs as sponsors.

| skill | default diff | strict diff (q) | lenient diff (q) |
|---|---:|---:|---:|
| AWS | +41.5 pp | +43.5 pp (0.001) | +36.8 pp (0.017) |
| Stakeholder management | +25.9 pp | +22.4 pp (0.036) | +18.9 pp (0.168) |
| Consulting | +22.2 pp | +24.8 pp (0.001) | +17.8 pp (0.070) |
| Machine learning | +16.9 pp | +17.2 pp (0.001) | +14.8 pp (0.017) |
| Agile | +16.0 pp | +17.0 pp (0.023) | +14.9 pp (0.082) |
| GCP | +14.8 pp | +16.1 pp (0.014) | +12.7 pp (0.082) |
| Python | +14.7 pp | +14.6 pp (0.014) | +14.6 pp (0.049) |
| Spark | +13.5 pp | +14.6 pp (0.005) | +11.7 pp (0.055) |
| Docker/Kubernetes | +11.6 pp | +12.5 pp (0.007) | +10.2 pp (0.055) |
| Requirements/process | +10.2 pp | +10.7 pp (0.014) | +8.6 pp (0.082) |
| Data modelling | +8.9 pp | +10.0 pp (0.021) | +8.1 pp (0.082) |
| ETL/data pipelines | +8.8 pp | +8.6 pp (0.023) | +8.5 pp (0.057) |

## Employer concentration

The largest sponsor employer in the main population (capgemini) posted 123 of the 201 sponsor ads (61%). The sponsor sample comes from 54 employers. Re-running the main comparison without that employer (n = 231, 78 sponsor ads):

| skill | default diff (q) | without top employer: diff (q) |
|---|---:|---:|
| AWS | +41.5 pp (0.003) | below minimum count |
| Stakeholder management | +25.9 pp (0.021) | +16.6 pp (0.770) |
| Consulting | +22.2 pp (0.014) | +7.5 pp (0.883) |
| Machine learning | +16.9 pp (0.003) | below minimum count |
| Agile | +16.0 pp (0.048) | below minimum count |
| GCP | +14.8 pp (0.025) | below minimum count |
| Python | +14.7 pp (0.021) | +6.2 pp (0.770) |
| Spark | +13.5 pp (0.017) | below minimum count |
| Docker/Kubernetes | +11.6 pp (0.018) | below minimum count |
| Requirements/process | +10.2 pp (0.024) | +8.2 pp (0.607) |
| Data modelling | +8.9 pp (0.048) | below minimum count |
| ETL/data pipelines | +8.8 pp (0.024) | below minimum count |

Without it, 0 of 20 tested skills differ at q < 0.05. Differences that vanish here mostly describe one employer, not sponsors in general.

## Limitations

- Skills come from the Phase 3 extractor and contain errors; see docs/skills_evaluation.md.
- The sponsor flag comes from name matching (see docs/match_report.md) and means the employer is licensed, not that the role is sponsored.
- Ads are clustered within employers. The p-values account for this, but the Newcombe intervals shown do not, so they are somewhat too narrow.
- Differences may reflect employer size or sector rather than sponsor status.
