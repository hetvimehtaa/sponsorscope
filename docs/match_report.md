# Employer matching report (Phase 2)

Generated 2026-12-03 02:25 UTC by `python -m sponsorscope.matching.pipeline`.

## Method

1. Normalise names: case, accents, `&`, bracketed notes, legal suffixes. Register names of the form 'X t/a Y' are indexed under both names.
2. Exact match on the normalised name, then a short list of verified brand acronyms (PwC, EY, JP Morgan).
3. Blocking on the first token, then rapidfuzz scoring `min(token_sort_ratio, ratio + 15)`. Pairs scoring 92 or more are accepted.
4. Review band: a fuzzy score from 80 up to 92, or identical 'core' names after removing generic words (e.g. Barclays vs Barclays Bank PLC). The LLM adjudicates these using name and town only: adjudicated 107 review-band pairs with gemini-3.5-flash-lite (silver). These are **silver** decisions.
5. `sponsor_flag` = method in {exact, alias, fuzzy, llm_accept}. Unadjudicated review pairs count as not matched (conservative).

## Results

| match_method | distinct employer-location pairs | ads |
|---|---:|---:|
| exact | 281 | 1,146 |
| fuzzy | 3 | 4 |
| llm_accept | 40 | 69 |
| llm_reject | 67 | 136 |
| none | 1,612 | 3,965 |
| **total** | 2,003 | 5,320 |

- Ads with sponsor_flag: 1,219 of 5,320 (22.9%)
- Excluding recruitment-agency ads: 1,008 of 1,540 (65.5%)
- Entry-level, non-agency ads: 16 of 26 (61.5%)

## Accuracy (silver-label estimate)

I drew a stratified sample of 101 distinct employer-location pairs, stratified by match method. The LLM chose which, if any, of the top-5 register candidates is the same organisation; this is a **silver** label. Estimates are weighted back to the population of pairs, with a stratified bootstrap 95% CI.

- Precision of sponsor_flag (silver-label estimate): 84.8% (95% CI 70.3% to 95.5%)
- Recall of sponsor_flag (silver-label estimate): 66.0% (95% CI 50.0% to 88.8%)

Per-stratum agreement between sponsor_flag and the silver label:

| stratum | n | agree |
|---|---:|---:|
| exact | 18 | 89% |
| fuzzy | 3 | 100% |
| llm_accept | 11 | 55% |
| llm_reject | 12 | 100% |
| none | 57 | 91% |

Caveats:
- Recall is optimistic: a true register entry missing from the top-5 candidates cannot be found by the silver labeller.
- The same model family adjudicated the review band, so silver labels and llm_accept/llm_reject decisions are not independent.
- Gold labels: fill `docs/human_validation/employer_match_gold.csv` (gold_is_sponsor = yes/no) and run `make revalidate`.

### Examples where the matcher and the silver label agree

- 'IT Career Switch' (Croydon) -> no match [none, 0]
- 'EC Resourcing' (London) -> no match [none, 0]
- 'MERJE Ltd' (Manchester) -> MERJE Limited [exact, 100]
- 'Honeywell Aerospace' (Yeovil) -> Honeywell Aerospace UK Co Limited [exact, 100]
- 'Clarion' (Tonbridge) -> Clarion Partners Europe (U.K.) Limited [llm_reject, 47]
- 'Venn Group' (London) -> Venn Partners LLP [llm_reject, 52]
- 'Techtronic Industries - Europe HQ' (Maidenhead) -> Techtronic Industries EMEA Ltd [llm_accept, 84]
- 'Nigel Wright Group' (Darlington) -> Nigel Wright Consultancy Limited [llm_accept, 71]
- 'James Andrew Recruitment Solutions (JAR Solutions)' (Birmingham) -> James Andrews Recruitment Solutions [fuzzy, 99]
- 'Building Design Partnership - BDP' (London) -> BUILDING DESIGN PARTNERSHIP LIMITED t/a BDP Ltd [fuzzy, 94]

### Examples where they disagree (likely errors)

- 'Michael Page Procurement & Supply Chain' (South East England): matcher -> no match [none, 0]; silver -> Michael Page International Recruitment Ltd
- 'Morgan Philips Executive' (London): matcher -> no match [none, 0]; silver -> Morgan Philips UK Limited
- 'Compass Group UK & Ireland Ltd' (Birmingham): matcher -> no match [none, 0]; silver -> Compass Group UK & Ireland Limited Registered Office
- 'Reed' (Cardiff): matcher -> no match [none, 0]; silver -> H Reed Limited
- 'Reed' (Twickenham): matcher -> no match [none, 0]; silver -> H Reed Limited
- 'Costa Coffee' (Horsham): matcher -> 3D Coffee (Oadby) Limited T/A Costa Coffee [exact, 100]; silver -> no match
- 'Costa Coffee' (Bristol): matcher -> 3D Coffee (Oadby) Limited T/A Costa Coffee [exact, 100]; silver -> no match
- 'Unipart' (Oxford): matcher -> UNIPART GROUP LIMITED [llm_accept, 70]; silver -> no match
- 'Randstad Technologies' (Salisbury): matcher -> Randstad UK Holding Ltd [llm_accept, 43]; silver -> no match
- 'Randstad Technologies' (Birmingham): matcher -> Randstad UK Holding Ltd [llm_accept, 43]; silver -> no match
- 'Isio' (Birmingham): matcher -> ISIO GROUP LIMITED [llm_accept, 57]; silver -> no match
- 'Randstad Technologies' (Watford): matcher -> Randstad UK Holding Ltd [llm_accept, 43]; silver -> no match

## What sponsor_flag does NOT mean

- It means the advertiser's name matches an organisation **licensed** to sponsor Worker or Temporary Worker visas on the register dated in data/manifest.md. It does **not** mean that this job offers sponsorship, or that the employer will sponsor a graduate.
- A group-level match (brand to a registered UK entity) may point to a sister company that holds the licence.
- Recruitment-agency ads name the agency, not the hiring company, so their flag describes the agency. They are excluded from the main analysis.
- Register status can change daily; ads and register are one snapshot each.
