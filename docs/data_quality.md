# Data quality report

Generated 2026-12-03 14:32 UTC by `make quality` from data/processed/sponsorscope.duckdb.

## Counts

- Raw ad detail records: 7,443
- Empty records (ad withdrawn before details were fetched): 1
- Duplicates removed (same job ID): 0
- Duplicates removed (same employer, title, location and text): 648
- Clean ads: 6,794
- Ads posted between 2024-07-05 00:00:00 and 2026-12-03 00:00:00
- Sponsor register rows: 142,569

## Salary

- Salary disclosure rate (usable annual GBP salary): 55.7%
- Outcome of salary cleaning:
  - ok: 3,786
  - missing: 2,438
  - rate_per_day: 284
  - rate_per_hour: 240
  - non_gbp: 43
  - implausible: 3
- Midpoint salary, disclosed ads: P10 £29,500, median £37,500, P90 £75,000

## Who posted the ad

Reed's postedByDirectEmployer and postedByRecruitmentAgency search filters, plus an agency-name pattern. 'unknown' means the ad came only from a capped mixed search. Only 'direct' ads enter the main analysis.

- agency (reed_api_filter): 2,850
- direct (reed_api_filter): 2,402
- agency (name_pattern): 978
- agency (job_board): 538
- unknown (none): 26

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
| salary_text | 2,345 | 34.5% |
| salary_min | 3,008 | 44.3% |
| salary_max | 3,008 | 44.3% |
| salary_mid | 3,008 | 44.3% |
| salary_disclosed | 0 | 0.0% |
| salary_reason | 0 | 0.0% |
| poster | 0 | 0.0% |
| is_agency | 0 | 0.0% |
| agency_source | 0 | 0.0% |
| job_url | 0 | 0.0% |
| description | 0 | 0.0% |
| content_hash | 0 | 0.0% |
