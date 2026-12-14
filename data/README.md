# Data

Use a football player statistics dataset with goals, assists, shots, minutes and passing data, for example an
FBref-based player stats dataset for a league season on Kaggle (search "FBref player stats"). It can be one merged
CSV or several CSVs (standard, shooting, passing) that share player and team columns.

Place the CSV files in this folder. If your dataset uses different column names, add them to `COLUMN_SYNONYMS`
at the top of `src/football_analysis.py`. CSVs are not committed (see `.gitignore`); follow the dataset's licence.
