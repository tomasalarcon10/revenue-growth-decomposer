"""Excel vs Python on the recalculated bridge workbooks."""
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
M = json.load(open(ROOT / "outputs/metrics.json"))
cells = json.load(open(ROOT / "outputs/excel_cells.json"))
n = bad = 0
worst = 0.0
for seg, c in cells.items():
    ws = load_workbook(ROOT / "excel" / c["file"], data_only=True)["Bridge"]
    b = M["segments"][seg]
    for k, ref in c.items():
        if k == "file":
            continue
        n += 1
        xl = ws[ref].value
        py = True if k == "ok" else b["change"] if k == "change" else b["steps"][k]
        if k == "ok":
            ok = xl is True
        else:
            gap = abs(xl - py) / max(1.0, abs(py))
            worst = max(worst, gap)
            ok = gap < 1e-9
        if not ok:
            bad += 1
            print("MISMATCH", seg, k, xl, py)
print(f"checked {n} values, mismatches {bad}, worst gap {worst:.1e}")
sys.exit(1 if bad else 0)
