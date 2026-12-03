# Data quality report

Generated 2026-12-03 02:23 UTC by `make quality` from data/processed/sponsorscope.duckdb.

## Counts

- Raw ad detail records: 5,894
- Empty records (ad withdrawn before details were fetched): 1
- Duplicates removed (same job ID): 0
- Duplicates removed (same employer, title, location and text): 573
- Clean ads: 5,320
- Ads posted between 2024-07-05 00:00:00 and 2026-12-02 00:00:00
- Sponsor register rows: 142,569

## Salary

- Salary disclosure rate (usable annual GBP salary): 63.5%
- Outcome of salary cleaning:
  - ok: 3,380
  - missing: 1,422
  - rate_per_day: 280
  - rate_per_hour: 194
  - non_gbp: 42
  - implausible: 2
- Midpoint salary, disclosed ads: P10 £30,000, median £36,500, P90 £77,500

## Who posted the ad

Reed's postedByDirectEmployer and postedByRecruitmentAgency search filters, plus an agency-name pattern. 'unknown' means the ad came only from a capped mixed search. Only 'direct' ads enter the main analysis.

- agency (reed_api_filter): 2,850
- direct (reed_api_filter): 1,540
- agency (name_pattern): 897
- unknown (none): 33

## Missingness (null or empty)

| column | missing | share |
|---|---:|---:|
| job_id | 0 | 0.0% |
| employer_id | 0 | 0.0% |
| employer_name | 0 | 0.0% |
| job_title | 0 | 0.0% |
| seniority | 0 | 0.0% |
| role_family | 0 | 0.0% |
| location | 0 | 0.0% |
| date_posted | 0 | 0.0% |
| expiration_date | 0 | 0.0% |
| contract_type | 0 | 0.0% |
| full_time | 0 | 0.0% |
| part_time | 0 | 0.0% |
| salary_type | 0 | 0.0% |
| salary_text | 1,363 | 25.6% |
| salary_min | 1,940 | 36.5% |
| salary_max | 1,940 | 36.5% |
| salary_mid | 1,940 | 36.5% |
| salary_disclosed | 0 | 0.0% |
| salary_reason | 0 | 0.0% |
| poster | 0 | 0.0% |
| is_agency | 0 | 0.0% |
| agency_source | 0 | 0.0% |
| job_url | 0 | 0.0% |
| description | 0 | 0.0% |
| content_hash | 0 | 0.0% |
