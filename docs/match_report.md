# Employer matching report (Phase 2)

Generated 2026-12-03 14:34 UTC by `python -m sponsorscope.matching.pipeline`.

## Method

1. Normalise names: case, accents, `&`, bracketed notes, legal suffixes. Register names of the form 'X t/a Y' are indexed under both names.
2. Exact match on the normalised name, then a short list of verified brand acronyms (PwC, EY, JP Morgan).
3. Blocking on the first token, then rapidfuzz scoring `min(token_sort_ratio, ratio + 15)`. Pairs scoring 92 or more are accepted.
4. Review band: a fuzzy score from 80 up to 92, or identical 'core' names after removing generic words (e.g. Barclays vs Barclays Bank PLC). The LLM adjudicates these using name and town only: adjudicated 170 review-band pairs with gemini-3.5-flash-lite (silver). These are **silver** decisions.
5. `sponsor_flag` = method in {exact, alias, fuzzy, llm_accept}. Unadjudicated review pairs count as not matched (conservative).

## Results

| match_method | distinct employer-location pairs | ads |
|---|---:|---:|
| exact | 487 | 1,880 |
| fuzzy | 6 | 7 |
| llm_accept | 78 | 116 |
| llm_reject | 92 | 184 |
| none | 1,915 | 4,607 |
| **total** | 2,578 | 6,794 |

- Ads with sponsor_flag: 2,003 of 6,794 (29.5%)
- Excluding recruitment-agency ads: 1,254 of 2,402 (52.2%)
- Entry-level, non-agency ads: 17 of 42 (40.5%)

## Accuracy (silver-label estimate)

I drew a stratified sample of 100 distinct employer-location pairs, stratified by match method. The LLM chose which, if any, of the top-5 register candidates is the same organisation; this is a **silver** label. Estimates are weighted back to the population of pairs, with a stratified bootstrap 95% CI.

- Precision of sponsor_flag (silver-label estimate): 84.0% (95% CI 70.5% to 93.8%)
- Recall of sponsor_flag (silver-label estimate): 100.0% (95% CI 100.0% to 100.0%)
- Caution: 0 of 51 sampled unmatched pairs were silver sponsors, so the bootstrap interval for recall is degenerate. The Wilson 95% upper bound on the miss rate among the 1,915 unmatched pairs is 7.0%, which means recall could be as low as about 78%. An earlier run on fewer ads, with a different sample, estimated recall at 66%. Treat recall as uncertain until the gold sheet is filled in.

Per-stratum agreement between sponsor_flag and the silver label:

| stratum | n | agree |
|---|---:|---:|
| exact | 20 | 90% |
| fuzzy | 6 | 100% |
| llm_accept | 11 | 45% |
| llm_reject | 12 | 100% |
| none | 51 | 100% |

Caveats:
- Recall is optimistic: a true register entry missing from the top-5 candidates cannot be found by the silver labeller.
- The same model family adjudicated the review band, so silver labels and llm_accept/llm_reject decisions are not independent.
- Gold labels: fill `docs/human_validation/employer_match_gold.csv` (gold_is_sponsor = yes/no) and run `make revalidate`.

### Examples where the matcher and the silver label agree

- 'GreatWell Homes' (Wellingborough) -> no match [none, 0]
- 'IT Career Switch' (Worthing) -> no match [none, 0]
- 'MERJE Ltd' (Wolverhampton) -> MERJE Limited [exact, 100]
- 'Trescal Limited' (Chorley) -> Trescal Limited [exact, 100]
- 'Oliver James' (Cayman Islands) -> Oliver James Homes Ltd [llm_reject, 80]
- 'Prima Group' (Liverpool) -> Prima International Ltd [llm_reject, 53]
- 'Carter Jonas' (London) -> Carter Jonas Service Company [llm_accept, 75]
- 'Muller UK & Ireland' (Stonehouse) -> Muller UK & Ireland Group LLP T/A Muller Milk & Ingredients [llm_accept, 86]
- 'James Andrew Recruitment Solutions (JAR Solutions)' (Birmingham) -> James Andrews Recruitment Solutions [fuzzy, 99]
- 'Building Design Partnership - BDP' (London) -> BUILDING DESIGN PARTNERSHIP LIMITED t/a BDP Ltd [fuzzy, 94]

### Examples where they disagree (likely errors)

- 'Costa Coffee' (Bristol): matcher -> 3D Coffee (Oadby) Limited T/A Costa Coffee [exact, 100]; silver -> no match
- 'Costa Coffee' (Taunton): matcher -> 3D Coffee (Oadby) Limited T/A Costa Coffee [exact, 100]; silver -> no match
- 'Breedon Group plc' (Derby): matcher -> Breedon Group Services Ltd [llm_accept, 74]; silver -> no match
- 'Randstad Technologies' (Manchester): matcher -> Randstad UK Holding Ltd [llm_accept, 43]; silver -> no match
- 'Isio' (Reading): matcher -> ISIO GROUP LIMITED [llm_accept, 57]; silver -> no match
- 'Inizio' (Ashby-de-la-Zouch): matcher -> Inizio Services UK Limited [llm_accept, 57]; silver -> no match
- 'Sagacity' (London): matcher -> Sagacity Solutions Ltd [llm_accept, 62]; silver -> no match
- 'Pinnacle Group' (Ellesmere Port): matcher -> PINNACLE UK SERVICES LTD [llm_accept, 52]; silver -> no match

## What sponsor_flag does NOT mean

- It means the advertiser's name matches an organisation **licensed** to sponsor Worker or Temporary Worker visas on the register dated in data/manifest.md. It does **not** mean that this job offers sponsorship, or that the employer will sponsor a graduate.
- A group-level match (brand to a registered UK entity) may point to a sister company that holds the licence.
- Recruitment-agency ads name the agency, not the hiring company, so their flag describes the agency. They are excluded from the main analysis.
- Register status can change daily; ads and register are one snapshot each.
