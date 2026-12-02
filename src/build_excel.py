"""Working capital in Excel, live formulas: excel/WorkingCapital_<ticker>.xlsx (one per company)
- Statements  receivables, inventory, payables, revenue, cost of revenue by year (blue)
- Cycle       DSO, DIO, DPO, CCC and operating working capital by year; the growth-vs-days bridge (formulas)
- Forecast    growth, cost ratio and target days (blue, three scenarios) and the cash need for three years (formulas)
excel/WorkingCapital_Database.xlsx: all 85 companies. Blue = inputs, black = formulas, yellow = key outputs.
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
A = "Arial"
F_IN, F_CALC = Font(name=A, color="0000FF", size=10), Font(name=A, color="000000", size=10)
F_B, F_T, F_H = Font(name=A, bold=True, size=10), Font(name=A, bold=True, size=14), Font(name=A, bold=True, size=10, color="FFFFFF")
FILL_H, FILL_KEY = PatternFill("solid", fgColor="1E2761"), PatternFill("solid", fgColor="FFF2CC")
NUM, D1 = '#,##0;(#,##0);"-"', "0.0"
SC = 1e6


def put(ws, ref, v, font=F_IN, fmt=None, fill=None):
    c = ws[ref]
    c.value, c.font = v, font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill


def hdr(ws, r, c, t):
    x = ws.cell(r, c, t)
    x.font, x.fill = F_H, FILL_H


def company(r):
    wb = Workbook()
    s = wb.active
    s.title = "Statements"
    put(s, "A1", f"{r['name']} ({r['ticker']}): working capital, {r['currency']} millions", F_T)
    s.column_dimensions["A"].width = 26
    Y = r["years"]
    labels = [("Receivables", "ar"), ("Inventory", "inv"), ("Payables", "ap"), ("Revenue", "rev"), ("Cost of revenue", "cogs")]
    for j, y in enumerate(Y):
        col = chr(66 + j)
        s.column_dimensions[col].width = 14
        hdr(s, 3, 2 + j, y["date"])
        for i, (t, k) in enumerate(labels):
            put(s, f"A{4 + i}", t, F_B)
            put(s, f"{col}{4 + i}", y[k] / SC, F_IN, NUM)
    if not r["inventory_reported"]:
        put(s, "A10", "Inventory not reported in some years: set to zero.", F_CALC)
    c = wb.create_sheet("Cycle")
    c.column_dimensions["A"].width = 34
    for j, y in enumerate(Y):
        col = chr(66 + j)
        c.column_dimensions[col].width = 14
        hdr(c, 1, 2 + j, y["date"])
        f = {2: f"=Statements!{col}4/Statements!{col}7*365", 3: f"=Statements!{col}5/Statements!{col}8*365",
             4: f"=Statements!{col}6/Statements!{col}8*365", 5: f"={col}2+{col}3-{col}4",
             6: f"=Statements!{col}4+Statements!{col}5-Statements!{col}6"}
        for row, form in f.items():
            put(c, f"{col}{row}", form, F_CALC, D1 if row < 6 else NUM, FILL_KEY if row == 5 else None)
    for row, t in ((2, "DSO (days)"), (3, "DIO (days)"), (4, "DPO (days)"), (5, "Cash conversion cycle (days)"), (6, "Operating working capital")):
        put(c, f"A{row}", t, F_B)
    a, b = "B", chr(65 + len(Y))
    put(c, "A8", "Change in working capital, first to last year", F_B)
    put(c, "B8", f"={b}6-{a}6", F_CALC, NUM, FILL_KEY)
    hdr(c, 10, 1, "Component")
    hdr(c, 10, 2, "From growth")
    hdr(c, 10, 3, "From days")
    rows = [("Receivables", 4, 7, 2, 1), ("Inventory", 5, 8, 3, 1), ("Payables", 6, 8, 4, -1)]
    for i, (t, _, sales, drow, sign) in enumerate(rows):
        rr = 11 + i
        put(c, f"A{rr}", t, F_B)
        sg = "-" if sign < 0 else ""
        put(c, f"B{rr}", f"={sg}(Statements!{b}{sales}-Statements!{a}{sales})*{a}{drow}/365", F_CALC, NUM)
        put(c, f"C{rr}", f"={sg}Statements!{b}{sales}*({b}{drow}-{a}{drow})/365", F_CALC, NUM)
    put(c, "A14", "Total", F_B)
    put(c, "B14", "=SUM(B11:B13)", F_CALC, NUM)
    put(c, "C14", "=SUM(C11:C13)", F_CALC, NUM)
    put(c, "A15", "Growth + days = change", F_B)
    put(c, "B15", "=ABS(B14+C14-B8)<0.001", F_CALC)
    fc = wb.create_sheet("Forecast")
    fc.column_dimensions["A"].width = 34
    put(fc, "A1", "Three-year cash need by scenario (positive = cash absorbed by working capital)", F_T)
    put(fc, "A3", "Revenue growth a year", F_B)
    put(fc, "B3", r["growth_used"], F_IN, "0.0%")
    put(fc, "A4", "Cost of revenue / revenue", F_B)
    put(fc, "B4", f"=Statements!{b}8/Statements!{b}7", F_CALC, "0.0%")
    out = {}
    for k, sc in enumerate(("hold", "best", "peer")):
        col0 = 2 + k * 4
        r0 = 6
        hdr(fc, r0, col0, f"{sc}: DSO")
        hdr(fc, r0, col0 + 1, "DIO")
        hdr(fc, r0, col0 + 2, "DPO")
        d = r["scenarios"][sc]["days"]
        cl = [chr(64 + col0 + i) for i in range(3)]
        for i, key in enumerate(("dso", "dio", "dpo")):
            put(fc, f"{cl[i]}{r0 + 1}", d[key], F_IN, D1)
        for yy in range(1, 4):
            rr = r0 + 2 + yy
            put(fc, f"A{rr}", f"Year +{yy}: working capital / cash need", F_B)
            rev = f"Statements!${b}$7*(1+$B$3)^{yy}"
            put(fc, f"{cl[0]}{rr}", f"={rev}*{cl[0]}${r0 + 1}/365+{rev}*$B$4*({cl[1]}${r0 + 1}-{cl[2]}${r0 + 1})/365", F_CALC, NUM)
            prev = f"Cycle!${b}$6" if yy == 1 else f"{cl[0]}{rr - 1}"
            put(fc, f"{cl[1]}{rr}", f"={cl[0]}{rr}-{prev}", F_CALC, NUM)
        put(fc, f"A{r0 + 6}", "Three-year cash need", F_B)
        put(fc, f"{cl[1]}{r0 + 6}", f"=SUM({cl[1]}{r0 + 3}:{cl[1]}{r0 + 5})", F_CALC, NUM, FILL_KEY)
        out[sc] = f"Forecast!{cl[1]}{r0 + 6}"
    put(fc, "A14", "Scenarios: hold = last year's days; best = each component at its best of the four years; peer = peer-group median.", F_CALC)
    wb.save(ROOT / f"excel/WorkingCapital_{r['ticker'].replace('.', '_').replace('-', '_')}.xlsx")
    return {"ccc_last": f"Cycle!{b}5", "nwc_change": "Cycle!B8", "ok": "Cycle!B15", **out}


def card(r):
    wb = Workbook()
    put(wb.active, "A1", f"{r['name']} ({r['ticker']})", F_T)
    put(wb.active, "A3", r["reason"], F_CALC)
    wb.active.column_dimensions["A"].width = 110
    wb.save(ROOT / f"excel/WorkingCapital_{r['ticker'].replace('.', '_').replace('-', '_')}.xlsx")


if __name__ == "__main__":
    M = json.load(open(ROOT / "outputs/metrics.json"))
    cells = {}
    for r in M["companies"]:
        if r["status"] == "modelled":
            cells[r["ticker"]] = company(r)
        else:
            card(r)
    wb = Workbook()
    ws = wb.active
    ws.title = "Companies"
    cols = ["Ticker", "Name", "Status", "Currency", "DSO", "DIO", "DPO", "CCC", "CCC first year", "Cash need, hold (m)", "Release if best (m)", "Reason"]
    for j, h in enumerate(cols):
        hdr(ws, 1, 1 + j, h)
    for i, r in enumerate(M["companies"]):
        n = 2 + i
        put(ws, f"A{n}", r["ticker"], F_CALC)
        put(ws, f"B{n}", r["name"], F_CALC)
        put(ws, f"C{n}", r["status"], F_CALC)
        if r["status"] != "modelled":
            put(ws, f"L{n}", r["reason"], F_CALC)
            continue
        l = r["years"][-1]
        put(ws, f"D{n}", r["currency"], F_CALC)
        for col, k in zip("EFG", ("dso", "dio", "dpo")):
            put(ws, f"{col}{n}", l[k], F_IN, D1)
        put(ws, f"H{n}", f"=E{n}+F{n}-G{n}", F_CALC, D1)
        put(ws, f"I{n}", r["years"][0]["ccc"], F_IN, D1)
        put(ws, f"J{n}", r["scenarios"]["hold"]["cash_need_total"] / SC, F_IN, NUM)
        put(ws, f"K{n}", r["release_vs_hold"]["best"] / SC, F_IN, NUM)
    e = 1 + len(M["companies"])
    put(ws, f"A{e + 2}", "Median CCC (days)", F_B)
    put(ws, f"H{e + 2}", f"=MEDIAN(H2:H{e})", F_CALC, D1, FILL_KEY)
    put(ws, f"A{e + 3}", "Companies with a negative CCC", F_B)
    put(ws, f"H{e + 3}", f'=COUNTIF(H2:H{e},"<0")', F_CALC, "0", FILL_KEY)
    wb.save(ROOT / "excel/WorkingCapital_Database.xlsx")
    cells["_db"] = {"median_ccc": f"H{e + 2}", "neg": f"H{e + 3}"}
    json.dump(cells, open(ROOT / "outputs/excel_cells.json", "w"), indent=1)
    print(len(M["companies"]) + 1, "workbooks")
