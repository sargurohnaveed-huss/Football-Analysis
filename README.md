# 🥅 Football Insights Lab

A per-90 scouting dashboard built with Streamlit + Plotly. Instead of raw season totals, it compares players fairly using **per-90-minute stats**, shot conversion, defensive actions, age groups and discipline points.

## Tabs
- **Overview** – KPIs, goal involvements by team, season comparison, squad mix, team table.
- **Attack** – top goals+assists per 90, shot volume vs scoring, shot accuracy.
- **Defence & GK** – tackles + interceptions per 90, goalkeeper saves vs clean sheets.
- **Age & Discipline** – rating by age group, cards by position, most carded players.
- **Compare** – head-to-head per-90 comparison of any two players, CSV download.

Filters sit at the top: season, team, position and a **minimum minutes** slider (removes tiny-sample players that distort per-90 numbers).

## Files
```
football_insights/
├── app.py                  # Streamlit UI
├── metrics.py              # pure-pandas calculations (per-90, rates, tables)
├── football_players_1.csv  # sample dataset
├── requirements.txt
└── .streamlit/config.toml  # light theme
```

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
You can also upload your own CSV from the **Data source** expander (it must have the same 21 columns as the sample).

## Notes
- Per-90 = stat ÷ minutes played × 90. Group figures are pooled (total stat ÷ total minutes).
- Discipline points: yellow card = 1, red card = 3.
- If the data is synthetic, weak correlations are expected; the insight boxes say so instead of over-claiming.
