"""Write docs/data_quality.md from the DuckDB warehouse (real counts only)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from sponsorscope.config import DB_PATH, DOCS
from sponsorscope.ingest.warehouse import connect


def build_report() -> str:
    con = connect(DB_PATH)
    tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    if "ads_clean" not in tables:
        raise SystemExit("ads_clean not found: run `make collect` and `make warehouse` first")
    stats = json.loads(con.execute("SELECT stats FROM load_stats").fetchall()[0][0])
    n = con.execute("SELECT count(*) FROM ads_clean").fetchall()[0][0]
    cols = [r[0] for r in con.execute("DESCRIBE ads_clean").fetchall()]
    miss = []
    for c in cols:
        k = con.execute(
            f'SELECT count(*) FROM ads_clean WHERE "{c}" IS NULL OR CAST("{c}" AS VARCHAR) = \'\''
        ).fetchall()[0][0]
        miss.append((c, k, k / n if n else 0))
    reasons = con.execute(
        "SELECT salary_reason, count(*) FROM ads_clean GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    disclosed = con.execute("SELECT avg(salary_disclosed::INT) FROM ads_clean").fetchall()[0][0]
    agency = con.execute(
        "SELECT poster || ' (' || agency_source || ')', count(*) FROM ads_clean "
        "GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    sal = con.execute(
        "SELECT quantile_cont(salary_mid, [0.1, 0.5, 0.9]) FROM ads_clean WHERE salary_disclosed"
    ).fetchall()[0][0]
    dates = con.execute("SELECT min(date_posted), max(date_posted) FROM ads_clean").fetchall()[0]
    reg_n = con.execute("SELECT count(*) FROM sponsor_register").fetchall()[0][0]
    con.close()

    lines = [
        "# Data quality report",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} by `make quality` "
        "from data/processed/sponsorscope.duckdb.",
        "",
        "## Counts",
        "",
        f"- Raw ad detail records: {stats['raw_ads']:,}",
        f"- Empty records (ad withdrawn before details were fetched): "
        f"{stats.get('empty_records', 0):,}",
        f"- Duplicates removed (same job ID): {stats['dup_job_id']:,}",
        f"- Duplicates removed (same employer, title, location and text): {stats['dup_content']:,}",
        f"- Clean ads: {n:,}",
        f"- Ads posted between {dates[0]} and {dates[1]}",
        f"- Sponsor register rows: {reg_n:,}",
        "",
        "## Salary",
        "",
        f"- Salary disclosure rate (usable annual GBP salary): {disclosed:.1%}",
        "- Outcome of salary cleaning:",
        *[f"  - {r}: {k:,}" for r, k in reasons],
    ]
    if sal:
        lines.append(
            f"- Midpoint salary, disclosed ads: P10 £{sal[0]:,.0f}, "
            f"median £{sal[1]:,.0f}, P90 £{sal[2]:,.0f}"
        )
    lines += [
        "",
        "## Who posted the ad",
        "",
        "Reed's postedByDirectEmployer and postedByRecruitmentAgency search filters, plus an "
        "agency-name pattern. 'unknown' means the ad came only from a capped mixed search. "
        "Only 'direct' ads enter the main analysis.",
        "",
        *[f"- {s}: {k:,}" for s, k in agency],
        "",
        "## Missingness (null or empty)",
        "",
        "| column | missing | share |",
        "|---|---:|---:|",
        *[f"| {c} | {k:,} | {p:.1%} |" for c, k, p in miss],
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "data_quality.md").write_text(build_report())
    print("Wrote docs/data_quality.md")


if __name__ == "__main__":
    main()
