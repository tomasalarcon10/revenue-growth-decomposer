"""Revenue growth decomposer: where did a year of revenue growth come from? (writes outputs/metrics.json)

Data: UCI Online Retail II (a UK online retailer). Period 1 = Dec 2009 - Nov 2010, period 2 = Dec 2010 - Nov 2011,
twelve full months each. The change in revenue splits exactly (no residual) into:
- new customers:      period-2 sales to identified customers who did not buy in period 1
- churned customers:  minus period-1 sales to customers who did not come back in period 2
- retained customers, product by product:
    price   = sum over products sold in both periods of (p2 - p1) x q2
    volume  = (total units q2 - total units q1) x average period-1 price      (more or fewer units)
    mix     = sum p1 x q2 - average period-1 price x total units q2           (shift toward dearer or cheaper items)
    new products          = sales of products they did not buy in period 1
    discontinued products = minus sales of products they stopped buying
- returns:            change in the value of returns (credit notes), all customers
- unidentified:       change in sales with no customer ID (mostly one-off buyers)
Prices are average selling prices per product (revenue / units) in each period.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NON_PRODUCT = {"POST", "DOT", "M", "BANK CHARGES", "AMAZONFEE", "ADJUST", "ADJUST2", "CRUK", "D", "C2", "PADS", "S", "B",
               "TEST001", "TEST002"}
P1 = ("2009-12-01", "2010-12-01")
P2 = ("2010-12-01", "2011-12-01")
STEPS = ["new_customers", "churned_customers", "price", "volume", "mix", "new_products", "discontinued_products",
         "returns", "unidentified"]
LABELS = {"new_customers": "New customers", "churned_customers": "Churned customers", "price": "Price",
          "volume": "Volume", "mix": "Mix", "new_products": "New products (retained customers)",
          "discontinued_products": "Discontinued products (retained customers)", "returns": "Returns",
          "unidentified": "Unidentified customers"}


def load():
    df = pd.read_csv(ROOT / "data/raw/online_retail_ii.csv.gz", dtype={"Invoice": str, "StockCode": str})
    df = df.drop_duplicates()
    df = df[~df["StockCode"].str.upper().isin(NON_PRODUCT) & (df["Price"] > 0)].copy()
    df["d"] = pd.to_datetime(df["InvoiceDate"])
    df["per"] = None
    df.loc[(df.d >= P1[0]) & (df.d < P1[1]), "per"] = 1
    df.loc[(df.d >= P2[0]) & (df.d < P2[1]), "per"] = 2
    df = df[df.per.notna()].copy()
    df["value"] = df["Quantity"] * df["Price"]
    df["ret"] = df["Invoice"].str.startswith("C")
    df["sku"] = df["StockCode"].str.upper()
    return df


def bridge(df):
    """Exact decomposition of revenue(2) - revenue(1) for a set of transaction lines."""
    rev = {p: float(df.loc[df.per == p, "value"].sum()) for p in (1, 2)}
    s = df[~df.ret]
    ident = s[s["Customer ID"].notna()]
    c1 = set(ident.loc[ident.per == 1, "Customer ID"])
    c2 = set(ident.loc[ident.per == 2, "Customer ID"])
    ret = c1 & c2
    out = {"new_customers": float(ident[(ident.per == 2) & ~ident["Customer ID"].isin(c1)]["value"].sum()),
           "churned_customers": -float(ident[(ident.per == 1) & ~ident["Customer ID"].isin(c2)]["value"].sum())}
    r = ident[ident["Customer ID"].isin(ret)]
    g = r.groupby(["sku", "per"]).agg(q=("Quantity", "sum"), v=("value", "sum")).unstack("per", fill_value=0)
    q1, q2, v1, v2 = g["q"].get(1, 0), g["q"].get(2, 0), g["v"].get(1, 0), g["v"].get(2, 0)
    both = (q1 > 0) & (q2 > 0)
    p1, p2 = v1[both] / q1[both], v2[both] / q2[both]
    Q1, Q2 = q1[both].sum(), q2[both].sum()
    pbar1 = v1[both].sum() / Q1
    out["price"] = float(((p2 - p1) * q2[both]).sum())
    out["volume"] = float((Q2 - Q1) * pbar1)
    out["mix"] = float((p1 * q2[both]).sum() - pbar1 * Q2)
    out["new_products"] = float(v2[~both & (q2 > 0)].sum())
    out["discontinued_products"] = -float(v1[~both & (q1 > 0)].sum())
    rets = df[df.ret]
    out["returns"] = float(rets.loc[rets.per == 2, "value"].sum() - rets.loc[rets.per == 1, "value"].sum())
    un = s[s["Customer ID"].isna()]
    out["unidentified"] = float(un.loc[un.per == 2, "value"].sum() - un.loc[un.per == 1, "value"].sum())
    stats = {"customers_p1": len(c1), "customers_p2": len(c2), "retained": len(ret), "new": len(c2 - c1),
             "churned": len(c1 - c2), "skus_both": int(both.sum()), "units_p1": float(Q1), "units_p2": float(Q2),
             "avg_price_p1": float(pbar1), "avg_price_p2": float(v2[both].sum() / Q2),
             "retained_revenue_p1": float(r.loc[r.per == 1, "value"].sum()),
             "retained_revenue_p2": float(r.loc[r.per == 2, "value"].sum())}
    return {"revenue_p1": rev[1], "revenue_p2": rev[2], "change": rev[2] - rev[1], "steps": out,
            "residual": rev[2] - rev[1] - sum(out.values()), "stats": stats}


def products(df):
    """Retained-customer product table (for Excel and the dashboard)."""
    s = df[~df.ret & df["Customer ID"].notna()]
    c1 = set(s.loc[s.per == 1, "Customer ID"])
    c2 = set(s.loc[s.per == 2, "Customer ID"])
    r = s[s["Customer ID"].isin(c1 & c2)]
    g = r.groupby(["sku", "per"]).agg(q=("Quantity", "sum"), v=("value", "sum")).unstack("per", fill_value=0)
    g.columns = [f"{a}{b}" for a, b in g.columns]
    return g.reset_index()


def run():
    df = load()
    seg = {"All": df, "United Kingdom": df[df.Country == "United Kingdom"], "International": df[df.Country != "United Kingdom"]}
    out = {k: bridge(v) for k, v in seg.items()}
    monthly = []
    for m in range(12):
        lo1 = pd.Timestamp(P1[0]) + pd.DateOffset(months=m)
        lo2 = pd.Timestamp(P2[0]) + pd.DateOffset(months=m)
        mm = df[((df.d >= lo1) & (df.d < lo1 + pd.DateOffset(months=1))) | ((df.d >= lo2) & (df.d < lo2 + pd.DateOffset(months=1)))]
        b = bridge(mm)
        monthly.append({"month": lo2.strftime("%Y-%m"), **{k: b[k] for k in ("revenue_p1", "revenue_p2", "change")}, **b["steps"]})
    for k, v in seg.items():
        products(v).to_csv(ROOT / f"data/retained_products_{k.replace(' ', '_')}.csv", index=False)
    M = {"periods": {"p1": "Dec 2009 - Nov 2010", "p2": "Dec 2010 - Nov 2011"}, "steps": STEPS, "labels": LABELS,
         "segments": out, "monthly_same_month_last_year": monthly, "rows": int(len(df))}
    json.dump(M, open(ROOT / "outputs/metrics.json", "w"), indent=1)
    a = out["All"]
    print(round(a["revenue_p1"]), round(a["revenue_p2"]), round(a["change"]), a["residual"])
    print({k: round(v) for k, v in a["steps"].items()}, a["stats"])


if __name__ == "__main__":
    run()
