import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_model as vm  # noqa: E402

README = (ROOT / "README.md").read_text(encoding="utf-8")
D = vm.load()


def fmt(x: float) -> str:
    return f"{x:,.2f}"


def test_row_counts_match_the_table() -> None:
    for name, n in {"sales": 2155, "products": 77, "customers": 91, "calendar": 1096}.items():
        assert len(D[name]) == n
        assert f"{n:,}" in README


def test_headline_kpis_in_readme_match_the_data() -> None:
    k = vm.kpis(D["sales"])
    assert fmt(k["revenue"]) in README
    assert str(k["orders"]) in README
    assert f"{k['units']:,}".replace(",", "") in README.replace(",", "")
    assert fmt(k["aov"]) in README


def test_revenue_by_year_matches() -> None:
    for year, v in vm.revenue_by_year(D["sales"]).items():
        assert f"{year} {fmt(v)}" in README


def test_referential_integrity() -> None:
    assert vm.integrity(D) == {
        "orphan_products": 0, "orphan_customers": 0, "dates_outside_calendar": 0, "null_cells": 0,
    }


def test_slicer_example_1996_confections() -> None:
    s = D["sales"].merge(D["products"], on="ProductID")
    x = s[(s.OrderDate.dt.year == 1996) & (s.Category == "Confections")]
    assert x.OrderID.nunique() == 56 and int(x.Quantity.sum()) == 1357
    assert fmt(x.Revenue.sum()) == "29,685.55"


def test_last_order_date_is_the_partial_month_claimed() -> None:
    assert D["sales"].OrderDate.max().strftime("%Y-%m-%d") == "1998-05-06"


def test_dax_file_matches_readme_measures() -> None:
    dax = (ROOT / "measures.dax").read_text(encoding="utf-8")
    for line in re.findall(r"^(Total Revenue = .*|Orders = .*|Units Sold = .*)$", README, re.M):
        assert line.strip() in dax, line
