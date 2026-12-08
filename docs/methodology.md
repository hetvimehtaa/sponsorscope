# Methodology

Decision numbers (Dn) refer to [decisions.md](decisions.md).

## 1. Data

- **Job ads.** Ads come from the Reed.co.uk Jobseeker API, collected 2 to 3 December 2026.
  - Searches use 27 level-prefixed role terms ("graduate", "junior" or "entry level", each
    combined with 9 roles), the 9 plain role terms, and 24 more terms run with the
    direct-employer filter only (D1, D5).
  - The client throttles requests, retries with backoff, waits out the hourly limit and caches
    every response.
  - The result is 7,443 unique jobs, cleaned to 6,794 ads after removing duplicates and an empty
    record.
- **Sponsor register.** The Home Office Register of Licensed Sponsors (workers) is dated
  2026-12-02 and has 142,569 rows. Its SHA-256 is in `data/manifest.md`.
- **Cleaning.**
  - HTML is stripped and HTML entities are unescaped.
  - Salary is kept only as annual GBP between £10k and £300k, using the midpoint of the range.
  - Emails, phone numbers and recruiter names are redacted before any indexing or LLM call.
  - pandera schemas validate the warehouse tables.
- **Who posted the ad.** Reed's direct-employer and agency filters label each ad; job boards
  such as eFinancialCareers count as agencies (D5).
- **Scope.**
  - Role family and seniority come from title rules; scope is the data and analytics role
    families (D4), 3,367 ads.
  - The main population is non-senior ads from direct employers (n = 354). Entry level by title
    is a subgroup (n = 11).

## 2. Sponsor matching

1. Names are normalised (legal suffixes, "t/a" splits).
2. Candidates are blocked on the first token.
3. A pair is accepted if it matches exactly, matches a verified alias, or scores at least 92
   with rapidfuzz (`min(token_sort_ratio, ratio + 15)`).
4. Pairs scoring 80 to 92, or sharing a "core name", form a review band. Gemini decides these
   using only the name and town.
5. Accuracy is estimated on a stratified sample of 100 pairs, labelled by an LLM choosing among
   the top 5 register candidates (silver). Estimates are weighted back to all pairs, with a
   stratified bootstrap CI and a Wilson bound on recall.
6. Strict and lenient match definitions are run as robustness checks.

## 3. Skills

- **Taxonomy.** 55 skills in 7 groups.
- **Extractors compared.** Three extractors are scored on a silver set of 100 ads, stratified by
  role family and labelled by Gemini with a verbatim quote required for every skill:
  - regex;
  - embedding: BGE-small, maximum segment cosine, threshold set by 5-fold CV;
  - LLM.
- **Final method: regex (D9).** The LLM extractor's lead (0.063 F1) is small and inflated,
  because it is scored against labels from the same model, and it could not tag every ad.

## 4. Skills by sponsor status

- **Tests.** For each skill present in at least 20 ads:
  - Shares are compared with a Newcombe CI and Cohen's h.
  - A logistic regression with employer-clustered standard errors gives the p-value.
  - Benjamini-Hochberg corrects across skills.
- **Robustness.**
  - Strict and lenient match definitions.
  - All direct ads and agency ads as comparison populations.
  - The main comparison rerun without the employer with the most sponsor ads (D7).

## 5. Pay

- **Skill-pay model.** Log salary is regressed on role family, seniority, region, contract type,
  full-time status, an agency-ad dummy, a sponsor dummy (direct ads only) and skills present in
  at least 30 ads. The sample is all 2,038 in-scope ads with a disclosed salary. OLS uses
  employer-clustered SEs.
- **Cross-check.** LightGBM with SHAP gives a second estimate of each skill's association.
  Both models are cross-validated with 5-fold GroupKFold by employer and logged to MLflow.
- **Sponsor effect.** Estimated by OLS on direct ads only (n = 106).
- **Disclosure bias.** Disclosure rates are reported by poster type, sponsor status and
  seniority.

## 6. Assistant

- **Retrieval.**
  - Chunks of 180 words with 30 words of overlap, from in-scope ads.
  - Dense (BGE + FAISS) and BM25 results are fused by reciprocal rank (k = 60), then reranked
    with a cross-encoder.
  - One hit per ad, with metadata filters.
- **Routing and refusal.**
  - Counting questions go to computed statistics.
  - Advice questions and prompt injection are refused.
  - Questions with weak evidence are refused: the top rerank logit is below 0, a threshold fixed
    before evaluation.
  - Answers cite the ads they use.
  - Ad text is wrapped as untrusted data, and the LLM step is optional.
- **Evaluation.**
  - 40 template questions (lookup, aggregate, comparison, unanswerable), with reference answers
    computed independently in pandas.
  - Retrieval ablations on 30 lookup queries.
  - An LLM judge was planned but not run (quota).

## 7. Honesty rules

- Every number in the docs comes from a script output.
- Metrics are labelled silver (LLM labels) or gold (human labels from `make revalidate`).
- Synthetic data appears only in unit tests.
- Raw ads stay local.
