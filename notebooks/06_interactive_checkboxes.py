"""
Build the full interactive HTML page with a checkbox sidebar.

What's available to toggle:
  - Mighty 5 NPS (visitation lines)        — checked by default
  - Lesser Utah NPS (visitation lines)
  - Top state parks (visitation lines)
  - Grand Canyon NP (visitation line)
  - Mighty 5 — Google search interest
  - Lesser Utah NPS — Google search interest
  - State parks — Google search interest
  - Grand Canyon — search interest (overall, North Rim, South Rim)

Plus a "Normalize search trends to each park's own peak" toggle so search-trend
SHAPES can be compared across parks of very different sizes.
"""
from pathlib import Path
import json
import pandas as pd

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"
VIZ = ROOT / "visualizations"
VIZ.mkdir(parents=True, exist_ok=True)

# --------- Reference data ---------
NPS_UNIT_NAMES = {
    "ARCH": "Arches NP", "BRCA": "Bryce Canyon NP", "CANY": "Canyonlands NP",
    "CARE": "Capitol Reef NP", "ZION": "Zion NP",
    "GLCA": "Glen Canyon NRA", "NABR": "Natural Bridges NM", "CEBR": "Cedar Breaks NM",
    "DINO": "Dinosaur NM", "HOVE": "Hovenweep NM", "RABR": "Rainbow Bridge NM",
    "TICA": "Timpanogos Cave NM", "GOSP": "Golden Spike NHS",
    "GRCA": "Grand Canyon NP",
}
MIGHTY_5 = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
LESSER_NPS = ["GLCA", "NABR", "CEBR", "DINO", "HOVE", "RABR", "TICA", "GOSP"]
NEARBY = ["GRCA"]

nps = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
state = pd.read_csv(DATA / "utah_state_parks_annual.csv")

# Merge the two trends sources: original Mighty 5 batch + the expanded-set batches.
# Both are Zion-anchored, so column-by-column merge is safe.
trends_m5 = pd.read_csv(DATA / "google_trends_mighty5_annual.csv")
trends_all = pd.read_csv(DATA / "google_trends_all_parks_annual.csv")
trends = trends_all.merge(trends_m5, on="year", how="outer",
                          suffixes=("", "_dup"))
# Drop duplicate Zion column (we trust the all-parks file's Zion)
trends = trends.loc[:, ~trends.columns.str.endswith("_dup")]

top_state = (state[state["fy_end_year"] == 2024]
             .nlargest(12, "annual_visits")["park"].tolist())

m5_colors = {"ARCH": "#D62728", "BRCA": "#FF7F0E", "CANY": "#8C564B",
             "CARE": "#9467BD", "ZION": "#1F77B4"}
lnps_colors = dict(zip(LESSER_NPS,
                       ["#2CA02C", "#17BECF", "#BCBD22", "#E377C2",
                        "#7F7F7F", "#5DADE2", "#D2691E", "#48C9B0"]))
sp_colors = ["#FF1493", "#00CED1", "#FFD700", "#32CD32", "#FF4500",
             "#4169E1", "#FF69B4", "#8A2BE2", "#00FA9A", "#DC143C",
             "#1E90FF", "#FF8C00"]
gc_color = "#A0522D"  # sienna for Grand Canyon

# --------- Build the trace list ---------
traces = []
trace_meta = []  # parallel: {label, group, default, kind, trend_label}

def add_visit_trace(x, y, name, color, dash, width, group, default, marker=4):
    t = {
        "x": list(x), "y": list(y),
        "mode": "lines+markers",
        "name": name,
        "line": {"color": color, "width": width, **({"dash": dash} if dash else {})},
        "marker": {"size": marker},
        "hovertemplate": "<b>%{fullData.name}</b><br>%{x}: %{y:,.0f} visits<extra></extra>",
        "visible": default,
    }
    traces.append(t)
    trace_meta.append({"label": name, "group": group, "default": default,
                       "kind": "visits", "trend_label": None})

def add_trend_trace(years, raw_values, name, color, group):
    """Store both raw and normalized versions in the trace; default to RAW."""
    raw = list(raw_values)
    peak = max(raw) if max(raw) > 0 else 1
    normalized = [v / peak * 100 for v in raw]
    t = {
        "x": list(years), "y": raw,
        "mode": "lines",
        "name": name,
        "line": {"color": color, "width": 1.6, "dash": "dot"},
        "yaxis": "y2",
        "hovertemplate": "<b>%{fullData.name}</b><br>%{x}: %{y:.1f}<extra></extra>",
        "visible": False,
        # Store the alternate normalized series in custom keys (we'll swap via JS)
        "_raw": raw,
        "_normalized": normalized,
    }
    traces.append(t)
    trace_meta.append({"label": name, "group": group, "default": False,
                       "kind": "trend", "trend_label": name})

# === Visitation traces ===
# Mighty 5 — default ON
for code in MIGHTY_5:
    df = nps[nps["park_code"] == code].sort_values("year")
    add_visit_trace(df["year"], df["visits"], NPS_UNIT_NAMES[code],
                    m5_colors[code], None, 3, "mighty5", True, marker=5)

# Lesser NPS — default OFF
for code in LESSER_NPS:
    df = nps[nps["park_code"] == code].sort_values("year")
    add_visit_trace(df["year"], df["visits"], NPS_UNIT_NAMES[code],
                    lnps_colors[code], "dash", 1.8, "lesser", False)

# State parks — default OFF
for i, park in enumerate(top_state):
    df = state[state["park"] == park].sort_values("fy_end_year")
    short = park.replace(" State Park", "")
    label = f"{short} (SP)"
    add_visit_trace(df["fy_end_year"], df["annual_visits"], label,
                    sp_colors[i % len(sp_colors)], "dot", 1.6, "statepark", False)

# Grand Canyon NP — default OFF
grca = nps[nps["park_code"] == "GRCA"].sort_values("year")
add_visit_trace(grca["year"], grca["visits"], "Grand Canyon NP",
                gc_color, None, 2.5, "nearby", False)

# === Trends traces (search interest) ===
trends_yr = trends.set_index("year")

# Mighty 5 trends
for code in MIGHTY_5:
    park_name = NPS_UNIT_NAMES[code]
    if park_name in trends_yr.columns:
        add_trend_trace(trends_yr.index, trends_yr[park_name],
                        f"{park_name} — search", m5_colors[code], "trend_m5")

# Lesser NPS trends
for code in LESSER_NPS:
    park_name = NPS_UNIT_NAMES[code]
    if park_name in trends_yr.columns:
        add_trend_trace(trends_yr.index, trends_yr[park_name],
                        f"{park_name} — search", lnps_colors[code], "trend_lesser")

# State park trends
for i, park in enumerate(top_state):
    short = park.replace(" State Park", "")
    label = f"{short} (SP)"
    if label in trends_yr.columns:
        add_trend_trace(trends_yr.index, trends_yr[label],
                        f"{label} — search", sp_colors[i % len(sp_colors)], "trend_sp")

# Grand Canyon trends (3 variants)
for label, color in [("Grand Canyon NP", gc_color),
                     ("Grand Canyon — North Rim", "#CD5C5C"),
                     ("Grand Canyon — South Rim", "#8B4513")]:
    if label in trends_yr.columns:
        add_trend_trace(trends_yr.index, trends_yr[label],
                        f"{label} — search", color, "trend_gc")

# Instagram-famous "hidden gem" sites (each self-scaled to its own peak = 100,
# pulled in isolation because they round to 0 against Zion-scale anchors)
gems_path = DATA / "google_trends_hidden_gems_annual.csv"
if gems_path.exists():
    gems = pd.read_csv(gems_path).set_index("year")
    gem_colors = {
        "Kanarra Falls": "#1F77B4",
        "The Wave (Coyote Buttes)": "#FF7F0E",
        "Yant Flat (Candy Cliffs)": "#2CA02C",
        "Toquerville Falls": "#D62728",
        "Belly of the Dragon": "#9467BD",
        "Cosmic Ashtray": "#8C564B",
        "Wire Pass": "#E377C2",
        "Peekaboo Slot Canyon": "#17BECF",
    }
    for label, color in gem_colors.items():
        if label not in gems.columns:
            continue
        add_trend_trace(gems.index, gems[label],
                        f"{label} — search", color, "trend_gems")

# === Utah Office of Tourism marketing budget (own y-axis y4) ===
budget_path = DATA / "utah_tourism_budget.csv"
if budget_path.exists():
    budget = pd.read_csv(budget_path)
    for col_label, col_name, color, dash in [
        ("UOT Marketing & Advertising budget ($M)", "marketing_ads_budget_million",
         "#228B22", "longdash"),
        ("UOT Total budget incl. ops ($M)", "total_budget_million",
         "#90EE90", "dot"),
    ]:
        t = {
            "x": list(budget["year"]), "y": list(budget[col_name]),
            "mode": "lines+markers",
            "name": col_label,
            "line": {"color": color, "width": 2.5, "dash": dash},
            "marker": {"size": 5, "symbol": "diamond"},
            "yaxis": "y4",
            "hovertemplate": "<b>%{fullData.name}</b><br>%{x}: $%{y:.1f}M<extra></extra>",
            "visible": False,
        }
        traces.append(t)
        trace_meta.append({"label": col_label, "group": "budget",
                           "default": False, "kind": "budget", "trend_label": None})

# === Social media MAU (own y-axis y3, raw values in millions) ===
SOCIAL_MAU = {
    # MAU in millions, year-end estimates from company reports & DataReportal
    "Facebook":  {"years":[2004,2006,2008,2010,2012,2014,2016,2018,2020,2022,2024],
                  "mau":  [0,   12,  100, 600, 1056,1390,1860,2320,2740,2960,3070],
                  "color":"#1877F2", "launch":2004},
    "YouTube":   {"years":[2005,2006,2008,2010,2012,2014,2016,2018,2020,2022,2024],
                  "mau":  [0,   20,  100, 500, 1000,1300,1500,1900,2200,2500,2700],
                  "color":"#FF0000", "launch":2005},
    "Instagram": {"years":[2010,2012,2014,2016,2018,2020,2022,2024],
                  "mau":  [1,   100, 300, 600, 1000,1220,2000,2500],
                  "color":"#E1306C", "launch":2010},
    "TikTok":    {"years":[2018,2020,2022,2024],
                  "mau":  [134, 700, 1050,1580],
                  "color":"#000000", "launch":2018},
}
for plat, info in SOCIAL_MAU.items():
    t = {
        "x": info["years"], "y": info["mau"],
        "mode": "lines+markers",
        "name": f"{plat} MAU",
        "line": {"color": info["color"], "width": 2, "dash": "dashdot"},
        "marker": {"size": 5},
        "yaxis": "y3",
        "hovertemplate": "<b>%{fullData.name}</b><br>%{x}: %{y:,.0f}M users<extra></extra>",
        "visible": False,
    }
    traces.append(t)
    trace_meta.append({"label": f"{plat} (launched {info['launch']})",
                       "group": "social", "default": False,
                       "kind": "social", "trend_label": None})

n = len(traces)
print(f"Total traces: {n}")

# --------- Layout ---------
layout = {
    "title": {
        "text": "<b>Utah Outdoor Recreation — Compare Anything to Anything</b><br>"
                "<sub>Tick boxes on the left to add/remove parks and search-trend overlays. "
                "Drag the slider to zoom into a year window.</sub>",
        "x": 0.5, "xanchor": "center",
    },
    "xaxis": {"title": "Year", "domain": [0.10, 0.88],
              "rangeslider": {"visible": True, "thickness": 0.05}},
    "yaxis": {"title": "Annual visits", "type": "linear"},
    "yaxis2": {"title": "Google search interest (Zion-anchored 0–100)",
               "overlaying": "y", "side": "right", "showgrid": False},
    "yaxis3": {"title": "Social media MAU (millions)",
               "overlaying": "y", "side": "right", "anchor": "free",
               "position": 0.94, "showgrid": False,
               "tickfont": {"color": "#888"}, "titlefont": {"color": "#888"}},
    "yaxis4": {"title": "UOT marketing budget ($M)",
               "overlaying": "y", "side": "left", "anchor": "free",
               "position": 0.06, "showgrid": False,
               "tickfont": {"color": "#228B22"},
               "titlefont": {"color": "#228B22"}},
    "hovermode": "x unified",
    "legend": {"x": 1.10, "y": 1, "xanchor": "left", "yanchor": "top",
               "bordercolor": "lightgrey", "borderwidth": 1},
    "margin": {"l": 70, "r": 300, "t": 90, "b": 80},
    "template": "plotly_white",
    "annotations": [
        {"x": 2013, "y": 1, "yref": "paper", "xref": "x",
         "text": "Mighty 5 launch", "showarrow": True, "arrowhead": 2,
         "ax": 0, "ay": -25, "font": {"size": 9, "color": "#B22222"}},
        {"x": 2018, "y": 0.96, "yref": "paper", "xref": "x",
         "text": "Kanarra permit", "showarrow": True, "arrowhead": 2,
         "ax": 0, "ay": -25, "font": {"size": 9, "color": "#666"}},
        {"x": 2021, "y": 0.92, "yref": "paper", "xref": "x",
         "text": "The Wave 20→64", "showarrow": True, "arrowhead": 2,
         "ax": 0, "ay": -25, "font": {"size": 9, "color": "#666"}},
        {"x": 2022, "y": 0.88, "yref": "paper", "xref": "x",
         "text": "Arches + Angels<br>Landing permits",
         "showarrow": True, "arrowhead": 2,
         "ax": 0, "ay": -25, "font": {"size": 9, "color": "#666"}},
        {"x": 2020, "y": 0.30, "yref": "paper", "xref": "x",
         "text": "COVID dip", "showarrow": True, "arrowhead": 2,
         "ax": 30, "ay": -25, "font": {"size": 9, "color": "#666"}},
    ],
}

# --------- HTML ---------
group_meta = [
    ("mighty5",   "🏔 Mighty 5 — Visits"),
    ("nearby",    "🌅 Nearby NPS — Visits (Grand Canyon)"),
    ("lesser",    "🪨 Lesser Utah NPS — Visits"),
    ("statepark", "🏕 Top State Parks — Visits"),
    ("trend_m5",  "🔍 Mighty 5 — Search Interest"),
    ("trend_gc",  "🔍 Grand Canyon — Search Interest"),
    ("trend_lesser", "🔍 Lesser NPS — Search Interest"),
    ("trend_sp",  "🔍 State Parks — Search Interest"),
    ("trend_gems","🌶️ Instagram-Famous Hidden Gems — Search (each self-scaled 0–100)"),
    ("social",    "📱 Social Media MAU (right axis, millions)"),
    ("budget",    "💵 Utah Office of Tourism Budget ($M, left axis offset)"),
]

def color_dot(c):
    return f'<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{c};margin-right:6px;vertical-align:middle"></span>'

checkbox_html = []
for grp_key, grp_label in group_meta:
    checkbox_html.append(f'<div class="grp-header">')
    checkbox_html.append(f'  <strong>{grp_label}</strong>')
    checkbox_html.append(f'  <div class="grp-buttons">')
    checkbox_html.append(f'    <button class="mini-btn" onclick="setGroup(\'{grp_key}\', true)">All</button>')
    checkbox_html.append(f'    <button class="mini-btn" onclick="setGroup(\'{grp_key}\', false)">None</button>')
    checkbox_html.append(f'  </div>')
    checkbox_html.append(f'</div>')
    for idx, m in enumerate(trace_meta):
        if m["group"] != grp_key:
            continue
        checked = "checked" if m["default"] else ""
        color = traces[idx]["line"]["color"]
        checkbox_html.append(
            f'<label class="cb"><input type="checkbox" data-idx="{idx}" data-group="{grp_key}" data-kind="{m["kind"]}" {checked} onchange="updateChart()">'
            f'{color_dot(color)}{m["label"]}</label>'
        )

global_controls = '''
<div class="global-controls">
  <button onclick="resetView()">Reset to Mighty 5 only</button>
  <button onclick="selectAll()">Show all</button>
  <button onclick="clearAll()">Hide all</button>
  <hr/>
  <label class="cb"><input type="checkbox" id="logScale" onchange="toggleScale()"> Log y-axis (visits)</label>
  <label class="cb"><input type="checkbox" id="normalizeTrends" onchange="toggleNormalize()"> Normalize search trends to each park's peak (compare shapes)</label>
</div>
'''

html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Utah Parks Interactive Explorer</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         margin: 0; padding: 0; background: #FAFAFA; }
  .container { display: flex; height: 100vh; }
  .sidebar { width: 360px; padding: 14px 18px; overflow-y: auto;
             background: white; border-right: 1px solid #E0E0E0; box-sizing: border-box; }
  .sidebar h2 { margin: 0 0 10px; font-size: 16px; color: #333; }
  .grp-header { margin: 14px 0 4px; padding: 4px 8px; background: #F5F5F5;
                font-size: 13px; display: flex; align-items: center; justify-content: space-between; }
  .grp-header strong { font-size: 12.5px; }
  .grp-buttons { display: flex; gap: 4px; }
  .mini-btn { font-size: 11px; padding: 2px 8px; border: 1px solid #CCC;
              background: white; border-radius: 3px; cursor: pointer; }
  .mini-btn:hover { background: #EEE; }
  .cb { display: block; padding: 3px 4px; font-size: 12.5px; cursor: pointer;
        border-radius: 3px; }
  .cb:hover { background: #F0F8FF; }
  .cb input { margin-right: 4px; vertical-align: middle; }
  .global-controls { margin-bottom: 10px; padding-bottom: 10px;
                     border-bottom: 1px solid #DDD; }
  .global-controls button { font-size: 12px; padding: 4px 10px; margin: 2px;
                            border: 1px solid #BBB; background: #FFF; border-radius: 3px;
                            cursor: pointer; }
  .global-controls button:hover { background: #EEE; }
  .global-controls hr { border: none; border-top: 1px solid #EEE; margin: 8px 0; }
  .chart-wrap { flex: 1; padding: 8px; box-sizing: border-box; }
  #chart { width: 100%; height: 100%; min-height: 700px; }
  .hint { font-size: 11px; color: #888; margin-top: 8px; }
</style>
</head>
<body>
<div class="container">
  <div class="sidebar">
    <h2>Pick parks to compare</h2>
    """ + global_controls + """
    """ + "\n    ".join(checkbox_html) + """
    <div class="hint">Tip: legend on the right also toggles individual lines. Drag the chart to zoom.</div>
  </div>
  <div class="chart-wrap">
    <div id="chart"></div>
  </div>
</div>
<script>
  const TRACES = """ + json.dumps(traces) + """;
  const LAYOUT = """ + json.dumps(layout) + """;
  // Strip our custom _raw/_normalized fields before passing to Plotly
  const plotlyTraces = TRACES.map(t => {
    const {_raw, _normalized, ...rest} = t;
    return rest;
  });
  Plotly.newPlot('chart', plotlyTraces, LAYOUT, {responsive: true, displayModeBar: true});

  function updateChart() {
    const checkboxes = document.querySelectorAll('input[type=checkbox][data-idx]');
    const visible = new Array(TRACES.length).fill(false);
    checkboxes.forEach(cb => {
      visible[parseInt(cb.dataset.idx)] = cb.checked;
    });
    Plotly.restyle('chart', {visible: visible});
  }

  function setGroup(group, on) {
    document.querySelectorAll(`input[data-group="${group}"]`).forEach(cb => cb.checked = on);
    updateChart();
  }

  function selectAll() {
    document.querySelectorAll('input[type=checkbox][data-idx]').forEach(cb => cb.checked = true);
    updateChart();
  }

  function clearAll() {
    document.querySelectorAll('input[type=checkbox][data-idx]').forEach(cb => cb.checked = false);
    updateChart();
  }

  function resetView() {
    document.querySelectorAll('input[type=checkbox][data-idx]').forEach(cb => {
      cb.checked = cb.dataset.group === 'mighty5';
    });
    updateChart();
  }

  function toggleScale() {
    const log = document.getElementById('logScale').checked;
    Plotly.relayout('chart', {'yaxis.type': log ? 'log' : 'linear'});
  }

  function toggleNormalize() {
    const norm = document.getElementById('normalizeTrends').checked;
    // For every trace where kind=trend, swap y between _raw and _normalized.
    const updates = {y: []};
    const indices = [];
    TRACES.forEach((t, i) => {
      if (t._raw && t._normalized) {
        updates.y.push(norm ? t._normalized : t._raw);
        indices.push(i);
      }
    });
    Plotly.restyle('chart', updates, indices);
    Plotly.relayout('chart', {
      'yaxis2.title.text': norm
        ? 'Google search interest (normalized — each park = 100 at peak)'
        : 'Google search interest (Zion-anchored 0–100)'
    });
  }
</script>
</body>
</html>
"""

out = VIZ / "utah_parks_interactive.html"
out.write_text(html)
print(f"Wrote: {out}")
print(f"Size: {out.stat().st_size / 1024:.0f} KB")
print(f"Group counts:")
from collections import Counter
print(Counter(m["group"] for m in trace_meta))
