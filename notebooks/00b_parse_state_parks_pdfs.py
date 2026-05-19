"""
Parse Utah State Parks visitation PDFs (FY10-FY17) to extract annual totals.

The older reports (calendar year 2010-2013) and newer reports (FY14-FY17 fiscal)
all use a consistent layout: park name + 12 monthly columns + YTD total.

We extract the YTD total (last numeric column on each park's row) and append to
the existing utah_state_parks_annual.csv (which already has FY18-FY24 from XLSX).
"""
from pathlib import Path
import re
import subprocess
import pandas as pd

HERE = Path(__file__).parent
ROOT = HERE.parent
PDF_DIR = ROOT / "data" / "raw" / "state_parks_pdf"
EXISTING = ROOT / "data" / "clean" / "utah_state_parks_annual.csv"

# (filename, label_year, is_calendar_year)
PDFS = [
    ("FY10.pdf", 2010, True),
    ("FY11.pdf", 2011, True),
    ("FY12.pdf", 2012, True),
    ("FY13.pdf", 2013, True),
    ("FY14.pdf", 2014, False),
    ("FY15.pdf", 2015, False),
    ("FY16.pdf", 2016, False),
    ("FY17.pdf", 2017, False),
]


def extract_park_rows(pdf_path: Path):
    """Run pdftotext -layout and return list of (park_name, ytd_total) tuples."""
    result = subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), "-"],
        capture_output=True, text=True, check=True
    )
    out = []
    for line in result.stdout.splitlines():
        line = line.rstrip()
        if not line.strip():
            continue
        # A park row looks like: <name with letters/spaces><12 monthly numbers><YTD>
        # We need >= 6 numeric tokens (allow for dashes or zeros) and a name with letters
        # Split on 2+ whitespace to get columns
        cols = re.split(r"\s{2,}", line.strip())
        if len(cols) < 6:
            continue
        # The first col is the park name; the rest should be numeric (or "-")
        name = cols[0].strip()
        if not re.search(r"[A-Za-z]", name):
            continue
        # Skip header / totals rows
        if any(kw in name.lower() for kw in ["park ", "year", "fy ", "total", "ytd", "month", "fiscal", "division", "state parks 20"]):
            # filter to true park rows; "Park" is the header label
            if name.lower() in ("park", "park name"):
                continue
        # Convert numeric cols
        nums = []
        for c in cols[1:]:
            c = c.strip().replace(",", "")
            if c in ("-", "—", "") or c.lower() == "n/a":
                nums.append(0)
            else:
                try:
                    nums.append(int(float(c)))
                except ValueError:
                    # The "% Change" column on older reports gives floats / negatives
                    try:
                        nums.append(int(float(c.rstrip("%"))))
                    except ValueError:
                        nums.append(None)
        # Need at least 12 monthly numeric columns; ytd is one of the last few
        valid = [n for n in nums if n is not None]
        if len(valid) < 6:
            continue
        # For the older calendar-year PDFs (2010-2012), columns are
        # 12 months + Total + Prior Total + % change → the YTD we want is the 13th numeric col
        # For the newer fiscal-year PDFs (2013-2017), 12 months + YTD → last numeric col
        # Heuristic: the YTD total is the largest of the last 3 numeric values
        # that isn't a percent-change-looking number (small)
        last_three = valid[-3:]
        # Pick the max if it's clearly larger than the others (indicates total)
        ytd = max(valid[-3:]) if all(abs(x) < max(valid[-3:]) * 5 for x in valid[-3:]) else valid[-1]
        # Final sanity check: total should be larger than any single month
        first_twelve = valid[:12] if len(valid) >= 12 else valid
        if ytd < max(first_twelve) * 0.8:
            # ytd looked weird; default to last numeric col
            ytd = valid[-1]
        if ytd < 100:  # implausible for a state park
            continue
        out.append((name, ytd))
    return out


def canonicalize(name):
    """Normalize park names so they merge across years."""
    n = name.strip()
    # Strip trailing punctuation and common variants
    n = re.sub(r"\s+", " ", n)
    n = n.replace(" State Park Museum", " State Park")
    n = n.replace(" Reservoir", " State Park")
    n = n.replace(" State Marina", " State Park")
    n = n.replace(" Salt Lake City", "")
    if not n.lower().endswith("state park"):
        # leave museum-only names alone if they're already canonical
        pass
    # Common synonyms
    synonyms = {
        "Anasazi Indian Village State Park": "Anasazi Indian Village State Park Museum",
        "Antelope Island State Park": "Antelope Island State Park",
        "Bear Lake State Park": "Bear Lake State Park",
        "Camp Floyd - Stage Coach Inn": "Camp Floyd - Stage Coach Inn State Park",
        "Camp Floyd - Stage Coach Inn State Park": "Camp Floyd - Stage Coach Inn State Park",
        "Coral Pink Sand Dunes State Park": "Coral Pink Sand Dunes State Park",
        "Coral Pink Sand Dunes State": "Coral Pink Sand Dunes State Park",
        "Edge Of The Cedars State Park": "Edge Of The Cedars State Park",
        "Escalante Petrified Forest State": "Escalante Petrified Forest State Park",
        "Frontier Homestead State Park Museum": "Frontier Homestead State Park",
        "Goblin Valley State Park": "Goblin Valley State Park",
        "Goosenecks State Park": "Goosenecks State Park",
        "Great Salt Lake State Park": "Great Salt Lake State Park",
        "Green River State Park": "Green River State Park",
        "Gunlock": "Gunlock State Park",
        "Gunlock State Park": "Gunlock State Park",
        "Hyrum State Park": "Hyrum State Park",
        "Huntington State Park": "Huntington State Park",
        "Jordan River OHV Park": "Jordan River OHV Park",
        "Jordanelle State Park": "Jordanelle State Park",
        "Kodachrome Basin State Park": "Kodachrome Basin State Park",
        "Millsite State Park": "Millsite State Park",
        "Otter Creek State Park": "Otter Creek State Park",
        "Palisade State Park": "Palisade State Park",
        "Piute": "Piute State Park",
        "Piute State Park": "Piute State Park",
        "Quail Creek State Park": "Quail Creek State Park",
        "Red Fleet State Park": "Red Fleet State Park",
        "Rockport State Park": "Rockport State Park",
        "Sand Hollow State Park": "Sand Hollow State Park",
        "Scofield State Park": "Scofield State Park",
        "Snow Canyon State Park": "Snow Canyon State Park",
        "Starvation State Park": "Fred Hayes State Park at Starvation",
        "Steinaker State Park": "Steinaker State Park",
        "Territorial Statehouse State": "Territorial Statehouse State Park",
        "Utah Field House Of Natural": "Utah Field House of Natural History State Park",
        "Utah Lake State Park": "Utah Lake State Park",
        "Wasatch Mountain State Park": "Wasatch Mountain State Park",
        "Willard Bay State Park": "Willard Bay State Park",
        "Yuba State Park": "Yuba State Park",
        "Dead Horse Point State Park": "Dead Horse Point State Park",
        "Deer Creek State Park": "Deer Creek State Park",
        "East Canyon State Park": "East Canyon State Park",
        "Fremont Indian State Park": "Fremont Indian State Park",
    }
    return synonyms.get(n, n)


records = []
for fname, year, is_cal in PDFS:
    path = PDF_DIR / fname
    if not path.exists():
        print(f"  Missing: {fname}")
        continue
    rows = extract_park_rows(path)
    print(f"{fname}: {len(rows)} park rows extracted")
    for park, ytd in rows:
        canonical = canonicalize(park)
        records.append({
            "park": canonical,
            "fy": f"FY{year}" if not is_cal else f"CY{year}",
            "fy_end_year": year,
            "annual_visits": ytd,
        })

pdf_df = pd.DataFrame(records)
print(f"\nParsed {len(pdf_df)} total records, {pdf_df['park'].nunique()} unique parks")

# Append to existing FY18-FY24 from XLSX
existing = pd.read_csv(EXISTING)
combined = pd.concat([pdf_df, existing], ignore_index=True)
combined = combined.drop_duplicates(subset=["park", "fy_end_year"])
combined.to_csv(EXISTING, index=False)
print(f"Combined CSV: {len(combined)} rows, year range {combined['fy_end_year'].min()}-{combined['fy_end_year'].max()}")
print("\nTotal visits by year:")
print(combined.groupby("fy_end_year")["annual_visits"].sum().to_string())
