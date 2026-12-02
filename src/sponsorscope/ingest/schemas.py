"""pandera schemas for warehouse tables."""

from __future__ import annotations

import pandera.pandas as pa
from pandera.pandas import Check, Column

from sponsorscope.ingest.cleaning import SALARY_MAX_PLAUSIBLE, SALARY_MIN_PLAUSIBLE
from sponsorscope.ingest.titles import ROLE_FAMILIES, SENIORITY_LEVELS

salary_range = Check.in_range(SALARY_MIN_PLAUSIBLE, SALARY_MAX_PLAUSIBLE)

ads_clean_schema = pa.DataFrameSchema(
    {
        "job_id": Column(int, unique=True),
        "employer_name": Column(str),
        "job_title": Column(str, Check.str_length(min_value=1)),
        "location": Column(str),
        "seniority": Column(str, Check.isin(SENIORITY_LEVELS)),
        "role_family": Column(str, Check.isin(ROLE_FAMILIES)),
        "date_posted": Column("datetime64[ns]", nullable=True, coerce=True),
        "salary_min": Column(float, salary_range, nullable=True, coerce=True),
        "salary_max": Column(float, salary_range, nullable=True, coerce=True),
        "salary_mid": Column(float, salary_range, nullable=True, coerce=True),
        "salary_disclosed": Column(bool),
        "is_agency": Column(bool),
        "description": Column(str),
        "content_hash": Column(str, unique=True),
    },
    checks=[
        Check(
            lambda df: (df["salary_disclosed"] == df["salary_mid"].notna()).all(),
            error="salary_disclosed must match presence of salary_mid",
        ),
        Check(
            lambda df: (df["salary_min"].isna() | (df["salary_min"] <= df["salary_max"])).all(),
            error="salary_min must be <= salary_max",
        ),
    ],
    strict=False,
)

register_schema = pa.DataFrameSchema(
    {
        "organisation_name": Column(str, Check.str_length(min_value=1)),
        "town": Column(str, nullable=True),
        "county": Column(str, nullable=True),
        "type_rating": Column(str, nullable=True),
        "route": Column(str, nullable=True),
    }
)
