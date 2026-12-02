"""Tests: the bridge is exact, the effects have the right algebra, outputs exist."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import model as Mo  # noqa: E402

M = json.load(open(ROOT / "outputs/metrics.json"))


@pytest.mark.parametrize("seg", list(M["segments"]))
def test_bridge_exact(seg):
    b = M["segments"][seg]
    assert abs(b["residual"]) < 1e-6
    assert sum(b["steps"].values()) == pytest.approx(b["change"], abs=1e-6)


def test_segments_add_up():
    S = M["segments"]
    assert S["United Kingdom"]["revenue_p1"] + S["International"]["revenue_p1"] == pytest.approx(S["All"]["revenue_p1"])
    assert S["United Kingdom"]["revenue_p2"] + S["International"]["revenue_p2"] == pytest.approx(S["All"]["revenue_p2"])


def test_retained_effects_add_to_retained_change():
    b = M["segments"]["All"]
    s, st = b["steps"], b["stats"]
    ret = sum(s[k] for k in ("price", "volume", "mix", "new_products", "discontinued_products"))
    assert ret == pytest.approx(st["retained_revenue_p2"] - st["retained_revenue_p1"], rel=1e-9)


def test_toy_example_by_hand():
    rows = [  # customer 1 buys in both years; customer 2 only in year 1; customer 3 only in year 2
        ("2010-01-05", 1, "A", 10, 2.0), ("2011-01-05", 1, "A", 12, 2.5), ("2010-02-05", 1, "B", 5, 4.0),
        ("2011-02-05", 1, "C", 3, 10.0), ("2010-03-05", 2, "A", 4, 2.0), ("2011-03-05", 3, "B", 2, 4.0)]
    df = pd.DataFrame(rows, columns=["InvoiceDate", "Customer ID", "sku", "Quantity", "Price"])
    df["d"] = pd.to_datetime(df.InvoiceDate)
    df["per"] = (df.d >= "2010-12-01").astype(int) + 1
    df["value"] = df.Quantity * df.Price
    df["ret"] = False
    b = Mo.bridge(df)
    s = b["steps"]
    assert s["new_customers"] == 8 and s["churned_customers"] == -8
    assert s["price"] == pytest.approx((2.5 - 2.0) * 12)
    assert s["volume"] == pytest.approx((12 - 10) * 2.0) and s["mix"] == pytest.approx(0)
    assert s["new_products"] == 30 and s["discontinued_products"] == -20
    assert abs(b["residual"]) < 1e-9


def test_outputs():
    assert len(list((ROOT / "excel").glob("RevenueBridge_*.xlsx"))) == 3
    for c in ("growth_waterfall", "growth_waterfall_by_market", "monthly_drivers", "products_3d"):
        assert (ROOT / f"outputs/charts/{c}.png").exists()
