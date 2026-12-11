"""Step 4: build the artist network from how you actually listen.

Run from the project root:
    python src/build_network.py [--gap-min 30] [--min-plays 15] [--top-k 6]

Idea: split your history into listening sessions (a gap of --gap-min minutes
starts a new one). Two artists are connected when they show up in the same
session. Strength is normalized so huge artists don't connect to everything:

    strength(a, b) = shared_sessions / sqrt(sessions_a * sessions_b)

Output: data/processed/network.json  (nodes + links, read by web/index.html).
"""
import argparse
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"
CHUNK = 40  # very long sessions are split so one 8-hour shuffle doesn't link everything


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gap-min", type=int, default=30)
    ap.add_argument("--min-plays", type=int, default=15, help="artists below this are left out")
    ap.add_argument("--top-k", type=int, default=6, help="strongest links kept per artist")
    ap.add_argument("--min-strength", type=float, default=0.05)
    ap.add_argument("--min-shared", type=int, default=5, help="sessions two artists must share")
    args = ap.parse_args()

    df = pd.read_csv(PROCESSED / "listening_history.csv", parse_dates=["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    plays = df["artist"].value_counts()
    keep = set(plays[plays >= args.min_plays].index)
    hours = (df.groupby("artist")["ms_played"].sum() / 3.6e6).round(1)
    df["year"] = df["timestamp"].dt.year
    first_year = df.groupby("artist")["year"].min()
    peak_year = df.groupby(["artist", "year"]).size().reset_index(name="n") \
        .sort_values("n", ascending=False).drop_duplicates("artist").set_index("artist")["year"]

    # sessions: new one whenever the gap since the previous play is large
    gap = df["timestamp"].diff() > pd.Timedelta(minutes=args.gap_min)
    df["session"] = gap.cumsum()

    sessions = []
    for _, g in df.groupby("session"):
        artists = [a for a in g["artist"] if a in keep]
        for i in range(0, len(artists), CHUNK):
            s = set(artists[i:i + CHUNK])
            if len(s) > 1:
                sessions.append(s)

    sess_count, pair_count = Counter(), Counter()
    for s in sessions:
        sess_count.update(s)
        pair_count.update(combinations(sorted(s), 2))

    # normalized strength
    links = []
    for (a, b), n in pair_count.items():
        strength = n / np.sqrt((sess_count[a] + 5) * (sess_count[b] + 5))
        if n >= args.min_shared and strength >= args.min_strength:
            links.append({"source": a, "target": b, "strength": round(float(strength), 3), "shared": n})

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
    nodes = [
        {"id": a, "plays": int(plays[a]), "hours": float(hours[a]),
         "first": int(first_year[a]), "peak": int(peak_year[a])}
        for a in sorted(linked, key=lambda x: -plays[x])
    ]
    out = {"nodes": nodes, "links": links,
           "params": {"gap_min": args.gap_min, "min_plays": args.min_plays, "top_k": args.top_k}}
    (PROCESSED / "network.json").write_text(json.dumps(out, indent=1))

    print(f"Sessions used: {len(sessions):,}")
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


if __name__ == "__main__":
    main()
