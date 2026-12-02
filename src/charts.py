"""Charts (PNG + HTML) and dashboard.html."""
import json
from pathlib import Path

import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
CH = ROOT / "outputs/charts"


def lay(fig, t, h=600, w=1150):
    fig.update_layout(title=dict(text=t, x=0.02, font=dict(size=19, color="#1F2430")), height=h, width=w, paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(family="Calibri, Arial", color="#5B6475", size=13), margin=dict(l=80, r=40, t=100, b=60),
                      legend=dict(orientation="h", y=1.07))
    fig.update_xaxes(gridcolor="#E3E7EE")
    fig.update_yaxes(gridcolor="#E3E7EE")
    return fig


def save(fig, n):
    CH.mkdir(parents=True, exist_ok=True)
    fig.write_html(CH / f"{n}.html", include_plotlyjs="cdn")
    fig.write_image(CH / f"{n}.png", scale=2)


def run():
    M = json.load(open(ROOT / "outputs/metrics.json"))
    mod = [r for r in M["companies"] if r["status"] == "modelled"]
    f = next(r for r in mod if r["ticker"] == M["summary"]["featured"])
    Y = f["years"]
    fig = go.Figure()
    x = [y["date"][:4] for y in Y]
    fig.add_trace(go.Bar(x=x, y=[y["dso"] for y in Y], name="DSO (receivables)", marker_color="#2E86AB"))
    fig.add_trace(go.Bar(x=x, y=[y["dio"] for y in Y], name="DIO (inventory)", marker_color="#C9A227"))
    fig.add_trace(go.Bar(x=x, y=[-y["dpo"] for y in Y], name="DPO (payables, financing)", marker_color="#1E7F5C"))
    fig.add_trace(go.Scatter(x=x, y=[y["ccc"] for y in Y], name="Cash conversion cycle", mode="lines+markers+text",
                             text=[f"{y['ccc']:.0f}" for y in Y], textposition="top center", line=dict(color="#1E2761", width=3)))
    fig.update_layout(barmode="relative")
    lay(fig, f"{f['name']}: cash conversion cycle in days (fiscal years)")
    fig.update_yaxes(title="days")
    save(fig, "featured_ccc")
    fig = go.Figure()
    for k, c in (("hold", "#1E2761"), ("best", "#1E7F5C"), ("peer", "#C9A227")):
        s = f["scenarios"][k]
        fig.add_trace(go.Bar(x=[f"Year +{r['year']}" for r in s["rows"]], y=[r["cash_need"] / 1e9 for r in s["rows"]],
                             name=f"{k} (CCC {s['ccc']:.0f} days): {s['cash_need_total'] / 1e9:+.1f}bn", marker_color=c))
    lay(fig, f"{f['name']}: cash absorbed by working capital over the next three years ({f['currency']} bn, growth {f['growth_used']:.0%} a year)", h=540)
    save(fig, "featured_forecast")
    srt = sorted(mod, key=lambda r: r["years"][-1]["ccc"])
    fig = go.Figure()
    for k, c, s in (("dso", "#2E86AB", 1), ("dio", "#C9A227", 1), ("dpo", "#1E7F5C", -1)):
        fig.add_trace(go.Bar(y=[r["ticker"] for r in srt], x=[s * r["years"][-1][k] for r in srt], orientation="h",
                             name={"dso": "DSO", "dio": "DIO", "dpo": "minus DPO"}[k], marker_color=c))
    fig.add_trace(go.Scatter(y=[r["ticker"] for r in srt], x=[r["years"][-1]["ccc"] for r in srt], mode="markers", name="CCC",
                             marker=dict(color="#B3412E", size=8, symbol="diamond")))
    fig.update_layout(barmode="relative")
    lay(fig, f"Cash conversion cycle, latest fiscal year ({len(mod)} companies, days)", h=1300, w=1100)
    fig.update_yaxes(tickfont=dict(size=10))
    fig.update_layout(margin=dict(t=140), legend=dict(y=1.04))
    save(fig, "ccc_universe")
    cap = lambda v: max(min(v, 400), 0)
    fig = go.Figure(go.Scatter3d(x=[cap(r["years"][-1]["dso"]) for r in mod], y=[cap(r["years"][-1]["dio"]) for r in mod],
                                 z=[cap(r["years"][-1]["dpo"]) for r in mod], mode="markers+text", text=[r["ticker"] for r in mod], textfont=dict(size=9),
                                 marker=dict(size=6, color=[max(min(r["years"][-1]["ccc"], 200), -100) for r in mod],
                                             colorscale=[[0, "#1E7F5C"], [0.33, "#F4F4F4"], [1, "#B3412E"]], colorbar=dict(title="CCC days"))))
    lay(fig, "Where cash gets trapped: receivables days, inventory days and payables days (capped at 400)", h=780)
    fig.update_layout(scene=dict(xaxis_title="DSO", yaxis_title="DIO", zaxis_title="DPO", camera=dict(eye=dict(x=1.6, y=-1.6, z=0.9))))
    save(fig, "days_3d")
    data = {"rows": [{"t": r["ticker"], "n": r["name"], "cur": r["currency"], "years": r["years"], "g": r["growth_used"],
                      "cr": r["cogs_ratio"], "sc": {k: v["days"] for k, v in r["scenarios"].items()}} for r in mod],
            "featured": M["summary"]["featured"]}
    html = (ROOT / "src/dashboard_template.html").read_text(encoding="utf-8")
    (ROOT / "dashboard.html").write_text(html.replace("__DATA__", json.dumps(data)), encoding="utf-8")
    print("charts + dashboard")


if __name__ == "__main__":
    run()
