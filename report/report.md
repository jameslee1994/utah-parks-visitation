# Utah Outdoor Recreation, 1979–2024: How a Decade of Marketing, Social Media, and COVID Stacked Until Capacity Forced Permits

*James Lee · May 2026 · [github.com/jameslee1994/utah-parks-visitation](https://github.com/jameslee1994/utah-parks-visitation)*

---

## 🧭 Two ways to explore this work

Static charts are embedded throughout this report, but the most interesting findings live in two **live interactive views** (hosted via GitHub Pages — click to open in your browser):

- **[▶ Park-by-park time-series explorer](https://jameslee1994.github.io/utah-parks-visitation/visualizations/utah_parks_interactive.html)** — pick which parks to compare, overlay Google search interest on the same chart, toggle log scale, or normalize trends to each park's peak. Built with Plotly. The "compare any subset of 25 parks across 46 years" workflow is what makes it worth opening rather than just reading.
- **[▶ Access map](https://jameslee1994.github.io/utah-parks-visitation/visualizations/utah_parks_access_map.html)** — every Utah outdoor-recreation destination plotted on the state map. Bubble size = 2024 visits (log-scaled); color = miles to nearest major airport (green = close, red = remote). Hover any bubble for the underlying numbers. The "hidden gems" tier shows the lesser-known sites that drove a parallel storyline this year.

---

## About the Data

This analysis pulls from four public sources:

1. **NPS IRMA Visitor Use Statistics Data Package, 2024** — the National Park Service's official monthly visitation dataset, covering 1979–2024 for every NPS unit in the United States. I filtered it to the 13 NPS-administered units in Utah: the five "Mighty 5" national parks (Arches, Bryce Canyon, Canyonlands, Capitol Reef, Zion), plus Glen Canyon NRA, Natural Bridges NM, Cedar Breaks NM, Dinosaur NM, Hovenweep NM, Rainbow Bridge NM, Timpanogos Cave NM, and Golden Spike NHS — and added Grand Canyon NP as a comparison neighbor. The dataset is open-license (CC0 public domain) and reports a standard "Total Recreation Visits" (TRV) measure.

2. **Utah State Parks Park Visitation Data** — annual fiscal-year visitation totals for the 45 units of the Utah State Parks system, published as XLSX spreadsheets at stateparks.utah.gov. I used the seven years for which clean XLSX data is available: FY2018 through FY2024. (FY24 = July 2023 through June 2024.)

3. **Google Trends search interest** — monthly search-interest scores from Google Trends for each Mighty 5 park, the lesser Utah NPS units, and a "hidden gems" set (Kanarra Falls, The Wave, Yant Flat, Toquerville Falls, Belly of the Dragon, Cosmic Ashtray, Wire Pass, Peekaboo Slot Canyon). Used to test whether observed visitation patterns track with what people are *searching for*.

4. **Public permit-rollout milestones** — dates and details for the four major Utah outdoor permit/timed-entry systems, cross-referenced from NPS press releases, BLM permit-program pages, the Town of Kanarraville's communications, and contemporaneous local news coverage.

A glossary for the non-technical reader: **Total Recreation Visits (TRV)** is the NPS's standard headline measure — it counts each visitor entering a park for recreation, excluding pass-through traffic. **Fiscal year (FY)** for Utah State Parks runs July through June. **Timed entry** means a reservation system requiring visitors to choose a specific arrival window; **lottery permit** means a competitive drawing for a limited number of daily access slots.

---

## Problem Statement

A common narrative about Utah outdoor recreation in the 2010s and 2020s goes: *the state's "Mighty 5" tourism campaign launched in 2013, Instagram made every red-rock canyon look like the cover of a magazine, COVID drove urbanites into cars looking for outdoor space, and the parks couldn't handle it.* The most visible institutional responses — Arches's timed entry, Zion's Angels Landing lottery, expanded permitting at The Wave, and Kanarra Falls's local permit system — are usually described as if they were inevitable consequences of demand.

This report tests that narrative against the actual data. The questions:

1. **Was the pre-COVID growth as steep as the narrative suggests?**
2. **Did COVID accelerate, slow, or merely shift the trend?**
3. **What does the visitation curve look like at the parks where permits were *imposed*?**
4. **Did the permit rollouts actually happen on a timeline that fits the data?**
5. **Did the state-parks system catch the overflow, or did it grow on its own dynamics?**
6. **Does Google search interest actually correlate with visitation?** (i.e. is the "Instagram drives parks" story visible in the data, or is it folk wisdom?)
7. **Where are the "hidden gems" people are increasingly searching for, and how accessible are they?**

The audience for this analysis is anyone who works on Utah outdoor-recreation policy, who covers it as a journalist, or who plans visits and wants honest expectations.

---

## Data Cleaning

The NPS dataset is exemplary. After filtering to the 13 Utah units plus Grand Canyon and the "TRV" statistic, the working set is ~2,000 park-month observations. There were **zero null values** in the visits column and **zero duplicates** by (park, year, month). I aggregated the monthly data to annual totals for headline charts and left it at the monthly grain for the seasonality analysis.

The Utah State Parks data required more handling. Modern years (FY18-FY24) come as XLSX files with a consistent Park-name + 12 monthly columns + Total layout. Older years (FY10-FY17) come as PDF reports, with some structural changes — most notably a switch from calendar-year reporting (2010-2013) to fiscal-year reporting (FY14 onward). I built a `pdftotext`-based parser to extract park-name + YTD-total pairs from the older PDFs, then unified everything to a single long-format CSV (`utah_state_parks_annual.csv`). Park names required normalization across years (e.g. "Gunlock Reservoir" → "Gunlock State Park", "Starvation State Park" → "Fred Hayes State Park at Starvation"). The combined working set covers 15 years (2010-2024). Pre-2010 state-parks data exists only as scanned image PDFs and was not OCR-extracted; that's a remaining limitation.

Google Trends data was downloaded as monthly CSVs (2004-present), normalized to a Zion-anchored 0–100 scale for the Mighty 5 set so all five parks were directly comparable. Hidden-gem and lesser-NPS sets used the standard per-park 0–100 scale.

Permit dates were taken directly from primary sources (NPS press releases for Arches and Angels Landing, the BLM Coyote Buttes North program page for The Wave, town communications for Kanarra Falls) — no cleaning required beyond compiling the list.

---

## Analysis

### Q0. The 46-year context

Before the question-by-question analysis: it's worth seeing what these parks looked like before social media. From **1979 to 1990**, the Mighty 5 grew from 2.2M to 4.4M visits — a steady, undramatic doubling spread over 11 years. From **1990 to 2013** (23 years, the pre-Mighty-5 brand era), they grew at roughly **53,000 visits per year** — essentially flat. Then in just **four years from 2013 to 2017**, they added **4.2 million** visits, growing at **1.04 million per year — a 20× speed-up** over the prior two-decade rate. Whatever you think about marketing campaigns and viral imagery as causal forces, this is the inflection that makes the post-2017 plateau interesting. Demand didn't stop growing; the parks stopped being able to absorb it.

![Mighty 5 visitation, 1979–2024](../visualizations/00_mighty5_long_history.png)
*Figure 0 — Mighty 5 long-history, with era shading. The post-2013 surge is unmistakable against the 34-year pre-brand baseline.*

### Q1. Mighty 5 growth rate and the 2024 reality

The Mighty 5 nearly doubled in four years: from **6.3M visits in 2013 to 10.5M in 2017** — a +66% jump that aligns precisely with the launch of the Utah Office of Tourism's "Mighty 5" marketing campaign in 2013 and the global rise of Instagram travel content. But the data tells a story most narratives miss: **from 2017 to 2019 the Mighty 5 plateaued at roughly 10.5–10.7M visits**, never breaking 11M until the post-COVID rebound year of 2021.

![Mighty 5 annual visitation, 2013–2024](../visualizations/01_mighty5_annual.png)
*Figure 1 — Mighty 5 annual visits since the brand launch. The 2013–2017 climb is steep; the 2017–2019 plateau is the inflection.*

A naive linear fit through 2013–2019 projects ~15M visits by 2024 if the early-2010s rate had continued. Actual 2024 visitation was **11.2M — about 4.3M short of trend**. The parks didn't slow their *demand* — by every account, demand kept rising. They slowed their *throughput*. That's the most important finding of the entire report: **the Mighty 5 hit a capacity ceiling sometime around 2017, and have stayed near it ever since.**

![Mighty 5 actual visits vs pre-COVID trend](../visualizations/02_mighty5_trend.png)
*Figure 2 — The capacity ceiling, visualized. Dashed line = naive linear extrapolation from 2013–2019. The gap between trend and actual is the cap.*

### Q2. COVID hit NPS hard; it boomed state parks

In 2020, Mighty 5 visitation dropped to 7.8M (a -27% pandemic dip), driven by spring closures and reduced staffing through the rest of the year. NPS visitation snapped back to 11.3M in 2021 — slightly *above* the 2019 level — and then settled back into the 10.5–11.2M plateau through 2024.

Utah State Parks tell a fundamentally different story. The system went from **6.7M visits in FY2018 to 12.1M in FY2021** — an 80% jump in three fiscal years, with no pandemic dip. The state parks gained roughly **5.4M annual visits** during the COVID era and never gave them back; FY2024 hit a new all-time high of **13.0M visits**.

![Utah State Parks total, FY18–FY24](../visualizations/05_state_parks_total.png)
*Figure 5 — Utah State Parks system-wide visitation. The 93% climb from FY18 to FY24, with no pandemic dip, is the visual signature of NPS overflow being caught downstream.*

![Combined NPS + State Parks outdoor recreation](../visualizations/07_combined_outdoor.png)
*Figure 7 — NPS plus State Parks stacked, FY18–FY24. The state-parks stack growing while the NPS stack stays flat is the spillover story in one chart.*

The Mighty 5 cap meant overflow had to land somewhere, and a meaningful share of it landed in state parks like Dead Horse Point (adjacent to Canyonlands), Sand Hollow, and Antelope Island.

### Q3. Per-park growth is wildly uneven

From 2013 to 2024, the 13 Utah NPS units saw visitation changes ranging from **-68% to +137%**. The Mighty 5 are not the fastest-growing parks on a percentage basis — several smaller monuments saw bigger relative growth, although from much lower bases. A handful of units actually declined, most notably the water-dependent Glen Canyon NRA (Lake Powell drought) and Rainbow Bridge NM (accessible mainly by boat from Lake Powell).

![Per-park growth 2013–2024](../visualizations/03_park_growth_2013_2024.png)
*Figure 3 — Per-park growth rates, 2013 → 2024. The wide spread (-68% to +137%) is what's surprising — "Utah outdoor recreation grew" hides as much as it tells.*

The growth story is therefore not "Utah outdoor recreation grew" — it's "the marquee parks hit a ceiling while smaller units kept growing."

**Side-by-side comparison across all three tiers:**

![Three-panel comparison: Mighty 5 vs lesser NPS vs top state parks](../visualizations/09_three_panel_comparison.png)
*Figure 9 — Three-panel comparison, each on its own axis to make the patterns visible at appropriate scale. Mighty 5 plateau, lesser-NPS flatness, state-parks climb — all three stories on one chart.*

- **Panel A (Mighty 5):** All five climb sharply from 2013 to 2017, then plateau. Zion runs roughly 2× any other Mighty 5 unit by 2024.
- **Panel B (Lesser Utah NPS):** Glen Canyon NRA dominates by an order of magnitude but is the only Utah NPS unit on a clear long-term *downtrend* (the Lake Powell drought story). The others are mostly flat.
- **Panel C (Top 12 State Parks):** Nearly every state park climbed. Sand Hollow grew from ~250K (2010) to over 1.4M (FY24) — by far the fastest growth in absolute visits.

A single chart with all 25 parks on log scale confirms the same pattern at a glance:

![All 25 parks on log scale](../visualizations/10_all_parks_log_scale.png)
*Figure 10 — All 25 parks on a single log-scaled chart, color-coded by tier. The Mighty 5 sit an order of magnitude above the lesser NPS units; state parks are climbing into the same range.*

For the interactive version of these comparisons — where you can isolate any subset of parks and toggle log scale yourself — see the **[park-by-park explorer](https://jameslee1994.github.io/utah-parks-visitation/visualizations/utah_parks_interactive.html)**.

### Q4. Zion's seasonality has flattened

Zion's monthly visitation profile used to peak sharply in July. The 2024 profile shows shoulder-season shoulders — March, April, May, October are now nearly as busy as July. This is consistent with a year-round social-media-driven visit pattern (the canyon photographs as well in October as in July) rather than traditional summer-vacation-driven travel. It also helps explain why a timed-entry or lottery system was needed: the "off-season relief" parks once relied on no longer exists.

![Zion monthly seasonality, then vs now](../visualizations/04_zion_monthly_seasonality.png)
*Figure 4 — Zion monthly visitation profile. The peak has spread; shoulder seasons now rival summer.*

### Q5. Permit rollouts followed visitation milestones with a predictable lag

The four major Utah outdoor permit/timed-entry programs launched on this timeline:

| Year | Site | Mechanism | Visitation precursor |
|---|---|---|---|
| **2018** | Kanarra Falls (Kanarraville town) | Daily hiker permit | 45,000 hikers in 2017 overwhelmed a town of ~350 people |
| **2021** | The Wave (BLM Coyote Buttes North) | Lottery permit | Daily cap raised from 20 → 64; demand running ~200K applicants/year for 7,300 permits |
| **2022** | Arches NP | Timed-entry reservation | 5+ year stretch of evening traffic jams at the park entrance |
| **2022** | Zion NP — Angels Landing | Lottery permit | Chains-section crowding had become a documented safety issue |
| **Ongoing** | Snow Canyon State Park | Capacity-based temporary closures | Park frequently reaches vehicle capacity on weekends and holidays |

![Permit-rollout timeline](../visualizations/08_permit_timeline.png)
*Figure 8 — Permit/timed-entry rollouts, 2018–2022. The 2-3 year lag between visitation inflection and institutional response is the same shape across all four programs.*

The lag between a visible inflection in visitation and a permit/timed-entry response is roughly **2–3 years**. Kanarra Falls (a small, well-defined site with a small managing body) responded in one year; Arches and Zion (large bureaucracies, multi-stakeholder processes) took longer. The 2022 cluster of NPS rollouts arrived almost exactly two years after the 2020–2021 surge — the federal-bureaucracy version of "as fast as possible."

### Q6. Search interest tracks visitation tightly — the social-media story has receipts

Overlaying Google search interest on Mighty 5 visitation reveals that the "Instagram is driving the parks" thesis isn't just plausible — it's visible in the data:

![Mighty 5 visits with Google search trends overlaid](../visualizations/11_social_media_overlay.png)
*Figure 11 — Mighty 5 visitation (solid lines) with Google search interest (dashed lines, right axis). The dashed lines lead the solid lines by 6–12 months on the way up, then plateau alongside as the capacity ceiling bites.*

The Pearson correlation between annual search interest and annual visits, computed over 2004–2024:

| Park | Pearson r | Spearman ρ |
|---|---|---|
| **Capitol Reef NP** | **0.93** | 0.94 |
| **Zion NP** | **0.92** | 0.80 |
| **Canyonlands NP** | **0.82** | 0.80 |
| **Arches NP** | **0.81** | 0.73 |
| **Bryce Canyon NP** | **0.68** | 0.59 |

![Trends vs visits](../visualizations/12_trends_vs_visits.png)
*Figure 12 — Annual search interest vs annual visits per park. The line is nearly diagonal for Capitol Reef and Zion; flatter (more variance) for Bryce.*

![Trends vs visits scatter](../visualizations/13_trends_scatter.png)
*Figure 13 — Scatter of search interest against visits across all years × all five parks. Tight diagonal cluster on the left; visible plateau on the right where high search interest no longer translates into more visits because the parks are full.*

Two implications. First, **the post-2017 plateau is not a demand story** — search interest kept climbing while visitation flattened. Second, **the parks with the tightest correlation (Capitol Reef, Zion) are the parks whose visitation is most predictable from search interest alone**, a useful signal for any tourism-planning model.

### Q7. The hidden-gem ecosystem grew in parallel

Outside the formal NPS and State Parks systems, a set of "hidden gem" outdoor destinations — Kanarra Falls, The Wave, Yant Flat, Toquerville Falls, Belly of the Dragon, Cosmic Ashtray, Wire Pass, Peekaboo Slot Canyon — have seen Google search interest climb in parallel with (and sometimes ahead of) the Mighty 5:

![Hidden gems Google Trends](../visualizations/14_hidden_gems_trends.png)
*Figure 14 — Search-interest trajectories for eight hidden-gem destinations. Several (Kanarra Falls, Belly of the Dragon, Yant Flat) inflected hard around 2017–2020 — the same window the Mighty 5 plateaued and started shedding overflow demand.*

For these sites we lack formal visitation data — they're on BLM, state, or county land with no NPS-style counters — but the search-interest signal is consistent with the spillover thesis: when the marquee parks fill, the same demand goes looking for less-trafficked alternatives, and finds them.

The **[access map](https://jameslee1994.github.io/utah-parks-visitation/visualizations/utah_parks_access_map.html)** is the best place to see how this geography lines up: hover any hidden-gem diamond on the map to see how far it sits from the Mighty 5 (most are 30–60 minutes from Zion, where the spillover originates) and how remote it is from the nearest major airport.

---

## Conclusions

The popular narrative is correct in its strokes and wrong in its emphasis. Mighty 5 marketing did move the needle — visitation roughly doubled from 2013 to 2017. Instagram and Google search interest did track visitation tightly (r = 0.68 to 0.93 across the five). COVID did boost outdoor recreation in Utah dramatically. But the **single most important data finding is that the Mighty 5 has been at or near a capacity ceiling since 2017**, and the permit/timed-entry rollouts of 2018–2022 are the predictable consequence of demand continuing to rise against that ceiling. The state parks system absorbed a meaningful share of the spillover — its 93% growth from FY18 to FY24 is more dramatic than anything the Mighty 5 has done in the same window. A parallel hidden-gem ecosystem has been growing alongside, visible in search trends if not in formal visitation counts.

If you're planning a Utah trip in 2026 or beyond, the takeaway is structural: the permits aren't coming off. The Mighty 5 cap is real and the rest of the system has now stretched to absorb the demand that used to flow there. The most interesting growth — and the easiest access — is now at state parks, lesser-known NPS monuments, and the hidden-gem set.

### Limitations

- **Pre-2018 state parks data lives in scanned PDFs**, so the state-parks series doesn't go back to 2013 in clean form. OCR'ing those PDFs is a clear next step.
- **No BLM permit-application data** beyond headline numbers from press coverage. A formal BLM data request would let me chart The Wave's lottery odds year over year.
- **One-state analysis.** Comparing Utah's 2013–2024 trajectory to Arizona, Nevada, and California would let us isolate whether the Mighty 5 marketing campaign matters *above* the broader Western-US outdoor-recreation boom.
- **Hidden-gem visitation is unmeasured.** The Google Trends signal is suggestive but not a substitute for actual visitor counts.
- **Causality vs correlation.** I can show the timing of permit rollouts and the timing of visitation surges, but the analysis can't formally establish that the permits *caused* the post-2022 plateau (vs the surge just naturally subsiding).

---

## Sources

- NPS IRMA Visitor Use Statistics Data Package, 2024 — [catalog.data.gov/dataset/nps-visitor-use-statistics-data-package-2024](https://catalog.data.gov/dataset/nps-visitor-use-statistics-data-package-2024)
- Utah State Parks Park Visitation Data — [stateparks.utah.gov/resources/park-visitation-data](https://stateparks.utah.gov/resources/park-visitation-data/)
- Google Trends — [trends.google.com](https://trends.google.com)
- NPS announcement: *Arches National Park to pilot timed entry reservation system in 2022* (Oct 10, 2021) — [nps.gov/arch/learn/news/news121021.htm](https://www.nps.gov/arch/learn/news/news121021.htm)
- NPS announcement: *Apply for Angels Landing permit starting January 3, 2022* — [nps.gov/zion/learn/news](https://www.nps.gov/zion/learn/news/want-to-hike-angels-landing-in-zion-national-park-apply-for-your-permit-starting-on-january-3-2022.htm)
- BLM Coyote Buttes North (The Wave) permit-system page — [blm.gov/programs/recreation/permits-and-passes/lotteries-and-permit-systems/arizona/coyote-buttes-north](https://www.blm.gov/programs/recreation/permits-and-passes/lotteries-and-permit-systems/arizona/coyote-buttes-north)
- *Permit system for Kanarra Falls hike starts in May* — St. George News, 2018
