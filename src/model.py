"""Working capital: how much cash will each company need, and where does it get trapped? (writes outputs/metrics.json)

Data: Yahoo Finance annual statements (receivables, inventory, payables, revenue, cost of revenue) for my 85
companies, the last four fiscal years, downloaded with data/raw/bajar_balances.ps1.
- Cash conversion cycle: DSO = receivables / revenue x 365, DIO = inventory / cost of revenue x 365,
  DPO = payables / cost of revenue x 365, CCC = DSO + DIO - DPO (year-end balances).
- Where the cash went: operating working capital (receivables + inventory - payables) changed between the first and
  last year; each component's change splits exactly into growth (more sales at the old days) and days (collecting,
  holding or paying faster or slower on the new sales).
- Forecast, three years: revenue grows at the company's recent growth rate (capped at -10% to +25%), cost of revenue
  stays at its last share of revenue, and the days follow a scenario: hold (last year's days), best (each
  component at its best level of the four years) or peer (the median days of the company's peer group). Cash need
  = the increase in working capital each year.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIB = ROOT.parent
YEARS_FWD = 3
FEATURED = "NVDA"
FIELDS = {"AccountsReceivable": "ar", "Inventory": "inv", "AccountsPayable": "ap", "TotalRevenue": "rev",
          "CostOfRevenue": "cogs"}


def read(t):
    f = ROOT / "data/raw/balances" / f"{t}.json"
    res = json.load(open(f))["timeseries"]["result"]
    out, cur = {}, None
    for x in res:
        typ = x["meta"]["type"][0]
        k = FIELDS.get(typ.replace("annual", ""))
        if not k:
            continue
        for v in x.get(typ, []) or []:
            if v:
                out.setdefault(v["asOfDate"], {})[k] = v["reportedValue"]["raw"]
                cur = v.get("currencyCode", cur)
    return out, cur


def days(y):
    return {"dso": y["ar"] / y["rev"] * 365, "dio": y["inv"] / y["cogs"] * 365, "dpo": y["ap"] / y["cogs"] * 365}


def nwc(y):
    return y["ar"] + y["inv"] - y["ap"]


def forecast(last, g, cogs_ratio, d):
    """Working capital and cash need for YEARS_FWD years at growth g and target days d."""
    rows, prev, rev = [], nwc(last), last["rev"]
    for k in range(1, YEARS_FWD + 1):
        rev *= 1 + g
        cogs = rev * cogs_ratio
        w = rev * d["dso"] / 365 + cogs * d["dio"] / 365 - cogs * d["dpo"] / 365
        rows.append({"year": k, "revenue": rev, "nwc": w, "cash_need": w - prev})
        prev = w
    return rows


def run():
    dc = json.load(open(SIB / "debt-capacity/outputs/metrics.json"))["companies"]
    out = []
    for c in dc:
        base = {k: c[k] for k in ("ticker", "name", "country", "peer_group")}
        if c["status"] != "modelled" and "statements" not in c["reason"]:
            out.append({**base, "status": "excluded", "reason": "Bank or insurer: receivables, inventory and payables "
                        "are not an operating cash cycle for a lender."})
            continue
        data, cur = read(c["ticker"])
        yrs = sorted(y for y, v in data.items() if all(k in v and v[k] for k in ("ar", "rev", "cogs")) and "ap" in v)
        if len(yrs) < 2:
            out.append({**base, "status": "excluded", "reason": "Fewer than two years with receivables, payables, "
                        "revenue and cost of revenue in the source data."})
            continue
        Y = []
        for y in yrs:
            v = {**data[y]}
            v["inv_reported"] = "inv" in v
            v.setdefault("inv", 0.0)
            Y.append({"date": y, **v, **days(v), "nwc": nwc(v)})
        for y in Y:
            y["ccc"] = y["dso"] + y["dio"] - y["dpo"]
        f, l = Y[0], Y[-1]
        n = len(Y) - 1
        bridge = {}
        for comp, bal, sales, dd in (("receivables", "ar", "rev", "dso"), ("inventory", "inv", "cogs", "dio"),
                                     ("payables", "ap", "cogs", "dpo")):
            sign = -1 if comp == "payables" else 1
            bridge[comp] = {"growth": sign * (l[sales] - f[sales]) * f[dd] / 365,
                            "days": sign * l[sales] * (l[dd] - f[dd]) / 365}
        g = (l["rev"] / f["rev"]) ** (1 / n) - 1
        gc = min(max(g, -0.10), 0.25)
        out.append({**base, "status": "modelled", "currency": cur, "fx_per_usd": c.get("fx_per_usd"), "years": Y,
                    "growth": g, "growth_used": gc, "cogs_ratio": l["cogs"] / l["rev"], "bridge": bridge,
                    "nwc_change": l["nwc"] - f["nwc"], "nwc_to_revenue": l["nwc"] / l["rev"],
                    "inventory_reported": all(y["inv_reported"] for y in Y),
                    "trap": max(("receivables", "inventory"), key=lambda k: {"receivables": l["dso"], "inventory": l["dio"]}[k])})
    mod = [r for r in out if r["status"] == "modelled"]
    peers = {}
    for r in mod:
        peers.setdefault(r["peer_group"], []).append(r["years"][-1])
    for r in mod:
        l = r["years"][-1]
        P = peers[r["peer_group"]]
        sc = {"hold": {k: l[k] for k in ("dso", "dio", "dpo")},
              "best": {"dso": min(y["dso"] for y in r["years"]), "dio": min(y["dio"] for y in r["years"]),
                       "dpo": max(y["dpo"] for y in r["years"])},
              "peer": {k: statistics.median(p[k] for p in P) for k in ("dso", "dio", "dpo")}}
        r["peers_n"] = len(P)
        r["scenarios"] = {k: {"days": d, "rows": forecast(l, r["growth_used"], r["cogs_ratio"], d)} for k, d in sc.items()}
        for k, s in r["scenarios"].items():
            s["cash_need_total"] = sum(x["cash_need"] for x in s["rows"])
            s["ccc"] = s["days"]["dso"] + s["days"]["dio"] - s["days"]["dpo"]
        r["release_vs_hold"] = {k: r["scenarios"]["hold"]["cash_need_total"] - r["scenarios"][k]["cash_need_total"]
                                for k in ("best", "peer")}
    usd = lambda r, v: v / r["fx_per_usd"] / 1e9 if r.get("fx_per_usd") else None
    summary = {"companies": len(out), "modelled": len(mod), "excluded": len(out) - len(mod), "featured": FEATURED,
               "median_ccc": statistics.median(r["years"][-1]["ccc"] for r in mod),
               "negative_ccc": [r["ticker"] for r in mod if r["years"][-1]["ccc"] < 0],
               "ccc_worsened": sum(r["years"][-1]["ccc"] > r["years"][0]["ccc"] for r in mod),
               "hold_cash_need_usd_bn": sum(usd(r, r["scenarios"]["hold"]["cash_need_total"]) for r in mod),
               "best_release_usd_bn": sum(usd(r, r["release_vs_hold"]["best"]) for r in mod),
               "trap_counts": {k: sum(r["trap"] == k for r in mod) for k in ("receivables", "inventory")},
               "days_driven_nwc_usd_bn": sum(usd(r, sum(b["days"] for b in r["bridge"].values())) for r in mod),
               "growth_driven_nwc_usd_bn": sum(usd(r, sum(b["growth"] for b in r["bridge"].values())) for r in mod)}
    M = {"years_forward": YEARS_FWD, "summary": summary, "companies": out}
    json.dump(M, open(ROOT / "outputs/metrics.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    run()
