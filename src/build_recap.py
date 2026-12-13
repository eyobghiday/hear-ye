"""Step 5: summaries for the page's Recap card (one per year, plus all time).

Run from the project root:  python src/build_recap.py [--tz America/Chicago] [--user NAME | --all]
Writes data/processed/<user>/recap.json, and with --all also data/processed/_mix/recap.json
(everyone combined, used by the page's Mix tab).
Years match the network timeline (UTC); hour-of-day uses --tz so it is YOUR clock.
"""
import argparse
import json

import pandas as pd

from common import PROCESSED_ROOT, add_user_args, list_users, processed_dir, select_users


def track_id(series):
    ids = series.dropna().astype(str)
    ids = ids[ids.str.startswith("spotify:track:")]
    return ids.mode().iat[0].split(":")[-1] if len(ids) else ""


def summarize(sub, first_year, year=None):
    ms = sub["ms_played"]
    arts = sub.groupby("artist").agg(ms=("ms_played", "sum"), plays=("ms_played", "size")) \
        .sort_values("ms", ascending=False).head(8)
    trk = sub.groupby(["artist", "track"]).agg(plays=("ms_played", "size"), id=("uri", track_id)) \
        .reset_index().sort_values("plays", ascending=False).head(5)
    by_day = sub.groupby("day")["ms_played"].sum()
    out = {
        "hours": round(float(ms.sum() / 3.6e6), 1),
        "plays": int(len(sub)),
        "artists": int(sub["artist"].nunique()),
        "tracks": int(sub[["artist", "track"]].drop_duplicates().shape[0]),
        "new_artists": int((first_year[sub["artist"].unique()] == year).sum()) if year else None,
        "top_artists": [{"a": a, "h": round(float(r.ms / 3.6e6), 1), "p": int(r.plays)} for a, r in arts.iterrows()],
        "top_tracks": [{"t": r.track, "a": r.artist, "p": int(r.plays), "id": r.id} for r in trk.itertuples()],
        "by_hour": sub.groupby("hour").size().reindex(range(24), fill_value=0).astype(int).tolist(),
        "busiest_day": {"d": by_day.idxmax(), "h": round(float(by_day.max() / 3.6e6), 1)} if len(by_day) else None,
    }
    return out


def prep(df, tz):
    """Add the year / local hour / local day columns the summaries need."""
    if "uri" not in df.columns:
        df["uri"] = None
    local = df["timestamp"].dt.tz_convert(tz)
    df["year"] = df["timestamp"].dt.year
    df["hour"] = local.dt.hour
    df["day"] = local.dt.strftime("%Y-%m-%d")
    return df


def build_views(df):
    first_year = df.groupby("artist")["year"].min()
    views = {"all": summarize(df, first_year)}
    for y in sorted(df["year"].unique()):
        views[str(int(y))] = summarize(df[df["year"] == y], first_year, int(y))
    return views


def write_recap(out_dir, tz, views, label):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "recap.json").write_text(json.dumps({"tz": tz, "views": views}, separators=(",", ":")))
    print(f"\n=== {label} ===")
    for k, v in views.items():
        print(f"{k:>5}: {v['hours']:>7} h  {v['plays']:>6} plays  {v['artists']:>5} artists  "
              f"top: {v['top_artists'][0]['a'] if v['top_artists'] else '-'}")


def run(user, args):
    df = pd.read_csv(processed_dir(user) / "listening_history.csv", parse_dates=["timestamp"])
    write_recap(processed_dir(user), args.tz, build_views(prep(df, args.tz)), user)


def run_mix(args):
    """Combined recap across everyone who has a cleaned history (data/processed/_mix/)."""
    frames = []
    for u in list_users():
        f = processed_dir(u) / "listening_history.csv"
        if f.exists():
            frames.append(pd.read_csv(f, parse_dates=["timestamp"]))
    if len(frames) > 1:
        df = prep(pd.concat(frames, ignore_index=True), args.tz)
        write_recap(PROCESSED_ROOT / "_mix", args.tz, build_views(df), "mix (everyone combined)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tz", default="America/Chicago", help="your local timezone")
    add_user_args(ap)
    args = ap.parse_args()
    for user in select_users(args):
        run(user, args)
    if args.all:
        run_mix(args)


if __name__ == "__main__":
    main()
