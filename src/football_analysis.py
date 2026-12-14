"""Football performance analysis: build KPIs and benchmark players and teams.

Works with FBref-style player statistics CSVs (for example the Kaggle datasets of Premier League / top-5 league
player stats). Different datasets name their columns differently, so the COLUMN_SYNONYMS table below lists the
names it will recognise. If your CSV uses other names, add them to the lists.

Usage (one merged file, or several files that share player + team columns):
    python src/football_analysis.py data/players_standard.csv data/players_shooting.csv data/players_passing.csv
"""
import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

MIN_MINUTES = 900  # ignore players with fewer minutes (about 10 full matches) so per-90 numbers are meaningful

COLUMN_SYNONYMS = {  # standard name -> accepted column names (case-insensitive)
    "player": ["player", "name", "player_name"],
    "team": ["team", "squad", "club"],
    "position": ["position", "pos"],
    "matches": ["matches", "mp", "matches_played", "games"],
    "minutes": ["minutes", "min", "mins"],
    "goals": ["goals", "gls", "gls_standard", "goals_scored"],
    "assists": ["assists", "ast"],
    "shots": ["shots", "sh", "shots_total"],
    "shots_on_target": ["shots_on_target", "sot", "shots on target"],
    "passes_completed": ["passes_completed", "cmp", "passes completed"],
    "passes_attempted": ["passes_attempted", "att", "passes attempted"],
}


def standardise(df):
    lookup = {c.lower().strip(): c for c in df.columns}
    rename = {}
    for std, options in COLUMN_SYNONYMS.items():
        for opt in options:
            if opt in lookup:
                rename[lookup[opt]] = std
                break
    return df.rename(columns=rename)


def load(paths):
    frames = [standardise(pd.read_csv(p)) for p in paths]
    for p, f in zip(paths, frames):
        print(f"{p}: {len(f)} rows, recognised columns -> {[c for c in COLUMN_SYNONYMS if c in f.columns]}")
    df = frames[0]
    for f in frames[1:]:
        new_cols = [c for c in f.columns if c not in df.columns or c in ("player", "team")]
        df = df.merge(f[new_cols].drop_duplicates(["player", "team"]), on=["player", "team"], how="outer")
    return df


def build_kpis(df):
    need = ["player", "team", "minutes", "goals", "assists"]
    missing = [c for c in need if c not in df.columns]
    if missing:
        sys.exit(f"Missing required columns {missing}. Add the right names to COLUMN_SYNONYMS.")
    num = [c for c in COLUMN_SYNONYMS if c not in ("player", "team", "position") and c in df.columns]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    df = df.drop_duplicates(["player", "team"])
    df = df[df["minutes"] >= MIN_MINUTES].copy()
    nineties = df["minutes"] / 90
    df["goals_per90"] = df["goals"] / nineties
    df["assists_per90"] = df["assists"] / nineties
    df["goal_contributions_per90"] = (df["goals"] + df["assists"]) / nineties
    if "shots" in df:
        df["shots_per90"] = df["shots"] / nineties
        df["shot_conversion_pct"] = 100 * df["goals"] / df["shots"].where(df["shots"] > 0)
    if {"shots", "shots_on_target"} <= set(df.columns):
        df["shots_on_target_pct"] = 100 * df["shots_on_target"] / df["shots"].where(df["shots"] > 0)
    if {"passes_completed", "passes_attempted"} <= set(df.columns):
        df["pass_completion_pct"] = 100 * df["passes_completed"] / df["passes_attempted"].where(df["passes_attempted"] > 0)
    return df


def bar_top(df, col, title, out, n=10, min_shots=None):
    d = df.copy()
    if min_shots and "shots" in d:
        d = d[d["shots"] >= min_shots]
    top = d.nlargest(n, col).set_index("player")[col].sort_values()
    ax = top.plot(kind="barh", figsize=(7, 4.5), color="#2A9D8F")
    ax.set_title(title); ax.set_xlabel(col.replace("_", " "))
    plt.tight_layout(); plt.savefig(out, dpi=150); plt.close()


def main(paths, outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    df = build_kpis(load(paths))
    print(f"\n{len(df)} players with at least {MIN_MINUTES} minutes")
    df.sort_values("goal_contributions_per90", ascending=False).to_csv(out / "player_kpis.csv", index=False)

    bar_top(df, "goals_per90", "Top 10 players by goals per 90", out / "top_goals_per90.png")
    bar_top(df, "assists_per90", "Top 10 players by assists per 90", out / "top_assists_per90.png")
    if "shot_conversion_pct" in df:
        bar_top(df, "shot_conversion_pct", "Top 10 shot conversion % (min. 20 shots)", out / "top_shot_conversion.png", min_shots=20)
    if "pass_completion_pct" in df:
        bar_top(df, "pass_completion_pct", "Top 10 pass completion %", out / "top_pass_completion.png")

    # team benchmarking: totals and averages
    agg = {"goals": "sum", "assists": "sum", "minutes": "sum"}
    for c in ("shots", "shots_on_target", "passes_completed", "passes_attempted"):
        if c in df:
            agg[c] = "sum"
    teams = df.groupby("team").agg(agg)
    teams["goals_per90"] = teams["goals"] / (teams["minutes"] / 90)
    if "shots" in teams:
        teams["shot_conversion_pct"] = 100 * teams["goals"] / teams["shots"]
    if "passes_attempted" in teams:
        teams["pass_completion_pct"] = 100 * teams["passes_completed"] / teams["passes_attempted"]
    teams = teams.sort_values("goals", ascending=False).round(2)
    teams.to_csv(out / "team_kpis.csv")
    print("\nTop teams by goals (from players above the minutes threshold):\n", teams.head(10).to_string())

    cols = [c for c in ["goals_per90", "assists_per90", "shots_per90", "shot_conversion_pct",
                        "pass_completion_pct"] if c in df]
    if len(cols) >= 3:
        plt.figure(figsize=(6.5, 5))
        sns.heatmap(df[cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0)
        plt.title("Correlation between KPIs")
        plt.tight_layout(); plt.savefig(out / "kpi_correlation.png", dpi=150); plt.close()

    if "shots" in df:
        plt.figure(figsize=(7, 5))
        sns.scatterplot(data=df, x="shots_per90", y="goals_per90", hue="position" if "position" in df else None, alpha=.7)
        plt.title("Shot volume vs scoring rate"); plt.tight_layout()
        plt.savefig(out / "shots_vs_goals.png", dpi=150); plt.close()
    print(f"\nSaved tables and charts to {out}/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+", help="one or more player statistics CSV files")
    ap.add_argument("--out", default="outputs")
    a = ap.parse_args()
    main(a.csv, a.out)
