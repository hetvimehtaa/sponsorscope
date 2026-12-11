"""Headline README figure: sponsor-vs-non-sponsor skill gaps, with and without the top employer.

Reads only the aggregate comparison tables written by `make skills`
(data/processed/phase4_compare_main*.csv) and writes docs/figures/readme_headline.png.
No ad text is read or plotted.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "docs" / "figures" / "readme_headline.png"

BLUE = "#2a5bd7"
ORANGE = "#d9822b"


def main() -> None:
    full = pd.read_csv(PROC / "phase4_compare_main.csv")
    excl = pd.read_csv(PROC / "phase4_compare_main_excl_top_employer.csv")
    skills = excl["skill"].tolist()  # skills still testable without the top employer
    full = full.set_index("skill").loc[skills]
    excl = excl.set_index("skill").loc[skills]
    order = full["diff"].sort_values().index
    full, excl = full.loc[order], excl.loc[order]

    fig, ax = plt.subplots(figsize=(8, 6.2))
    y = range(len(order))
    off = 0.18
    for df, dy, colour, label in [
        (full, off, BLUE, f"All sponsor ads (n={int(full['sponsor_n'].iloc[0])})"),
        (excl, -off, ORANGE, f"Without Capgemini (n={int(excl['sponsor_n'].iloc[0])})"),
    ]:
        pos = [i + dy for i in y]
        ax.errorbar(
            df["diff"] * 100,
            pos,
            xerr=[(df["diff"] - df["diff_lo"]) * 100, (df["diff_hi"] - df["diff"]) * 100],
            fmt="none",
            ecolor=colour,
            alpha=0.45,
            capsize=2,
        )
        sig = df["q_bh"] < 0.05
        ax.scatter(
            df["diff"][sig] * 100,
            [p for p, s in zip(pos, sig, strict=True) if s],
            color=colour,
            s=36,
            zorder=3,
            label=label,
        )
        ax.scatter(
            df["diff"][~sig] * 100,
            [p for p, s in zip(pos, sig, strict=True) if not s],
            facecolors="white",
            edgecolors=colour,
            s=36,
            zorder=3,
        )
    ax.axvline(0, color="#555", lw=0.8)
    ax.set_yticks(list(y))
    ax.set_yticklabels(order)
    ax.set_xlabel("Sponsor minus non-sponsor share of ads (pp, 95% CI)")
    ax.set_title(
        "Skill gaps in non-senior data ads vanish without one employer\n"
        "filled = differs after BH correction (q < 0.05); hollow = no detectable difference",
        fontsize=10,
    )
    ax.legend(loc="lower right", fontsize=9, frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(order)} skills)")


if __name__ == "__main__":
    main()
