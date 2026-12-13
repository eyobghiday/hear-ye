"""Step 2: turn the raw export into one clean table, per user.

Run from the project root:  python src/clean_data.py [--user NAME | --all] [--min-seconds 30]
Reads  data/raw/spotify/<user>/*.json
Writes data/processed/<user>/listening_history.csv and summary.json.
Drops IP address and other sensitive/irrelevant fields.
"""
import argparse
import json

import pandas as pd

from common import BASIC, EXTENDED, add_user_args, load_raw, processed_dir, select_users


def clean(df: pd.DataFrame, min_seconds: int):
    mapping = EXTENDED if "ts" in df.columns else BASIC
    df = df[[c for c in mapping if c in df.columns]].rename(columns=mapping)

    before = len(df)
    df = df[df["artist"].notna() & df["track"].notna()]  # drops podcasts/audiobooks
    music_rows = len(df)

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    df = df.dropna(subset=["timestamp"])
    df = df.drop_duplicates(subset=["timestamp", "artist", "track", "ms_played"])
    df = df[df["ms_played"] >= min_seconds * 1000]
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df, {"raw_rows": before, "music_rows": music_rows, "kept_rows": len(df)}


def run(user, args):
    raw, _ = load_raw(user)
    df, counts = clean(raw, args.min_seconds)

    out = processed_dir(user, create=True)
    df.to_csv(out / "listening_history.csv", index=False)

    summary = {
        "user": user,
        **counts,
        "min_seconds": args.min_seconds,
        "artists": int(df["artist"].nunique()),
        "tracks": int(df[["artist", "track"]].drop_duplicates().shape[0]),
        "albums": int(df["album"].nunique()) if "album" in df else None,
        "hours": round(float(df["ms_played"].sum() / 3.6e6), 1),
        "first_play": df["timestamp"].min().isoformat(),
        "last_play": df["timestamp"].max().isoformat(),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-seconds", type=int, default=30)
    add_user_args(ap)
    args = ap.parse_args()
    for user in select_users(args):
        run(user, args)


if __name__ == "__main__":
    main()
