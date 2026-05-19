"""
Load Utah State Parks visitation XLSX files (FY18-FY24) and produce a clean long-format CSV.
"""
from pathlib import Path
import openpyxl
import pandas as pd

HERE = Path(__file__).parent
ROOT = HERE.parent
RAW = ROOT / "data" / "raw" / "state_parks_xlsx"
OUT = ROOT / "data" / "clean" / "utah_state_parks_annual.csv"

records = []
for fy_int in range(18, 25):  # FY18 through FY24
    fname = RAW / f"FY{fy_int}.xlsx"
    if not fname.exists():
        print(f"Missing: {fname}")
        continue
    wb = openpyxl.load_workbook(fname, data_only=True)
    ws = wb.active  # only one real data sheet per file
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    n_cols = len(header)
    # Total column is the last column
    for row in rows[1:]:
        if row[0] is None:
            continue
        park = str(row[0]).strip()
        # Skip obvious total/comment rows
        if park.lower() in ("totals", "total", "grand total", ""):
            continue
        total = row[-1]
        if total is None:
            continue
        try:
            total = int(round(float(total)))
        except (TypeError, ValueError):
            continue
        records.append({
            "park": park,
            "fy": f"FY20{fy_int}",
            "fy_end_year": 2000 + fy_int,
            "annual_visits": total
        })

df = pd.DataFrame(records)
df.to_csv(OUT, index=False)
print(f"Wrote {OUT}")
print(f"Rows: {len(df)}  Parks: {df['park'].nunique()}  Years: {df['fy'].nunique()}")
print("\nSample:")
print(df.head(10).to_string(index=False))
print("\nTotal visits by FY:")
print(df.groupby("fy")["annual_visits"].sum().to_string())
