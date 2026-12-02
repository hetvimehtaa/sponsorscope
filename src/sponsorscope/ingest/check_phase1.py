"""Phase 1 acceptance check: clean ads table exists, is valid, and a quality report exists."""

from __future__ import annotations

import sys

from sponsorscope.config import DB_PATH, DOCS
from sponsorscope.ingest.schemas import ads_clean_schema
from sponsorscope.ingest.warehouse import connect


def main() -> int:
    problems = []
    con = connect(DB_PATH)
    tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    for t in ("sponsor_register", "ads_clean"):
        if t not in tables:
            problems.append(f"missing table {t}")
    if "ads_clean" in tables:
        df = con.execute("SELECT * FROM ads_clean").df()
        ads_clean_schema.validate(df, lazy=True)
        print(f"ads_clean: {len(df):,} rows (target 3,000+)")
        if len(df) < 3000:
            print("note: below the 3,000 target; report the real number in PROGRESS.md")
    con.close()
    if not (DOCS / "data_quality.md").exists():
        problems.append("docs/data_quality.md missing")
    for p in problems:
        print(f"FAIL: {p}")
    print("Phase 1 check:", "FAIL" if problems else "PASS")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
