"""Load the sponsor register and cleaned Reed ads into DuckDB, validated with pandera."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

from sponsorscope.config import DB_PATH, REGISTER_CSV
from sponsorscope.ingest.cleaning import clean_ads
from sponsorscope.ingest.reed_collector import REED_CACHE
from sponsorscope.ingest.schemas import ads_clean_schema, register_schema


def connect(path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path))


def load_register(con: duckdb.DuckDBPyConnection, csv_path: Path = REGISTER_CSV) -> int:
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = ["organisation_name", "town", "county", "type_rating", "route"]
    for col in df.columns:
        df[col] = df[col].str.strip().replace("", None)
    df = df[df["organisation_name"].notna()]
    register_schema.validate(df)
    con.register("register_df", df)
    con.execute("CREATE OR REPLACE TABLE sponsor_register AS SELECT * FROM register_df")
    con.unregister("register_df")
    return len(df)


def read_raw_jobs(cache_dir: Path = REED_CACHE) -> pd.DataFrame:
    files = sorted((cache_dir / "jobs").glob("*.json"))
    return pd.DataFrame([json.loads(f.read_text()) for f in files])


def load_ads(con: duckdb.DuckDBPyConnection, cache_dir: Path = REED_CACHE) -> dict:
    raw = read_raw_jobs(cache_dir)
    if raw.empty:
        return {"raw_ads": 0}
    agency_path = cache_dir / "agency_ids.json"
    agency_ids = set(json.loads(agency_path.read_text())) if agency_path.exists() else set()
    # Reed returns an all-empty record (jobId 0, no title) for ads withdrawn since the search
    empty = (raw["jobId"].fillna(0).astype(int) == 0) | raw["jobTitle"].fillna("").str.strip().eq(
        ""
    )
    raw = raw[~empty].reset_index(drop=True)
    direct_path = cache_dir / "direct_ids.json"
    direct_ids = set(json.loads(direct_path.read_text())) if direct_path.exists() else None
    clean, dup = clean_ads(raw, agency_ids, direct_ids)
    ads_clean_schema.validate(clean, lazy=True)

    keep = [c for c in raw.columns if raw[c].map(lambda v: not isinstance(v, dict | list)).all()]
    con.register("raw_df", raw[keep])
    con.execute("CREATE OR REPLACE TABLE ads_raw AS SELECT * FROM raw_df")
    con.unregister("raw_df")
    con.register("clean_df", clean)
    con.execute("CREATE OR REPLACE TABLE ads_clean AS SELECT * FROM clean_df")
    con.unregister("clean_df")

    hits_path = cache_dir / "search_hits.json"
    if hits_path.exists():
        hits = pd.DataFrame(json.loads(hits_path.read_text()))
        con.register("hits_df", hits)
        con.execute("CREATE OR REPLACE TABLE search_hits AS SELECT * FROM hits_df")
        con.unregister("hits_df")

    stats = {
        "raw_ads": len(raw) + int(empty.sum()),
        "empty_records": int(empty.sum()),
        "clean_ads": len(clean),
        **dup,
    }
    con.execute(
        "CREATE OR REPLACE TABLE load_stats AS SELECT * FROM (SELECT ?::JSON AS stats)",
        [json.dumps(stats)],
    )
    return stats


def main() -> None:
    con = connect()
    n_reg = load_register(con)
    print(f"sponsor_register: {n_reg:,} rows")
    stats = load_ads(con)
    if stats["raw_ads"] == 0:
        print("No cached Reed ads yet: run `make collect` once REED_API_KEY is in .env")
    else:
        print(f"ads: {stats}")
    con.close()


if __name__ == "__main__":
    main()
