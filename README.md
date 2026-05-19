# Utah Outdoor Recreation, 1979–2024

> How a decade of Mighty 5 marketing, Instagram, and COVID stacked into a visitation surge — until the parks hit a ceiling and permits filled the gap.

**James Lee** · [LinkedIn](https://www.linkedin.com/in/jim-lee-781602)

---

## 🎛️ Try the interactive explorer

The two most interesting outputs of this project are interactive — pan, hover, toggle, compare. Both are hosted live via GitHub Pages — click and they open in your browser:

| | |
|---|---|
| **[▶ Park-by-park time-series explorer](https://jameslee1994.github.io/utah-parks-visitation/visualizations/utah_parks_interactive.html)** | Pick which of 25 parks to compare. Overlay Google search interest on the same chart. Toggle log scale. Normalize search trends to each park's peak. Built with Plotly. |
| **[▶ Access map](https://jameslee1994.github.io/utah-parks-visitation/visualizations/utah_parks_access_map.html)** | Every Utah outdoor-recreation destination plotted geographically. Bubble size = 2024 visits (log-scaled); color = miles to nearest major airport. Hover any bubble for the underlying numbers. Hidden-gem sites shown as diamonds. |

If you only have 60 seconds, open the explorer, leave the Mighty 5 default selection, and tick the "show search trends" boxes — that's the social-media-drives-parks thesis in one chart.

---

## Overview

This project tests a popular narrative against actual visitation data: that Utah's Mighty 5 marketing campaign (2013), Instagram, and COVID combined to overrun the carrying capacity of Utah's national parks, forcing the rollout of permit and timed-entry systems at Arches, Zion's Angels Landing, The Wave, and Kanarra Falls.

The headline finding: the Mighty 5 hit a capacity ceiling around 2017 and have been at or near it ever since. The permit rollouts of 2018, 2021, and 2022 are predictable consequences of demand continuing to rise against that ceiling — and the Utah State Parks system has absorbed a substantial share of the overflow (+93% from FY18 to FY24). Google search interest correlates 0.68–0.93 with visitation across the five parks, so the "social-media drives demand" story has receipts.

## Tools used

- **Python** (pandas, numpy, openpyxl, matplotlib, seaborn) for cleaning, aggregation, and static charts
- **Plotly** for the two interactive HTML views
- Public CSV (NPS), XLSX (Utah State Parks), and Google Trends data
- Custom `pdftotext` parsers for the older state-parks data that only exists as PDFs

## Data sources

- **NPS IRMA Visitor Use Statistics Data Package, 2024** — [data.gov](https://catalog.data.gov/dataset/nps-visitor-use-statistics-data-package-2024) (CC0 public domain). 13 Utah NPS units + Grand Canyon as comparison; 1979–2024 monthly visitation.
- **Utah State Parks Park Visitation Data** — [stateparks.utah.gov](https://stateparks.utah.gov/resources/park-visitation-data/). FY2010–FY2024 (XLSX + parsed PDFs); 45 state parks.
- **Google Trends** — monthly search-interest series, 2004–2024, for Mighty 5, lesser NPS, and a hand-curated "hidden gems" set.
- **Permit milestones** — primary sources: NPS press releases (Arches, Zion), BLM Coyote Buttes North program page, Kanarraville town communications.

## Key findings

**1. A 20× speed-up after the Mighty 5 brand launched.** From 1990 to 2013, Mighty 5 visitation grew at ~53K visits/year. From 2013 to 2017, it grew at 1.04M visits/year. Whatever you think of marketing as a causal force, the inflection is unmistakable.

![Mighty 5 long history](visualizations/00_mighty5_long_history.png)

**2. The capacity ceiling is real.** A naive linear fit through 2013–2019 projects ~15M visits by 2024. Actual was 11.2M — 4.3M short of trend. Demand kept climbing; throughput didn't.

![Mighty 5 vs pre-COVID trend](visualizations/02_mighty5_trend.png)

**3. State parks absorbed the overflow.** Utah State Parks grew from 6.7M visits (FY18) to 13.0M (FY24) — a 93% jump and a new all-time high — with no pandemic dip.

**4. Per-park growth is wildly uneven** (-68% to +137% from 2013 to 2024). The Mighty 5 are not the fastest-growing on a percentage basis — smaller monuments grew faster from a lower base, while water-dependent units like Glen Canyon NRA declined as Lake Powell dropped.

**5. Zion's seasonality has flattened.** March, April, May, October now rival July. Consistent with year-round social-media-driven visitation rather than traditional summer travel.

**6. Search interest correlates 0.68–0.93 with visitation.** Capitol Reef and Zion sit at r = 0.93 and 0.92 respectively — search interest predicts visitation almost perfectly. The plateau years show the same parks "saturating" — high search interest no longer translates to more visitors, because the parks are full.

![Search interest overlaid on Mighty 5 visits](visualizations/11_social_media_overlay.png)

**7. Permit rollouts followed visitation surges with a 2–3 year lag**: Kanarra Falls 2018, The Wave 2021, Arches + Angels Landing 2022.

Full chart-by-chart write-up in [`report/report.md`](report/report.md).

## Repository structure

```
.
├── README.md
├── requirements.txt
├── data/
│   ├── raw/                              # NPS Main_Data.csv + Utah State Parks XLSX + PDF files
│   └── clean/                            # filtered/aggregated CSVs + Google Trends
├── notebooks/                            # 11 .py scripts, runnable in numeric order
│   ├── 00_load_state_parks.py            # parse XLSXs to long-format CSV
│   ├── 00b_parse_state_parks_pdfs.py     # OCR-light parsing of older PDF reports
│   ├── 01_analysis.py                    # base cleaning + the 0–8 static charts
│   ├── 02_comparison_chart.py            # three-panel Mighty 5 vs lesser vs state parks
│   ├── 03_social_overlay.py              # search-trends overlay on visits
│   ├── 04_google_trends.py               # Google Trends ingestion + correlations
│   ├── 05_interactive_chart.py           # first cut of the Plotly explorer
│   ├── 06_interactive_checkboxes.py      # the final Plotly explorer (with sidebar)
│   ├── 07_trends_expanded.py             # trends vs visits scatter + regressions
│   ├── 08_add_grand_canyon.py            # adds Grand Canyon as comparison neighbor
│   ├── 09_hidden_gems_trends.py          # hidden-gem set trends
│   └── 10_access_map.py                  # geographic access map (Plotly)
├── visualizations/                       # 15 PNG charts + 2 interactive HTML files
│   ├── 00_..._14_*.png
│   ├── utah_parks_interactive.html       # << the showcase piece
│   └── utah_parks_access_map.html        # << the geographic view
└── report/
    ├── report.md                         # full write-up with all charts inline
    └── google_trends_correlations.csv    # Pearson + Spearman per park
```

## How to reproduce

```bash
git clone https://github.com/jameslee1994/utah-parks-visitation.git
cd utah-parks-visitation
pip install -r requirements.txt

# Download the raw NPS data (~87 MB total, not committed because of repo size)
# Drop both files into data/raw/ after downloading:
#   https://catalog.data.gov/dataset/nps-visitor-use-statistics-data-package-2024
#   - Main_Data.csv          -> data/raw/nps_main_data.csv
#   - Main_State_Data.csv    -> data/raw/nps_main_state_data.csv

# Run notebooks in numeric order — each writes its outputs to visualizations/
python notebooks/00_load_state_parks.py
python notebooks/00b_parse_state_parks_pdfs.py
python notebooks/01_analysis.py
# ... etc through 10_access_map.py
```

Then open `visualizations/utah_parks_interactive.html` or `visualizations/utah_parks_access_map.html` in any modern browser.

## Author

**James Lee** — Senior Product Manager, AI
[LinkedIn](https://www.linkedin.com/in/jim-lee-781602) · jimabout@gmail.com
