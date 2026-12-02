"""Recompute the README numbers from data/*.csv (stdlib + pandas only).

Run:  python scripts/validate_model.py          # prints the numbers
      pytest                                     # asserts them against the README
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"


def load() -> dict[str, pd.DataFrame]:
    d = {n: pd.read_csv(DATA / f"{n}.csv") for n in ("sales", "products", "customers", "calendar")}
    d["sales"]["OrderDate"] = pd.to_datetime(d["sales"]["OrderDate"])
    d["sales"]["Revenue"] = d["sales"].UnitPrice * d["sales"].Quantity * (1 - d["sales"].Discount)
    d["sales"]["Gross"] = d["sales"].UnitPrice * d["sales"].Quantity
    return d


def kpis(sales: pd.DataFrame) -> dict:
    rev = sales.Revenue.sum()
    orders = sales.OrderID.nunique()
    return {
        "revenue": round(rev, 2),
        "orders": int(orders),
        "units": int(sales.Quantity.sum()),
        "aov": round(rev / orders, 2),
        "avg_discount_pct": round(100 * (1 - rev / sales.Gross.sum()), 2),
    }


def revenue_by_year(sales: pd.DataFrame) -> dict[int, float]:
    return {int(y): round(v, 2) for y, v in sales.groupby(sales.OrderDate.dt.year).Revenue.sum().items()}


def integrity(d: dict[str, pd.DataFrame]) -> dict:
    s = d["sales"]
    return {
        "orphan_products": int((~s.ProductID.isin(d["products"].ProductID)).sum()),
        "orphan_customers": int((~s.CustomerID.isin(d["customers"].CustomerID)).sum()),
        "dates_outside_calendar": int((~s.OrderDate.dt.strftime("%Y-%m-%d").isin(d["calendar"].Date)).sum()),
        "null_cells": int(s.isna().sum().sum()),
    }


def findings(d: dict[str, pd.DataFrame]) -> dict:
    s = d["sales"].merge(d["products"], on="ProductID").merge(d["customers"], on="CustomerID")
    cat = s.groupby("Category").Revenue.sum().sort_values(ascending=False)
    ctry = s.groupby("Country").Revenue.sum().sort_values(ascending=False)
    return {
        "top_category": (cat.index[0], round(cat.iloc[0], 2), round(100 * cat.iloc[0] / cat.sum(), 1)),
        "top_country": (ctry.index[0], round(ctry.iloc[0], 2), round(100 * ctry.iloc[0] / ctry.sum(), 1)),
        "top3_country_share_pct": round(100 * ctry.head(3).sum() / ctry.sum(), 1),
        "top_products": [(n, round(v, 2)) for n, v in s.groupby("ProductName").Revenue.sum().nlargest(3).items()],
    }


if __name__ == "__main__":
    data = load()
    print("KPIs", kpis(data["sales"]))
    print("By year", revenue_by_year(data["sales"]))
    print("Integrity", integrity(data))
    print("Findings", findings(data))
    print("Rows", {k: len(v) for k, v in data.items()})
