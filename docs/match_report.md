# Employer matching report (Phase 2)

Generated 2026-12-02 21:35 UTC by `python -m sponsorscope.matching.pipeline`.

## Method

1. Normalise names: case, accents, `&`, bracketed notes, legal suffixes. Register names of the form 'X t/a Y' are indexed under both names.
2. Exact match on the normalised name, then a short list of verified brand acronyms (PwC, EY, JP Morgan).
3. Blocking on the first token, then rapidfuzz scoring `min(token_sort_ratio, ratio + 15)`. Pairs scoring 92 or more are accepted.
4. Review band: a fuzzy score from 80 up to 92, or identical 'core' names after removing generic words (e.g. Barclays vs Barclays Bank PLC). The LLM adjudicates these using name and town only: not run: no LLM key. These are **silver** decisions.
5. `sponsor_flag` = method in {exact, alias, fuzzy, llm_accept}. Unadjudicated review pairs count as not matched (conservative).

## Results

| match_method | distinct employer-location pairs | ads |
|---|---:|---:|
| exact | 80 | 123 |
| fuzzy | 1 | 2 |
| review | 50 | 88 |
| none | 715 | 1,406 |
| **total** | 846 | 1,619 |

- Ads with sponsor_flag: 125 of 1,619 (7.7%)
- Excluding recruitment-agency ads: 52 of 162 (32.1%)
- Entry-level, non-agency ads: 2 of 6 (33.3%)

## Accuracy (silver-label estimate)

Silver evaluation not run: no LLM key.

## What sponsor_flag does NOT mean

- It means the advertiser's name matches an organisation **licensed** to sponsor Worker or Temporary Worker visas on the register dated in data/manifest.md. It does **not** mean that this job offers sponsorship, or that the employer will sponsor a graduate.
- A group-level match (brand to a registered UK entity) may point to a sister company that holds the licence.
- Recruitment-agency ads name the agency, not the hiring company, so their flag describes the agency. They are excluded from the main analysis.
- Register status can change daily; ads and register are one snapshot each.
