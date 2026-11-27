"""
metrics.py - pure-pandas helpers (no Streamlit), so they are easy to test.
Turns raw season totals into fair, comparable numbers (per-90, rates, groups).
"""
import numpy as np
import pandas as pd

REQUIRED = [
    "player_id", "player_name", "team", "position", "season", "age", "appearances",
    "goals", "assists", "shots", "shots_on_target", "passes", "key_passes",
    "tackles", "interceptions", "yellow_cards", "red_cards", "minutes_played",
    "rating", "clean_sheets", "saves",
]
POS_ORDER = ["GK", "DEF", "MID", "FWD"]
AGE_BINS = [17, 21, 25, 29, 33, 36]
AGE_LABELS = ["18-21", "22-25", "26-29", "30-33", "34-36"]


def missing_columns(df: pd.DataFrame) -> list:
    return [c for c in REQUIRED if c not in df.columns]


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Add per-90 stats, efficiency rates, age groups and a unique label."""
    d = df.copy()
    mins = d["minutes_played"].clip(lower=1)

    for c in ["goals", "assists", "shots", "key_passes", "tackles",
              "interceptions", "saves"]:
        d[f"{c}_p90"] = (d[c] / mins * 90).round(2)

    d["g_plus_a"] = d["goals"] + d["assists"]
    d["g_plus_a_p90"] = (d["g_plus_a"] / mins * 90).round(2)
    d["def_actions_p90"] = ((d["tackles"] + d["interceptions"]) / mins * 90).round(2)

    shots = d["shots"].replace(0, np.nan)
    d["shot_accuracy"] = (d["shots_on_target"] / shots * 100).round(1)
    d["conversion"] = (d["goals"] / shots * 100).round(1)

    d["discipline_pts"] = d["yellow_cards"] + 3 * d["red_cards"]
    d["age_group"] = pd.cut(d["age"], AGE_BINS, labels=AGE_LABELS)
    # names repeat across rows, so build an unambiguous label
    d["label"] = d["player_name"] + " · " + d["team"] + " · " + d["season"]
    return d


def pooled_per90(d: pd.DataFrame, col: str) -> float:
    """Group-level per-90 (total stat / total minutes), not an average of averages."""
    total_min = d["minutes_played"].sum()
    return float(d[col].sum() / total_min * 90) if total_min > 0 else 0.0


def team_table(d: pd.DataFrame) -> pd.DataFrame:
    t = (d.groupby("team")
          .agg(players=("player_id", "count"), goals=("goals", "sum"),
               assists=("assists", "sum"), avg_rating=("rating", "mean"),
               discipline=("discipline_pts", "mean"))
          .round(2).reset_index())
    t["g_plus_a"] = t["goals"] + t["assists"]
    return t.sort_values("g_plus_a", ascending=False).reset_index(drop=True)


def season_table(d: pd.DataFrame) -> pd.DataFrame:
    return (d.groupby("season")
             .agg(players=("player_id", "count"), goals=("goals", "sum"),
                  assists=("assists", "sum"), avg_rating=("rating", "mean"),
                  avg_age=("age", "mean"))
             .round(2).reset_index())


def trend(x: pd.Series, y: pd.Series):
    """Slope, intercept, correlation of a straight-line fit (None if not enough data)."""
    ok = x.notna() & y.notna()
    if ok.sum() < 3 or x[ok].nunique() < 2:
        return None
    slope, intercept = np.polyfit(x[ok], y[ok], 1)
    return float(slope), float(intercept), float(np.corrcoef(x[ok], y[ok])[0, 1])
