"""Revenue growth bridge in Excel, live formulas: excel/RevenueBridge_<segment>.xlsx
- Products  every product bought by retained customers: units and revenue in each period (blue); prices, the price
            effect and the period-1-price value of period-2 units (formulas)
- Bridge    new and churned customers, returns and unidentified sales (blue, from the transactions) plus price,
            volume, mix, new and discontinued products (formulas); the steps add up to the revenue change
Blue = inputs, black = formulas, yellow = key outputs.
"""
import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
A = "Arial"
F_IN, F_CALC = Font(name=A, color="0000FF", size=10), Font(name=A, color="000000", size=10)
F_B, F_T, F_H = Font(name=A, bold=True, size=10), Font(name=A, bold=True, size=14), Font(name=A, bold=True, size=10, color="FFFFFF")
FILL_H, FILL_KEY = PatternFill("solid", fgColor="1E2761"), PatternFill("solid", fgColor="FFF2CC")
GBP = '"£"#,##0;-"£"#,##0'


def put(ws, ref, v, font=F_IN, fmt=None, fill=None):
    c = ws[ref]
    c.value, c.font = v, font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill


def build(seg, b, labels):
    rows = list(csv.DictReader(open(ROOT / f"data/retained_products_{seg.replace(' ', '_')}.csv")))
    wb = Workbook()
    p = wb.active
    p.title = "Products"
    cols = ["StockCode", "Units P1", "Units P2", "Revenue P1", "Revenue P2", "In both", "Price P1", "Price P2",
            "Price effect", "P2 units at P1 price"]
    for j, h in enumerate(cols):
        c = p.cell(1, 1 + j, h)
        c.font, c.fill = F_H, FILL_H
        p.column_dimensions[chr(65 + j)].width = 14
    for i, r in enumerate(rows):
        n = 2 + i
        put(p, f"A{n}", r["sku"])
        for col, k in zip("BCDE", ("q1", "q2", "v1", "v2")):
            put(p, f"{col}{n}", float(r[k]), F_IN, "#,##0.00")
        put(p, f"F{n}", f"=AND(B{n}>0,C{n}>0)", F_CALC)
        put(p, f"G{n}", f'=IF(F{n},D{n}/B{n},"")', F_CALC, "0.000")
        put(p, f"H{n}", f'=IF(F{n},E{n}/C{n},"")', F_CALC, "0.000")
        put(p, f"I{n}", f"=IF(F{n},(H{n}-G{n})*C{n},0)", F_CALC, GBP)
        put(p, f"J{n}", f"=IF(F{n},G{n}*C{n},0)", F_CALC, GBP)
    e = 1 + len(rows)
    w = wb.create_sheet("Bridge")
    w.column_dimensions["A"].width, w.column_dimensions["B"].width = 46, 16
    put(w, "A1", f"Revenue growth bridge, {seg}: Dec 2009-Nov 2010 to Dec 2010-Nov 2011", F_T)
    st, s = b["stats"], b["steps"]
    inputs = [(3, "Revenue, period 1", b["revenue_p1"]), (4, "Revenue, period 2", b["revenue_p2"]),
              (6, labels["new_customers"], s["new_customers"]), (7, labels["churned_customers"], s["churned_customers"])]
    for r, t, v in inputs:
        put(w, f"A{r}", t, F_B)
        put(w, f"B{r}", v, F_IN, GBP)
    P = "Products!"
    both = f"{P}F2:F{e}"
    put(w, "A9", "Retained customers: units of shared products, P1", F_B)
    put(w, "B9", f"=SUMIF({both},TRUE,{P}B2:B{e})", F_CALC, "#,##0")
    put(w, "A10", "Retained customers: units of shared products, P2", F_B)
    put(w, "B10", f"=SUMIF({both},TRUE,{P}C2:C{e})", F_CALC, "#,##0")
    put(w, "A11", "Average P1 price of shared products", F_B)
    put(w, "B11", f"=SUMIF({both},TRUE,{P}D2:D{e})/B9", F_CALC, "0.0000")
    form = [(13, "price", f"=SUM({P}I2:I{e})"), (14, "volume", "=(B10-B9)*B11"), (15, "mix", f"=SUM({P}J2:J{e})-B11*B10"),
            (16, "new_products", f"=SUMIFS({P}E2:E{e},{both},FALSE,{P}C2:C{e},\">0\")"),
            (17, "discontinued_products", f"=-SUMIFS({P}D2:D{e},{both},FALSE,{P}B2:B{e},\">0\")")]
    for r, k, f in form:
        put(w, f"A{r}", labels[k], F_B)
        put(w, f"B{r}", f, F_CALC, GBP, FILL_KEY)
    for r, k in ((18, "returns"), (19, "unidentified")):
        put(w, f"A{r}", labels[k], F_B)
        put(w, f"B{r}", s[k], F_IN, GBP)
    put(w, "A21", "Sum of steps", F_B)
    put(w, "B21", "=B6+B7+SUM(B13:B19)", F_CALC, GBP)
    put(w, "A22", "Revenue change", F_B)
    put(w, "B22", "=B4-B3", F_CALC, GBP, FILL_KEY)
    put(w, "A23", "Steps add up to the change", F_B)
    put(w, "B23", "=ABS(B21-B22)<0.01", F_CALC)
    for r, t, v in ((25, "Customers P1 / P2", f"{st['customers_p1']} / {st['customers_p2']}"),
                    (26, "Retained / new / churned", f"{st['retained']} / {st['new']} / {st['churned']}")):
        put(w, f"A{r}", t, F_B)
        put(w, f"B{r}", v, F_CALC)
    ch = BarChart()
    ch.title = "Growth by driver (£)"
    ch.add_data(Reference(w, min_col=2, min_row=13, max_row=19), titles_from_data=False)
    ch.set_categories(Reference(w, min_col=1, min_row=13, max_row=19))
    ch.legend, ch.height, ch.width = None, 8, 18
    w.add_chart(ch, "D3")
    wb.move_sheet("Bridge", offset=-1)
    wb.active = 0
    name = f"RevenueBridge_{seg.replace(' ', '_')}.xlsx"
    wb.save(ROOT / "excel" / name)
    return name, {k: f"B{r}" for r, k, _ in form} | {"change": "B22", "ok": "B23"}


if __name__ == "__main__":
    M = json.load(open(ROOT / "outputs/metrics.json"))
    cells = {}
    for seg, b in M["segments"].items():
        name, refs = build(seg, b, M["labels"])
        cells[seg] = {"file": name, **refs}
    json.dump(cells, open(ROOT / "outputs/excel_cells.json", "w"), indent=1)
    print("workbooks", list(cells))
