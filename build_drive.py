"""Prepares the Drive CSVs (aggregated_transaction / aggregated_user) for the app.
Usage: python build_drive.py /path/to/folder/with/csvs
"""
import os, sys
import pandas as pd

SRC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(OUT, exist_ok=True)

def clean(df):
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
    df["states"] = df["states"].str.replace("-", " ")
    return df.rename(columns={"states": "state"})

mix = clean(pd.read_csv(os.path.join(SRC, "aggregated_transaction.csv")))
mix = mix.rename(columns={"trans_type": "ptype", "trans_counts": "count"})
mix.to_csv(os.path.join(OUT, "drive_mix.csv"), index=False)

br = clean(pd.read_csv(os.path.join(SRC, "aggregated_user.csv")))
br = br.rename(columns={"user_counts": "users", "percentage": "share"})
br.to_csv(os.path.join(OUT, "drive_brands.csv"), index=False)
print("mix", mix.shape, "brands", br.shape)
