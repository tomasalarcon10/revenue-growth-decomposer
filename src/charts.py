"""Plotly waterfalls and charts (PNG + HTML) and dashboard.html."""
import csv
import json
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
CH = ROOT / "outputs/charts"
SHORT = {"new_customers": "New<br>customers", "churned_customers": "Churned<br>customers", "price": "Price", "volume": "Volume",
         "mix": "Mix", "new_products": "New<br>products", "discontinued_products": "Discontinued<br>products",
         "returns": "Returns", "unidentified": "Unidentified<br>customers"}


def lay(fig, t, h=620, w=1200):
    fig.update_layout(title=dict(text=t, x=0.02, font=dict(size=19, color="#1F2430")), height=h, width=w, paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(family="Calibri, Arial", color="#5B6475", size=13), margin=dict(l=80, r=40, t=100, b=80),
                      showlegend=False)
    fig.update_yaxes(gridcolor="#E3E7EE")
    return fig


def save(fig, n):
    CH.mkdir(parents=True, exist_ok=True)
    fig.write_html(CH / f"{n}.html", include_plotlyjs="cdn")
    fig.write_image(CH / f"{n}.png", scale=2)


def wf(b, steps):
    x = ["Revenue<br>Dec09-Nov10"] + [SHORT[k] for k in steps] + ["Revenue<br>Dec10-Nov11"]
    y = [b["revenue_p1"] / 1e6] + [b["steps"][k] / 1e6 for k in steps] + [b["revenue_p2"] / 1e6]
    return go.Waterfall(x=x, y=y, measure=["absolute"] + ["relative"] * len(steps) + ["total"],
                        text=[f"{v:+.2f}" if 0 < i <= len(steps) else f"{v:.2f}" for i, v in enumerate(y)], textposition="outside",
                        increasing=dict(marker=dict(color="#1E7F5C")), decreasing=dict(marker=dict(color="#B3412E")),
                        totals=dict(marker=dict(color="#1E2761")), connector=dict(line=dict(color="#9AA3B2")))


def run():
    M = json.load(open(ROOT / "outputs/metrics.json"))
    S, st = M["segments"], M["steps"]
    a = S["All"]
    fig = go.Figure(wf(a, st))
    lay(fig, f"Where a year of revenue growth came from (£m): {a['change'] / 1e6:+.2f}m, {a['change'] / a['revenue_p1']:+.1%}")
    fig.update_yaxes(title="£ million", range=[min(a['revenue_p1'], a['revenue_p2']) / 1e6 * 0.6, max(a['revenue_p1'], a['revenue_p2']) / 1e6 * 1.25])
    save(fig, "growth_waterfall")
    f2 = make_subplots(rows=1, cols=2, subplot_titles=[f"United Kingdom ({S['United Kingdom']['change'] / S['United Kingdom']['revenue_p1']:+.1%})",
                                                       f"International ({S['International']['change'] / S['International']['revenue_p1']:+.1%})"])
    for i, k in enumerate(("United Kingdom", "International")):
        f2.add_trace(wf(S[k], st), 1, i + 1)
    lay(f2, "Growth bridge by market (£m)", h=600, w=1500)
    f2.update_xaxes(tickfont=dict(size=10))
    save(f2, "growth_waterfall_by_market")
    mo = M["monthly_same_month_last_year"]
    f3 = go.Figure()
    cols = ["#2E86AB", "#B3412E", "#C9A227", "#1E2761", "#8E5572", "#1E7F5C", "#9AA3B2", "#5B6475", "#E07A5F"]
    for k, c in zip(st, cols):
        f3.add_trace(go.Bar(x=[m["month"] for m in mo], y=[m[k] / 1e3 for m in mo], name=M["labels"][k], marker_color=c))
    f3.add_trace(go.Scatter(x=[m["month"] for m in mo], y=[m["change"] / 1e3 for m in mo], name="Total change", mode="lines+markers",
                            line=dict(color="#1F2430", width=3)))
    lay(f3, "Each month vs the same month a year earlier: growth by driver (£k)")
    f3.update_layout(barmode="relative", showlegend=True, legend=dict(orientation="h", y=-0.15))
    save(f3, "monthly_drivers")
    rows = list(csv.DictReader(open(ROOT / "data/retained_products_All.csv")))
    pts = []
    for r in rows:
        q1, q2, v1, v2 = (float(r[k]) for k in ("q1", "q2", "v1", "v2"))
        if q1 > 0 and q2 > 0 and v1 + v2 > 2000:
            pts.append((v2 / q2 / (v1 / q1) - 1, q2 / q1 - 1, (v2 - v1) / 1e3, r["sku"]))
    cap = lambda v, lo, hi: max(lo, min(hi, v))
    f4 = go.Figure(go.Scatter3d(x=[cap(p[0] * 100, -60, 100) for p in pts], y=[cap(p[1] * 100, -100, 300) for p in pts],
                                z=[cap(p[2], -40, 40) for p in pts], mode="markers", text=[p[3] for p in pts],
                                marker=dict(size=3, color=[cap(p[2], -20, 20) for p in pts], colorscale=[[0, "#B3412E"], [0.5, "#F4F4F4"], [1, "#1E7F5C"]],
                                            colorbar=dict(title="£k change"))))
    lay(f4, f"Products bought by retained customers in both years ({len(pts)} with £2k+ sales): price vs units vs revenue change", h=780)
    f4.update_layout(scene=dict(xaxis_title="Price change %", yaxis_title="Units change %", zaxis_title="Revenue change £k",
                                camera=dict(eye=dict(x=1.6, y=-1.6, z=0.9))))
    save(f4, "products_3d")
    prods = {k: [[r["sku"], float(r["q1"]), float(r["q2"]), float(r["v1"]), float(r["v2"])] for r in
                 csv.DictReader(open(ROOT / f"data/retained_products_{k.replace(' ', '_')}.csv"))] for k in S}
    data = {"seg": {k: {kk: v[kk] for kk in ("revenue_p1", "revenue_p2", "change", "steps", "stats")} for k, v in S.items()},
            "prods": prods, "steps": st, "labels": M["labels"]}
    html = (ROOT / "src/dashboard_template.html").read_text(encoding="utf-8")
    (ROOT / "dashboard.html").write_text(html.replace("__DATA__", json.dumps(data, separators=(",", ":"))), encoding="utf-8")
    print("charts + dashboard")


if __name__ == "__main__":
    run()
