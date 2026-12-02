# Data quality report

Generated 2026-12-02 21:35 UTC by `make quality` from data/processed/sponsorscope.duckdb.

## Counts

- Raw ad detail records: 1,696
- Duplicates removed (same job ID): 0
- Duplicates removed (same employer, title, location and text): 77
- Clean ads: 1,619
- Ads posted between 2024-07-05 00:00:00 and 2026-11-11 00:00:00
- Sponsor register rows: 142,569

## Salary

- Salary disclosure rate (usable annual GBP salary): 77.8%
- Outcome of salary cleaning:
  - ok: 1,260
  - missing: 218
  - rate_per_day: 102
  - rate_per_hour: 29
  - non_gbp: 10
- Midpoint salary, disclosed ads: P10 £30,000, median £35,000, P90 £80,000

## Recruitment-agency flag

- reed_api_filter: 1,360
- none: 162
- name_pattern: 97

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
| salary_text | 203 | 12.5% |
| salary_min | 359 | 22.2% |
| salary_max | 359 | 22.2% |
| salary_mid | 359 | 22.2% |
| salary_disclosed | 0 | 0.0% |
| salary_reason | 0 | 0.0% |
| is_agency | 0 | 0.0% |
| agency_source | 0 | 0.0% |
| job_url | 0 | 0.0% |
| description | 0 | 0.0% |
| content_hash | 0 | 0.0% |
