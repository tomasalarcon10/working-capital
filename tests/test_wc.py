"""Tests: cycle algebra, exact bridge, forecast logic, coverage."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import model as Mo  # noqa: E402

M = json.load(open(ROOT / "outputs/metrics.json"))
MOD = [r for r in M["companies"] if r["status"] == "modelled"]


def test_universe():
    assert len(M["companies"]) == 85 and all(r["reason"] for r in M["companies"] if r["status"] != "modelled")


@pytest.mark.parametrize("r", MOD, ids=[r["ticker"] for r in MOD])
def test_cycle_and_bridge(r):
    for y in r["years"]:
        assert y["ccc"] == pytest.approx(y["dso"] + y["dio"] - y["dpo"])
        assert y["nwc"] == pytest.approx(y["ar"] + y["inv"] - y["ap"])
    tot = sum(b["growth"] + b["days"] for b in r["bridge"].values())
    assert tot == pytest.approx(r["nwc_change"], rel=1e-9, abs=1e-3)


def test_forecast_hold_days_keeps_ratio():
    last = {"ar": 100.0, "inv": 50.0, "ap": 30.0, "rev": 1000.0}
    d = {"dso": 36.5, "dio": 73.0, "dpo": 36.5}
    rows = Mo.forecast(last, 0.10, 0.5, d)
    assert rows[0]["nwc"] == pytest.approx(1100 * 0.1 + 550 * 0.2 - 550 * 0.1)
    assert rows[-1]["nwc"] - (last["ar"] + last["inv"] - last["ap"]) == pytest.approx(sum(x["cash_need"] for x in rows))


def test_zero_growth_hold_needs_no_cash():
    r = MOD[0]
    l = r["years"][-1]
    rows = Mo.forecast(l, 0.0, l["cogs"] / l["rev"], {k: l[k] for k in ("dso", "dio", "dpo")})
    assert abs(sum(x["cash_need"] for x in rows)) < 1e-3


def test_best_days_never_need_more_cash_than_hold():
    for r in MOD:
        assert r["scenarios"]["best"]["cash_need_total"] <= r["scenarios"]["hold"]["cash_need_total"] + 1e-3


def test_files():
    assert len(list((ROOT / "excel").glob("WorkingCapital_*.xlsx"))) == 86
    for c in ("featured_ccc", "featured_forecast", "ccc_universe", "days_3d"):
        assert (ROOT / f"outputs/charts/{c}.png").exists()
