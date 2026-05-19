"""
Interactive HTML chart for Utah parks visitation, with explicit dropdown
filters so the user can isolate a single park instantly.

Controls built in:
  - Park / Group dropdown (top-left): pick "All", a tier, or a single park
  - Linear / Log y-axis toggle
  - Click any legend item to toggle just that park
  - Hover for exact year + visit count
  - Range slider at the bottom to focus on a year window
"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"
VIZ = ROOT / "visualizations"
VIZ.mkdir(parents=True, exist_ok=True)

NPS_UNIT_NAMES = {
    "ARCH": "Arches NP", "BRCA": "Bryce Canyon NP", "CANY": "Canyonlands NP",
    "CARE": "Capitol Reef NP", "ZION": "Zion NP",
    "GLCA": "Glen Canyon NRA", "NABR": "Natural Bridges NM", "CEBR": "Cedar Breaks NM",
    "DINO": "Dinosaur NM", "HOVE": "Hovenweep NM", "RABR": "Rainbow Bridge NM",
    "TICA": "Timpanogos Cave NM", "GOSP": "Golden Spike NHS",
}
MIGHTY_5 = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
LESSER_NPS = ["GLCA", "NABR", "CEBR", "DINO", "HOVE", "RABR", "TICA", "GOSP"]

nps = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
state = pd.read_csv(DATA / "utah_state_parks_annual.csv")
trends = pd.read_csv(DATA / "google_trends_mighty5_annual.csv")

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

# Track each trace's metadata so we can build dropdown filters
trace_meta = []  # list of dicts: {label, group, kind}
fig = go.Figure()

# === Mighty 5 ===
for code in MIGHTY_5:
    df = nps[nps["park_code"] == code].sort_values("year")
    fig.add_trace(go.Scatter(
        x=df["year"], y=df["visits"], mode="lines+markers",
        name=NPS_UNIT_NAMES[code],
        line=dict(color=m5_colors[code], width=3),
        marker=dict(size=5),
        hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:,.0f} visits<extra></extra>",
    ))
    trace_meta.append({"label": NPS_UNIT_NAMES[code], "group": "Mighty 5", "kind": "visits"})

# === Lesser NPS ===
for code in LESSER_NPS:
    df = nps[nps["park_code"] == code].sort_values("year")
    fig.add_trace(go.Scatter(
        x=df["year"], y=df["visits"], mode="lines+markers",
        name=NPS_UNIT_NAMES[code],
        line=dict(color=lnps_colors[code], width=1.8, dash="dash"),
        marker=dict(size=4),
        hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:,.0f} visits<extra></extra>",
    ))
    trace_meta.append({"label": NPS_UNIT_NAMES[code], "group": "Lesser NPS", "kind": "visits"})

# === Top State Parks ===
for i, park in enumerate(top_state):
    df = state[state["park"] == park].sort_values("fy_end_year")
    short = park.replace(" State Park", "")
    fig.add_trace(go.Scatter(
        x=df["fy_end_year"], y=df["annual_visits"], mode="lines+markers",
        name=f"{short} (SP)",
        line=dict(color=sp_colors[i % len(sp_colors)], width=1.6, dash="dot"),
        marker=dict(size=4),
        hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:,.0f} visits<extra></extra>",
    ))
    trace_meta.append({"label": f"{short} (SP)", "group": "State Parks", "kind": "visits"})

# === Google Trends overlays (Mighty 5) ===
for code in MIGHTY_5:
    park_name = NPS_UNIT_NAMES[code]
    if park_name not in trends.columns:
        continue
    fig.add_trace(go.Scatter(
        x=trends["year"], y=trends[park_name], mode="lines",
        name=f"{park_name} — search interest",
        line=dict(color=m5_colors[code], width=1.6, dash="dot"),
        yaxis="y2",
        hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:.0f}<extra></extra>",
        visible=False,
    ))
    trace_meta.append({"label": f"{park_name} — search", "group": "Trends", "kind": "trends"})

n_traces = len(trace_meta)

# === Build dropdown buttons ===
def mask(predicate):
    """Return [bool] of length n_traces — True for traces that satisfy predicate."""
    return [predicate(m) for m in trace_meta]

buttons = []

# Default views
buttons.append(dict(label="All parks",
                    method="update",
                    args=[{"visible": mask(lambda m: m["kind"] == "visits")}]))
buttons.append(dict(label="— Mighty 5 only —",
                    method="update",
                    args=[{"visible": mask(lambda m: m["group"] == "Mighty 5" and m["kind"] == "visits")}]))
buttons.append(dict(label="— Lesser Utah NPS only —",
                    method="update",
                    args=[{"visible": mask(lambda m: m["group"] == "Lesser NPS" and m["kind"] == "visits")}]))
buttons.append(dict(label="— Top state parks only —",
                    method="update",
                    args=[{"visible": mask(lambda m: m["group"] == "State Parks" and m["kind"] == "visits")}]))

# Individual park isolate buttons (visits only)
for m in trace_meta:
    if m["kind"] != "visits":
        continue
    label = m["label"]
    buttons.append(dict(
        label=f"  • {label}",
        method="update",
        args=[{"visible": mask(lambda x, lbl=label: x["label"] == lbl)}],
    ))

# Special: isolate one park WITH its Google Trends line
buttons.append(dict(label="Zion + search interest",
                    method="update",
                    args=[{"visible": mask(lambda m: m["label"] in ("Zion NP", "Zion NP — search"))}]))
buttons.append(dict(label="Arches + search interest",
                    method="update",
                    args=[{"visible": mask(lambda m: m["label"] in ("Arches NP", "Arches NP — search"))}]))
buttons.append(dict(label="Capitol Reef + search interest",
                    method="update",
                    args=[{"visible": mask(lambda m: m["label"] in ("Capitol Reef NP", "Capitol Reef NP — search"))}]))

# === Layout with the dropdown control ===
fig.update_layout(
    title=dict(
        text="<b>Utah Outdoor Recreation — Interactive Explorer (1979–2024)</b><br>"
             "<sub>Use the dropdown (top-left) to isolate a park. Click any legend item to toggle. "
             "Drag the slider at the bottom to zoom into a year range.</sub>",
        x=0.5, xanchor="center", font=dict(size=15),
    ),
    xaxis=dict(
        title="Year",
        rangeslider=dict(visible=True, thickness=0.05),
        type="linear",
    ),
    yaxis=dict(title="Annual visits", type="linear"),
    yaxis2=dict(title="Google search interest (0–100)",
                overlaying="y", side="right", showgrid=False),
    hovermode="x unified",
    height=780,
    legend=dict(x=1.05, y=1, xanchor="left", yanchor="top",
                bordercolor="lightgrey", borderwidth=1),
    margin=dict(l=80, r=260, t=120, b=80),
    template="plotly_white",
    updatemenus=[
        # Park / view dropdown
        dict(type="dropdown", direction="down",
             buttons=buttons, x=0.0, y=1.13,
             xanchor="left", yanchor="bottom",
             showactive=True, bgcolor="#F0F8FF",
             pad=dict(r=10, t=10),
             active=0),
        # Y-axis scale toggle
        dict(type="buttons", direction="right",
             buttons=[
                 dict(label="Linear y", method="relayout",
                      args=[{"yaxis.type": "linear"}]),
                 dict(label="Log y", method="relayout",
                      args=[{"yaxis.type": "log"}]),
             ],
             x=0.32, y=1.13,
             xanchor="left", yanchor="bottom",
             showactive=True),
    ],
    annotations=[
        dict(x=2013, y=1, yref="paper", xref="x",
             text="Mighty 5<br>branding launch", showarrow=True, arrowhead=2,
             ax=0, ay=-25, font=dict(size=9, color="#B22222")),
        dict(x=2018, y=0.96, yref="paper", xref="x",
             text="Kanarra permit", showarrow=True, arrowhead=2,
             ax=0, ay=-25, font=dict(size=9, color="#666")),
        dict(x=2021, y=0.92, yref="paper", xref="x",
             text="The Wave 20→64", showarrow=True, arrowhead=2,
             ax=0, ay=-25, font=dict(size=9, color="#666")),
        dict(x=2022, y=0.88, yref="paper", xref="x",
             text="Arches + Angels<br>Landing permits", showarrow=True, arrowhead=2,
             ax=0, ay=-25, font=dict(size=9, color="#666")),
        dict(x=2020, y=0.30, yref="paper", xref="x",
             text="COVID dip", showarrow=True, arrowhead=2,
             ax=30, ay=-25, font=dict(size=9, color="#666")),
        # Dropdown label
        dict(x=0.0, y=1.20, xref="paper", yref="paper",
             text="<b>View:</b>", showarrow=False, font=dict(size=11),
             xanchor="left", yanchor="bottom"),
        dict(x=0.32, y=1.20, xref="paper", yref="paper",
             text="<b>Scale:</b>", showarrow=False, font=dict(size=11),
             xanchor="left", yanchor="bottom"),
    ],
)

out_html = VIZ / "utah_parks_interactive.html"
fig.write_html(str(out_html), include_plotlyjs="cdn", full_html=True)
print(f"Wrote: {out_html}")
print(f"Size: {out_html.stat().st_size / 1024:.0f} KB")
print(f"Total traces: {n_traces}")
print(f"Dropdown options: {len(buttons)}")
