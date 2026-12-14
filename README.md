# Football Performance Analysis

Analysing player and team performance in football using per-90 and efficiency KPIs, with Python.

## What this project does
- Loads and consolidates player statistics from one or more CSV sources (merged on player + team)
- Cleans the data and keeps players with at least 900 minutes so per-90 figures are reliable
- Defines KPIs: goals per 90, assists per 90, goal contributions per 90, shots per 90, shot conversion %,
  shots on target %, pass completion %
- Benchmarks players and teams, and explores relationships between KPIs
- Saves tables and charts to `outputs/`

## Tech stack
Python, pandas, Matplotlib, Seaborn

## How to run
```bash
pip install -r requirements.txt
# put your CSV file(s) in data/ (see data/README.md)
python src/football_analysis.py data/your_file.csv
# several files: python src/football_analysis.py data/standard.csv data/shooting.csv data/passing.csv
```

## Results
_Run the script and add your own charts from `outputs/` plus the dataset name, league and season._

## Key insights
_Write 3-4 bullets in your own words: who leads on goals and assists per 90, how shot volume relates to
scoring, and how teams compare._

## Limitations
Player-level totals only; minutes threshold is a simple rule; no adjustment for league, position or opponent strength.
