"""Entity-resolution tests on a synthetic register (fixture in conftest)."""

import pandas as pd

from sponsorscope.matching.fuzzy import RegisterIndex, match_employers, match_one
from sponsorscope.matching.normalise import name_variants, normalise_name


def test_normalise_name():
    assert normalise_name("ACME Analytics Ltd.") == "acme analytics"
    assert normalise_name("Smith & Sons (UK) Limited") == "smith and sons"
    assert normalise_name("Café Nero PLC") == "cafe nero"
    assert normalise_name("") == ""


def test_trading_as_variants():
    assert name_variants("Contoso Group Ltd t/a Contoso Data") == [
        "contoso group t a contoso data",
        "contoso group",
        "contoso data",
    ]


def test_exact_fuzzy_review_none(synthetic_register):
    idx = RegisterIndex.build(synthetic_register)
    assert match_one("Acme Analytics Ltd", "London", idx)["match_method"] == "exact"
    assert match_one("Contoso Data", "Bristol", idx)["matched_org"].startswith("Contoso")
    fz = match_one("Northwind Trader", "Leeds", idx)
    assert fz["match_method"] == "fuzzy" and fz["matched_org"] == "Northwind Traders PLC"
    rv = match_one("Blue Fox Consultants", "Manchester", idx)
    assert rv["match_method"] == "review"
    assert match_one("Totally Unrelated Co", "York", idx)["match_method"] == "none"


def test_short_subset_name_not_auto_matched(synthetic_register):
    idx = RegisterIndex.build(synthetic_register)
    assert match_one("Acme", "London", idx)["match_method"] != "fuzzy"


def test_match_employers_flags(synthetic_register):
    ads = pd.DataFrame(
        {
            "job_id": [1, 2, 3],
            "employer_name": ["Acme Analytics Ltd", "Nobody Ltd", "Acme Analytics Ltd"],
            "location": ["London", "York", "London"],
        }
    )
    m = match_employers(ads, synthetic_register)
    assert list(m.sort_values("job_id")["sponsor_flag"]) == [True, False, True]


def test_core_name_goes_to_review_not_auto_accept():
    reg = pd.DataFrame({"organisation_name": ["Fabrikam Bank PLC"], "town": ["London"]})
    idx = RegisterIndex.build(reg)
    m = match_one("Fabrikam", "London", idx)
    assert m["match_method"] == "review" and m["matched_org"] == "Fabrikam Bank PLC"


def test_top_candidates_ranked():
    from sponsorscope.matching.fuzzy import top_candidates

    reg = pd.DataFrame(
        {
            "organisation_name": ["Fabrikam Bank PLC", "Fabrikam Foods Ltd", "Zebra Ltd"],
            "town": ["London", "Leeds", "York"],
        }
    )
    idx = RegisterIndex.build(reg)
    cands = top_candidates(normalise_name("Fabrikam Bank"), idx, k=2)
    assert cands[0][0] == "Fabrikam Bank PLC" and len(cands) == 2
