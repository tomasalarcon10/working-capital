"""Excel vs Python on every recalculated company workbook and the database."""
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
M = json.load(open(ROOT / "outputs/metrics.json"))
cells = json.load(open(ROOT / "outputs/excel_cells.json"))
n = bad = 0
worst = 0.0


def chk(xl, py, w):
    global n, bad, worst
    n += 1
    if isinstance(py, bool):
        ok = xl is py
    else:
        g = abs(xl - py) / max(1.0, abs(py))
        worst = max(worst, g)
        ok = g < 1e-9
    if not ok:
        bad += 1
        print("MISMATCH", w, xl, py)


for r in M["companies"]:
    if r["status"] != "modelled":
        continue
    wb = load_workbook(ROOT / f"excel/WorkingCapital_{r['ticker'].replace('.', '_').replace('-', '_')}.xlsx", data_only=True)
    c = cells[r["ticker"]]
    g = lambda ref: wb[ref.split("!")[0]][ref.split("!")[1]].value
    chk(g(c["ccc_last"]), r["years"][-1]["ccc"], r["ticker"] + " ccc")
    chk(g(c["nwc_change"]), r["nwc_change"] / 1e6, r["ticker"] + " nwc change")
    chk(g(c["ok"]), True, r["ticker"] + " bridge")
    for sc in ("hold", "best", "peer"):
        chk(g(c[sc]), r["scenarios"][sc]["cash_need_total"] / 1e6, f"{r['ticker']} {sc}")
db = load_workbook(ROOT / "excel/WorkingCapital_Database.xlsx", data_only=True)["Companies"]
chk(db[cells["_db"]["median_ccc"]].value, M["summary"]["median_ccc"], "median ccc")
chk(db[cells["_db"]["neg"]].value, len(M["summary"]["negative_ccc"]), "negative ccc")
print(f"checked {n} values, mismatches {bad}, worst gap {worst:.1e}")
sys.exit(1 if bad else 0)
