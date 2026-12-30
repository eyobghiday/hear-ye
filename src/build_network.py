"""Step 4: build the artist network from how you actually listen.

Run from the project root:
    python src/build_network.py [--user NAME | --all] [--gap-min 30] [--min-plays 15] [--top-k 6]

Idea: split your history into listening sessions (a gap of --gap-min minutes
starts a new one). Two artists are connected when they show up in the same
session. Strength is normalized so huge artists don't connect to everything:

    strength(a, b) = shared_sessions / sqrt((sessions_a + 5) * (sessions_b + 5))

Output: data/processed/network.json
  nodes: id, plays, hours, first/peak year, hy (hours per year), sy (sessions per year),
        tracks (top 10 songs with plays and Spotify track id), albums (top 3 with plays)
  links: source, target, strength, shared, y (shared sessions per year)
The web page uses the per-year numbers for its timeline slider.
"""
import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np
import pandas as pd

from common import add_user_args, processed_dir, select_users, write_users_index

CHUNK = 40  # very long sessions are split so one 8-hour shuffle doesn't link everything


def run(user, args):
    PROCESSED = processed_dir(user)
    print(f"\n=== {user} ===")
    df = pd.read_csv(PROCESSED / "listening_history.csv", parse_dates=["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["year"] = df["timestamp"].dt.year

    plays = df["artist"].value_counts()
    keep = set(plays[plays >= args.min_plays].index)
    hours = (df.groupby("artist")["ms_played"].sum() / 3.6e6).round(1)
    first_year = df.groupby("artist")["year"].min()
    peak_year = df.groupby(["artist", "year"]).size().reset_index(name="n") \
        .sort_values("n", ascending=False).drop_duplicates("artist").set_index("artist")["year"]
    hours_year = (df.groupby(["artist", "year"])["ms_played"].sum() / 3.6e6).round(1)

    # sessions: new one whenever the gap since the previous play is large
    gap = df["timestamp"].diff() > pd.Timedelta(minutes=args.gap_min)
    df["session"] = gap.cumsum()

    sess_count, pair_count = Counter(), Counter()
    sess_y, pair_y = defaultdict(Counter), defaultdict(Counter)
    sessions_used = 0
    for _, g in df.groupby("session"):
        year = int(g["year"].iloc[0])
        artists = [a for a in g["artist"] if a in keep]
        for i in range(0, len(artists), CHUNK):
            s = set(artists[i:i + CHUNK])
            if len(s) < 2:
                continue
            sessions_used += 1
            sess_count.update(s)
            for a in s:
                sess_y[a][year] += 1
            for p in combinations(sorted(s), 2):
                pair_count[p] += 1
                pair_y[p][year] += 1

    links = []
    for (a, b), n in pair_count.items():
        strength = n / np.sqrt((sess_count[a] + 5) * (sess_count[b] + 5))
        if n >= args.min_shared and strength >= args.min_strength:
            links.append({"source": a, "target": b, "strength": round(float(strength), 3),
                          "shared": n, "y": {str(y): c for y, c in sorted(pair_y[(a, b)].items())}})

    # keep only each artist's strongest links (readable graph, smaller file)
    by_node = {}
    for l in links:
        for k in (l["source"], l["target"]):
            by_node.setdefault(k, []).append(l)
    kept = set()
    for k, ls in by_node.items():
        for l in sorted(ls, key=lambda x: -x["strength"])[: args.top_k]:
            kept.add((l["source"], l["target"]))
    links = [l for l in links if (l["source"], l["target"]) in kept]

    linked = {l["source"] for l in links} | {l["target"] for l in links}

    # top songs per artist (with Spotify track id, from the export's track URI)
    sub = df[df["artist"].isin(linked)]
    has_uri = "uri" in sub.columns
    def track_id(series):
        if not has_uri:
            return ""
        ids = series.dropna().astype(str)
        ids = ids[ids.str.startswith("spotify:track:")]
        return ids.mode().iat[0].split(":")[-1] if len(ids) else ""
    agg = sub.groupby(["artist", "track"]).agg(
        plays=("ms_played", "size"),
        id=("uri", track_id) if has_uri else ("ms_played", lambda s: "")).reset_index()
    per_year = {}
    for (a, t, y), n in sub.groupby(["artist", "track", "year"]).size().items():
        per_year.setdefault((a, t), {})[str(y)] = int(n)
    top_tracks = {}
    for a, g in agg.groupby("artist"):
        top = g.sort_values("plays", ascending=False).head(10)
        top_tracks[a] = [{"t": r.track, "p": int(r.plays), "id": r.id, "y": per_year[(a, r.track)]}
                         for r in top.itertuples()]

    # top 3 albums per artist, with plays per year (the export has album names but no album ids)
    top_albums = {}
    if "album" in sub.columns:
        by_album = sub.dropna(subset=["album"]).groupby(["artist", "album"]).size()
        by_album_year = sub.dropna(subset=["album"]).groupby(["artist", "album", "year"]).size()
        album_years = {}
        for (a, al, y), n in by_album_year.items():
            album_years.setdefault((a, al), {})[str(y)] = int(n)
        for a, g in by_album.groupby(level=0):
            top = g.droplevel(0).sort_values(ascending=False).head(3)
            top_albums[a] = [{"al": al, "p": int(n), "y": album_years[(a, al)]} for al, n in top.items()]

    nodes = []
    for a in sorted(linked, key=lambda x: -plays[x]):
        nodes.append({"id": a, "plays": int(plays[a]), "hours": float(hours[a]),
                      "first": int(first_year[a]), "peak": int(peak_year[a]),
                      "hy": {str(y): float(h) for y, h in hours_year[a].items()},
                      "sy": {str(y): c for y, c in sorted(sess_y[a].items())},
                      "tracks": top_tracks.get(a, []),
                      "albums": top_albums.get(a, [])})

    out = {"years": sorted(int(y) for y in df["year"].unique()),
           "nodes": nodes, "links": links,
           "params": {"gap_min": args.gap_min, "min_plays": args.min_plays, "top_k": args.top_k}}
    (PROCESSED / "network.json").write_text(json.dumps(out, separators=(",", ":")))

    print(f"Sessions used: {sessions_used:,}")
    print(f"Artists considered (>= {args.min_plays} plays): {len(keep):,}")
    print(f"Nodes: {len(nodes):,}   Links: {len(links):,}")
    print("\nStrongest connections in YOUR listening:")
    for l in sorted(links, key=lambda x: -x["strength"])[:15]:
        print(f"  {l['source']}  <->  {l['target']}   {l['strength']:.2f}  ({l['shared']} sessions)")
    print("\nMost connected artists:")
    deg = Counter()
    for l in links:
        deg[l["source"]] += 1
        deg[l["target"]] += 1
    for a, d in deg.most_common(10):
        print(f"  {a}: {d} links")


def main():
    ap = argparse.ArgumentParser()
    add_user_args(ap)
    ap.add_argument("--gap-min", type=int, default=30)
    ap.add_argument("--min-plays", type=int, default=15, help="artists below this are left out")
    ap.add_argument("--top-k", type=int, default=6, help="strongest links kept per artist")
    ap.add_argument("--min-strength", type=float, default=0.05)
    ap.add_argument("--min-shared", type=int, default=5, help="sessions two artists must share")
    args = ap.parse_args()
    for user in select_users(args):
        run(user, args)
    write_users_index()


if __name__ == "__main__":
    main()
