"""
app.py - Football Insights Lab (Streamlit + Plotly)
Per-90 scouting dashboard.  Run:  streamlit run app.py
Tip: the data may be synthetic - patterns shown are only as real as the data.
"""
import io
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import metrics as M

st.set_page_config(page_title="Football Insights Lab", page_icon="🥅", layout="wide")

TEAL, ORANGE, NAVY, ROSE, SLATE = "#0f766e", "#f97316", "#1e3a8a", "#e11d48", "#64748b"
POS_COLORS = {"GK": ORANGE, "DEF": NAVY, "MID": TEAL, "FWD": ROSE}
DEFAULT_CSV = "football_players_1.csv"

st.markdown("""
<style>
.block-container {padding-top: 1.4rem; max-width: 1350px;}
.hdr {display:flex; align-items:center; gap:14px; margin-bottom:4px;}
.hdr .logo {width:46px; height:46px; border-radius:12px; background:linear-gradient(135deg,#0f766e,#1e3a8a);
            display:flex; align-items:center; justify-content:center; font-size:24px;}
.hdr h1 {margin:0; font-size:28px; font-weight:800; color:#0f172a;}
.sub {color:#64748b; margin:0 0 14px 60px; font-size:14px;}
.card {background:#fff; border:1px solid #e2e8f0; border-radius:14px; padding:14px 16px;
       box-shadow:0 1px 3px rgba(15,23,42,.05);}
.card .l {font-size:11px; color:#64748b; text-transform:uppercase; letter-spacing:.09em; font-weight:600;}
.card .v {font-size:26px; font-weight:800; color:#0f766e; line-height:1.2;}
.card .s {font-size:12px; color:#94a3b8;}
.insight {background:#f0fdfa; border-left:4px solid #0f766e; border-radius:8px;
          padding:9px 14px; color:#134e4a; margin:6px 0 12px 0; font-size:14px;}
</style>
""", unsafe_allow_html=True)


# ---------- small helpers ---------------------------------------------------
def show(fig, h=380):
    fig.update_layout(template="plotly_white", height=h, margin=dict(l=30, r=20, t=50, b=30),
                      title=dict(x=0.02, font=dict(size=15)))
    st.plotly_chart(fig, width="stretch")


def table(d, h=None):
    st.dataframe(d.reset_index(drop=True), width="stretch", height=h)


def card(col, label, value, sub=""):
    col.markdown(f'<div class="card"><div class="l">{label}</div><div class="v">{value}</div>'
                 f'<div class="s">{sub}</div></div>', unsafe_allow_html=True)


def insight(text):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)


@st.cache_data
def load(raw: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(raw))


# ---------- header + data source -------------------------------------------
st.markdown('<div class="hdr"><div class="logo">🥅</div><h1>Football Insights Lab</h1></div>'
            '<p class="sub">Per-90 scouting · attack · defence · age · head-to-head</p>',
            unsafe_allow_html=True)

with st.expander("📁 Data source"):
    up = st.file_uploader("Upload your own CSV (same columns as the sample)", type="csv")

if up is not None:
    raw = up.getvalue()
elif os.path.exists(DEFAULT_CSV):
    with open(DEFAULT_CSV, "rb") as f:
        raw = f.read()
else:
    st.error(f"'{DEFAULT_CSV}' not found. Put it next to app.py or upload a CSV above.")
    st.stop()

base = load(raw)
missing = M.missing_columns(base)
if missing:
    st.error("Your CSV is missing columns: " + ", ".join(missing))
    st.stop()
data = M.prepare(base)

# ---------- global filters (top row, no sidebar) ---------------------------
f1, f2, f3, f4 = st.columns([1, 1, 1, 2])
season = f1.selectbox("Season", ["All"] + sorted(data["season"].unique()))
team = f2.selectbox("Team", ["All"] + sorted(data["team"].unique()))
pos = f3.selectbox("Position", ["All"] + M.POS_ORDER)
min_minutes = f4.slider("Minimum minutes played (filters out tiny samples)",
                        0, int(data["minutes_played"].max()), 300, step=50)

df = data[data["minutes_played"] >= min_minutes]
for col, val in [("season", season), ("team", team), ("position", pos)]:
    if val != "All":
        df = df[df[col] == val]

if df.empty:
    st.warning("No players match these filters. Lower the minutes slider or widen the filters.")
    st.stop()

tabs = st.tabs(["🏠 Overview", "⚔️ Attack", "🛡️ Defence & GK", "📈 Age & Discipline", "🆚 Compare"])

# ---------- 1. Overview -----------------------------------------------------
with tabs[0]:
    k = st.columns(5)
    card(k[0], "Players", f"{len(df):,}", "rows in selection")
    card(k[1], "Goals", f"{int(df['goals'].sum()):,}")
    card(k[2], "Assists", f"{int(df['assists'].sum()):,}")
    card(k[3], "Goal involvements / 90", f"{M.pooled_per90(df, 'g_plus_a'):.2f}", "goals + assists")
    card(k[4], "Avg rating", f"{df['rating'].mean():.2f}")
    st.write("")

    c1, c2 = st.columns([3, 2])
    with c1:
        t = M.team_table(df)
        fig = px.bar(t.sort_values("g_plus_a"), y="team", x=["goals", "assists"], orientation="h",
                     color_discrete_map={"goals": TEAL, "assists": ORANGE},
                     title="Goal involvements by team", labels={"value": "Total", "team": ""})
        fig.update_layout(legend_title_text="")
        show(fig, 400)
    with c2:
        s = M.season_table(df)
        st.markdown("**Season comparison**")
        table(s)
        pc = df["position"].value_counts().reindex(M.POS_ORDER).dropna().reset_index()
        pc.columns = ["position", "players"]
        fig = px.pie(pc, names="position", values="players", hole=0.55,
                     color="position", color_discrete_map=POS_COLORS, title="Squad mix")
        show(fig, 260)

    st.markdown("**Team table**")
    table(t)

# ---------- 2. Attack -------------------------------------------------------
with tabs[1]:
    att = df[df["position"].isin(["FWD", "MID"])]
    if att.empty:
        st.info("No forwards or midfielders in this selection.")
    else:
        top = att.nlargest(10, "g_plus_a_p90").sort_values("g_plus_a_p90")
        conv = att.loc[att["shots"] > 0, "conversion"].mean()
        insight(f"Best goal involvement rate: <b>{top.iloc[-1]['player_name']}</b> "
                f"({top.iloc[-1]['g_plus_a_p90']} per 90). "
                f"Average shot conversion of this group: <b>{conv:.1f}%</b>.")
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(top, x="g_plus_a_p90", y="label", orientation="h", color="position",
                         color_discrete_map=POS_COLORS, title="Top 10 · goals + assists per 90",
                         labels={"g_plus_a_p90": "per 90", "label": ""})
            show(fig, 430)
        with c2:
            fig = px.scatter(att, x="shots_p90", y="goals_p90", color="position", size="minutes_played",
                             size_max=16, color_discrete_map=POS_COLORS, opacity=0.8,
                             hover_data=["player_name", "team", "conversion"],
                             title="Shot volume vs scoring (per 90)",
                             labels={"shots_p90": "Shots / 90", "goals_p90": "Goals / 90"})
            show(fig, 430)

        fig = px.histogram(att[att["shots"] > 0], x="shot_accuracy", nbins=15, color="position",
                           color_discrete_map=POS_COLORS, barmode="overlay", opacity=0.7,
                           title="Shot accuracy (% on target)", labels={"shot_accuracy": "% on target"})
        show(fig, 320)

# ---------- 3. Defence & GK -------------------------------------------------
with tabs[2]:
    de = df[df["position"].isin(["DEF", "MID"])]
    if de.empty:
        st.info("No defenders or midfielders in this selection.")
    else:
        top = de.nlargest(10, "def_actions_p90").sort_values("def_actions_p90")
        insight(f"Busiest defender: <b>{top.iloc[-1]['player_name']}</b> with "
                f"<b>{top.iloc[-1]['def_actions_p90']}</b> tackles + interceptions per 90.")
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(top, x="def_actions_p90", y="label", orientation="h", color="position",
                         color_discrete_map=POS_COLORS, title="Top 10 · defensive actions per 90",
                         labels={"def_actions_p90": "per 90", "label": ""})
            show(fig, 430)
        with c2:
            fig = px.scatter(de, x="tackles_p90", y="interceptions_p90", color="position",
                             color_discrete_map=POS_COLORS, opacity=0.8,
                             hover_data=["player_name", "team"],
                             title="Tackles vs interceptions (per 90)",
                             labels={"tackles_p90": "Tackles / 90", "interceptions_p90": "Interceptions / 90"})
            show(fig, 430)

    st.subheader("🧤 Goalkeepers")
    gk = df[df["position"] == "GK"]
    if gk.empty:
        st.info("No goalkeepers in this selection.")
    else:
        fig = px.scatter(gk, x="saves_p90", y="clean_sheets", size="minutes_played", size_max=22,
                         color="team", hover_data=["player_name", "season"],
                         title="Saves per 90 vs clean sheets",
                         labels={"saves_p90": "Saves / 90", "clean_sheets": "Clean sheets"})
        show(fig, 360)
        table(gk[["player_name", "team", "season", "appearances", "saves", "saves_p90",
                  "clean_sheets", "rating"]].sort_values("saves_p90", ascending=False), 260)

# ---------- 4. Age & Discipline --------------------------------------------
with tabs[3]:
    ag = df.groupby("age_group", observed=True).agg(
        players=("player_id", "count"), rating=("rating", "mean"),
        gi90=("g_plus_a_p90", "mean")).round(2).reset_index()
    tr = M.trend(df["age"], df["rating"])
    if tr:
        insight(f"Across this selection, rating changes by about <b>{tr[0]:+.3f}</b> per extra year of age "
                f"(correlation {tr[2]:.2f}). A low correlation means age tells you little here.")
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(ag, x="age_group", y="rating", text="rating", color_discrete_sequence=[TEAL],
                     title="Average rating by age group", labels={"age_group": "Age", "rating": "Avg rating"})
        fig.update_yaxes(range=[0, 10])
        show(fig, 340)
    with c2:
        fig = px.bar(ag, x="age_group", y="players", color_discrete_sequence=[NAVY],
                     title="Players per age group", labels={"age_group": "Age", "players": "Players"})
        show(fig, 340)

    st.subheader("🟨 Discipline")
    cards_pos = (df.groupby("position")[["yellow_cards", "red_cards"]].sum()
                   .reindex(M.POS_ORDER).dropna().reset_index())
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(cards_pos, x="position", y=["yellow_cards", "red_cards"], barmode="stack",
                     color_discrete_map={"yellow_cards": "#facc15", "red_cards": ROSE},
                     title="Cards by position", labels={"value": "Cards", "position": ""})
        fig.update_layout(legend_title_text="")
        show(fig, 340)
    with c2:
        worst = df.nlargest(10, "discipline_pts")[["label", "yellow_cards", "red_cards", "discipline_pts"]]
        st.markdown("**Most carded players** (yellow = 1 pt, red = 3 pts)")
        table(worst, 340)

# ---------- 5. Compare ------------------------------------------------------
with tabs[4]:
    st.caption("Head-to-head on per-90 numbers. Picks come from the current filters.")
    labels = sorted(df["label"].unique())
    a, b = st.columns(2)
    p1 = a.selectbox("Player A", labels, index=0)
    p2 = b.selectbox("Player B", labels, index=min(1, len(labels) - 1))
    ra, rb = df[df["label"] == p1].iloc[0], df[df["label"] == p2].iloc[0]

    stats = ["goals_p90", "assists_p90", "shots_p90", "key_passes_p90", "tackles_p90", "interceptions_p90"]
    names = ["Goals", "Assists", "Shots", "Key passes", "Tackles", "Interceptions"]
    fig = go.Figure()
    fig.add_bar(name=ra["player_name"], x=names, y=[ra[s] for s in stats], marker_color=TEAL)
    fig.add_bar(name=rb["player_name"], x=names, y=[rb[s] for s in stats], marker_color=ORANGE)
    fig.update_layout(barmode="group", title="Per-90 comparison")
    show(fig, 400)

    prof = pd.DataFrame({
        "": ["Team", "Position", "Season", "Age", "Minutes", "Rating"],
        ra["player_name"] + " (A)": [ra["team"], ra["position"], ra["season"], ra["age"],
                                     ra["minutes_played"], ra["rating"]],
        rb["player_name"] + " (B)": [rb["team"], rb["position"], rb["season"], rb["age"],
                                     rb["minutes_played"], rb["rating"]],
    }).astype(str)
    table(prof)

    st.download_button("⬇️ Download current selection (CSV)",
                       df.drop(columns=["label"]).to_csv(index=False).encode("utf-8"),
                       "football_selection.csv", "text/csv")
