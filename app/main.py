"""SponsorScope Streamlit app. Run: make app  (streamlit run app/main.py)"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DOCS, PROCESSED = ROOT / "docs", ROOT / "data" / "processed"

st.set_page_config(page_title="SponsorScope", layout="wide")
st.title("SponsorScope")
st.caption(
    "UK graduate data and analytics job ads: do licensed visa sponsors ask for different skills "
    "or advertise different pay? Sources: Reed.co.uk (job ads) and the Home Office register of "
    "licensed sponsors. Associations only. Not careers or immigration advice."
)
_p3 = PROCESSED / "phase3_summary.json"
if _p3.exists() and json.loads(_p3.read_text()).get("preliminary"):
    st.warning(
        "Preliminary results: skill tags come from the regex extractor while the chosen LLM "
        "extractor waits for Gemini quota. Numbers will be updated."
    )


def md(name: str) -> None:
    path = DOCS / name
    if path.exists():
        text = path.read_text()
        for line in text.split("\n"):
            if line.startswith("![") and "(figures/" in line:
                img = DOCS / line[line.index("(") + 1 : line.rindex(")")]
                if img.exists():
                    st.image(str(img))
        st.markdown("\n".join(ln for ln in text.split("\n") if not ln.startswith("![")))
    else:
        st.info(f"{name} has not been generated yet.")


def csv(name: str) -> pd.DataFrame | None:
    path = PROCESSED / name
    return pd.read_csv(path).drop(columns="Unnamed: 0", errors="ignore") if path.exists() else None


tabs = st.tabs(
    [
        "Findings",
        "Skills by employer type",
        "Pay and skills",
        "Check the evidence",
        "Evaluation results",
    ]
)

with tabs[0]:
    md("findings.md")

with tabs[1]:
    pop = st.radio(
        "Population",
        ["main", "entry", "all_direct", "agency"],
        horizontal=True,
        format_func={
            "main": "Non-senior, direct employers (main)",
            "entry": "Entry level by title, direct employers",
            "all_direct": "All direct employers",
            "agency": "Recruitment agencies",
        }.get,
    )
    df = csv(f"phase4_compare_{pop}.csv")
    if df is not None:
        show = df[
            [
                "skill",
                "sponsor_pct",
                "non_sponsor_pct",
                "diff",
                "diff_lo",
                "diff_hi",
                "cohens_h",
                "q_bh",
            ]
        ].copy()
        for c in ["sponsor_pct", "non_sponsor_pct", "diff", "diff_lo", "diff_hi"]:
            show[c] = (show[c] * 100).round(1)
        st.dataframe(show, hide_index=True, use_container_width=True)
        st.caption(
            "Percentages of ads; diff = sponsor minus non-sponsor (percentage points), "
            "q = Benjamini-Hochberg adjusted p-value. Skills are silver extractions."
        )
    md("skills_findings.md")

with tabs[2]:
    df = csv("phase5_pay_associations.csv")
    if df is not None:
        sk = df[df["feature"].str.startswith("skill: ") | (df["feature"] == "sponsor_flag")]
        st.dataframe(
            sk[["feature", "pct", "pct_lo", "pct_hi", "p", "shap_pct"]].round(3),
            hide_index=True,
            use_container_width=True,
        )
    md("pay_findings.md")

with tabs[3]:
    st.write(
        "Ask about the collected ads. Answers cite the ads they use and refuse when the "
        "evidence is weak."
    )
    q = st.text_input(
        "Question", placeholder="Which graduate ads from sponsors ask for Python and SQL?"
    )
    c1, c2 = st.columns(2)
    sponsor = c1.selectbox("Employer type", ["any", "licensed sponsor", "not a sponsor"])
    level = c2.selectbox("Seniority", ["any", "entry", "mid", "senior"])
    if q:
        from sponsorscope.analysis.data import load
        from sponsorscope.generation.answer import Assistant
        from sponsorscope.guardrails.injection import InvalidQuestion

        @st.cache_resource
        def get_assistant():
            ads, _ = load()
            return Assistant(ads=ads)

        filters = {
            "sponsor_flag": {"any": None, "licensed sponsor": True, "not a sponsor": False}[
                sponsor
            ],
            "seniority": None if level == "any" else level,
        }
        try:
            with st.spinner("Searching the ads..."):
                a = get_assistant().ask(q, filters=filters)
            if a.refused:
                st.warning(f"No answer: {a.reason}")
            else:
                st.markdown(a.answer)
                for c in a.citations:
                    st.markdown(f"[{c.n}] **{c.title}**, {c.employer} - [{c.url}]({c.url})")
            st.caption(
                f"route={a.route}, mode={a.mode}, prompt={a.prompt_version}, "
                f"latency={a.latency_s:.2f}s"
            )
        except InvalidQuestion as exc:
            st.error(str(exc))

with tabs[4]:
    md("evaluation.md")
    s = PROCESSED / "phase7_summary.json"
    if s.exists():
        st.json(json.loads(s.read_text()))
