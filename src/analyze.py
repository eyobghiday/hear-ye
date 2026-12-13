"""Step 3: basic stats from the cleaned history.

Run from the project root:  python src/analyze.py [--tz America/Chicago] [--user NAME | --all]
Prints a summary and writes data/processed/stats.json.
Timestamps are stored in UTC; --tz converts them so "hour of day" is YOUR hour.
"""
import argparse
import json

import pandas as pd

from common import add_user_args, processed_dir, select_users


def top(df, cols, n=15):
    g = df.groupby(cols).agg(plays=("ms_played", "size"), ms=("ms_played", "sum"))
    g["hours"] = (g["ms"] / 3.6e6).round(1)
    return g.sort_values("ms", ascending=False).head(n).drop(columns="ms").reset_index()


def run(user, args):
    PROCESSED = processed_dir(user)
    print(f"\n=== {user} ===")
    df = pd.read_csv(PROCESSED / "listening_history.csv", parse_dates=["timestamp"])
    df["timestamp"] = df["timestamp"].dt.tz_convert(args.tz)
    df["year"] = df["timestamp"].dt.year
    df["hour"] = df["timestamp"].dt.hour
    df["weekday"] = df["timestamp"].dt.day_name()

    by_year = df.groupby("year").agg(
        plays=("ms_played", "size"),
        hours=("ms_played", lambda s: round(s.sum() / 3.6e6, 1)),
        artists=("artist", "nunique"),
    ).reset_index()
    by_hour = df.groupby("hour").size().reindex(range(24), fill_value=0)
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    by_day = df.groupby("weekday").size().reindex(order, fill_value=0)

    # Top artist per year: shows how your taste moves
    top_per_year = {
        int(y): top(g, ["artist"], 5)["artist"].tolist() for y, g in df.groupby("year")
    }

    stats = {
        "timezone": args.tz,
        "top_artists": top(df, ["artist"]).to_dict("records"),
        "top_tracks": top(df, ["artist", "track"]).to_dict("records"),
        "top_albums": top(df, ["artist", "album"]).to_dict("records"),
        "by_year": by_year.to_dict("records"),
        "by_hour": by_hour.to_dict(),
        "by_weekday": by_day.to_dict(),
        "top_artists_per_year": top_per_year,
    }
    (PROCESSED / "stats.json").write_text(json.dumps(stats, indent=2, default=int))

    print("TOP ARTISTS (by hours)")
    print(top(df, ["artist"], 10).to_string(index=False))
    print("\nTOP TRACKS")
    print(top(df, ["artist", "track"], 10).to_string(index=False))
    print("\nBY YEAR")
    print(by_year.to_string(index=False))
    print("\nTOP 5 ARTISTS EACH YEAR")
    for y, names in top_per_year.items():
        print(f"  {y}: {', '.join(names)}")
    print("\nPLAYS BY HOUR (local)")
    peak = by_hour.max()
    for h, v in by_hour.items():
        print(f"  {h:02d}  {'#' * int(30 * v / peak)} {v}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tz", default="America/Chicago", help="your local timezone")
    add_user_args(ap)
    args = ap.parse_args()
    for user in select_users(args):
        run(user, args)


if __name__ == "__main__":
    main()
