# Skill extraction evaluation (Phase 3)

Generated 2026-12-03 18:05 UTC by `python -m sponsorscope.skills.pipeline`.

- Taxonomy: 7 groups, 55 skills (`src/sponsorscope/skills/taxonomy.py`).
- Silver reference set: 100 ads, stratified by role family (seed 42), annotated by `gemini-3.5-flash-lite`. Each skill needs a verbatim quote, and quotes not found in the ad are dropped. **All metrics below are silver-label estimates.**
- Extractors: regex; LLM (`gemini-3.5-flash-lite`, batch of 8 ads); embedding (`BAAI/bge-small-en-v1.5`, max segment cosine; threshold chosen by 5-fold CV, per-fold [0.7, 0.71, 0.73, 0.72, 0.73], final 0.72).
- **Caveat:** the silver annotator and the LLM extractor are the same model, so the LLM extractor's silver scores are biased upward. That is why it must beat regex by 0.05 F1 to be chosen. The human gold sheet is the real test.

## Comparison (micro-averaged, silver labels)

| method | group | precision | recall | F1 | TP | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|
| regex | ALL | 0.65 | 0.87 | 0.74 | 343 | 187 | 53 |
| regex | languages | 0.90 | 1.00 | 0.95 | 76 | 8 | 0 |
| regex | bi_tools | 0.98 | 0.93 | 0.95 | 40 | 1 | 3 |
| regex | cloud_data | 0.90 | 0.89 | 0.89 | 55 | 6 | 7 |
| regex | ml_ai | 0.60 | 0.97 | 0.74 | 29 | 19 | 1 |
| regex | statistics | 0.49 | 0.78 | 0.60 | 21 | 22 | 6 |
| regex | domain | 0.42 | 0.88 | 0.57 | 42 | 58 | 6 |
| regex | soft_skills | 0.52 | 0.73 | 0.61 | 80 | 73 | 30 |
| llm | ALL | 0.80 | 0.81 | 0.80 | 322 | 83 | 74 |
| llm | languages | 0.96 | 0.96 | 0.96 | 73 | 3 | 3 |
| llm | bi_tools | 1.00 | 0.88 | 0.94 | 38 | 0 | 5 |
| llm | cloud_data | 0.96 | 0.82 | 0.89 | 51 | 2 | 11 |
| llm | ml_ai | 0.66 | 0.70 | 0.68 | 21 | 11 | 9 |
| llm | statistics | 0.78 | 0.67 | 0.72 | 18 | 5 | 9 |
| llm | domain | 0.52 | 0.60 | 0.56 | 29 | 27 | 19 |
| llm | soft_skills | 0.72 | 0.84 | 0.78 | 92 | 35 | 18 |
| embedding | ALL | 0.38 | 0.42 | 0.40 | 166 | 272 | 230 |
| embedding | languages | 0.82 | 0.43 | 0.57 | 33 | 7 | 43 |
| embedding | bi_tools | 0.81 | 0.70 | 0.75 | 30 | 7 | 13 |
| embedding | cloud_data | 0.34 | 0.47 | 0.39 | 29 | 56 | 33 |
| embedding | ml_ai | 0.21 | 0.77 | 0.33 | 23 | 88 | 7 |
| embedding | statistics | 0.18 | 0.48 | 0.26 | 13 | 59 | 14 |
| embedding | domain | 0.27 | 0.31 | 0.29 | 15 | 41 | 33 |
| embedding | soft_skills | 0.62 | 0.21 | 0.31 | 23 | 14 | 87 |

## Error analysis (most frequent errors against silver)

- **regex**: false positives [('Teamwork', 25), ('Stakeholder management', 20), ('Risk/compliance', 16), ('Presentation', 15), ('Requirements/process', 13)]; false negatives [('Communication', 19), ('Attention to detail', 6), ('Data modelling', 6), ('Finance', 5), ('Git', 2)]
- **llm**: false positives [('Requirements/process', 11), ('Communication', 9), ('Problem solving', 9), ('Teamwork', 8), ('Finance', 7)]; false negatives [('Finance', 15), ('Stakeholder management', 7), ('LLMs/GenAI', 7), ('Communication', 4), ('Data modelling', 4)]
- **embedding**: false positives [('Data visualisation', 24), ('Data modelling', 19), ('Deep learning', 16), ('NLP', 15), ('MLOps', 14)]; false negatives [('Communication', 38), ('Stakeholder management', 19), ('Python', 17), ('Attention to detail', 14), ('AWS', 12)]

## Final method

**regex**. Highest micro-F1 against the silver set, after requiring the LLM extractor to beat regex by at least 0.05 F1, because the silver labels come from the same model family and so favour it. Micro-F1: regex 0.741, llm 0.804, embedding 0.398. **Preliminary:** the comparison picks llm, but this table was built with regex (`SKILLS_METHOD=regex`) because the Gemini free-tier daily quota ran out before all ads were tagged. Results based on it are preliminary.

The final skills table `ad_skills` in DuckDB has 18,593 skill mentions across 3,117 of 3,367 data and analytics ads.

## Limitations

- The silver labels come from an LLM, not from people. Fill the gold sheet `docs/human_validation/skills_gold.csv` (local only, because it contains ad text) and run `make revalidate`.
- One annotator, 100 ads: per-group estimates for rare groups rest on few positives.
