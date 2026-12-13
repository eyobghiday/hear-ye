"""Shared helpers: users, paths and loading. Handles both Spotify export formats.

Layout (one folder per person):
    data/raw/spotify/<username>/Streaming_History_Audio_*.json
    data/processed/<username>/...        (built by the scripts)
    data/processed/users.json            (list of users the web page can show)
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = ROOT / "data" / "raw" / "spotify"
PROCESSED_ROOT = ROOT / "data" / "processed"

# Extended streaming history (ts, master_metadata_*) -> our column names
EXTENDED = {
    "ts": "timestamp",
    "master_metadata_album_artist_name": "artist",
    "master_metadata_track_name": "track",
    "master_metadata_album_album_name": "album",
    "spotify_track_uri": "uri",
    "ms_played": "ms_played",
    "skipped": "skipped",
    "reason_start": "reason_start",
    "reason_end": "reason_end",
    "shuffle": "shuffle",
    "platform": "platform",
}

# Older account-data export (endTime, artistName, ...)
BASIC = {
    "endTime": "timestamp",
    "artistName": "artist",
    "trackName": "track",
    "msPlayed": "ms_played",
}


# ---------------------------------------------------------------- users
def list_users():
    """Folder names under data/raw/spotify/ that contain Spotify JSON files."""
    if not RAW_ROOT.exists():
        return []
    return sorted(
        p.name for p in RAW_ROOT.iterdir()
        if p.is_dir() and not p.name.startswith(".") and any(p.rglob("*.json"))
    )


def add_user_args(ap):
    ap.add_argument("--user", help="folder name under data/raw/spotify/ (auto-detected if there is only one)")
    ap.add_argument("--all", action="store_true", help="run for every user folder")


def select_users(args):
    users = list_users()
    if not users:
        raise SystemExit("No user folders found. Put each person's export in "
                         "data/raw/spotify/<username>/")
    if args.all:
        return users
    if args.user:
        if args.user not in users:
            raise SystemExit(f"Unknown user '{args.user}'. Found: {', '.join(users)}")
        return [args.user]
    if len(users) == 1:
        return users
    raise SystemExit(f"Several users found ({', '.join(users)}). Use --user NAME or --all.")


def raw_dir(user):
    return RAW_ROOT / user


def processed_dir(user, create=False):
    d = PROCESSED_ROOT / user
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def write_users_index():
    """List every user that has a built network, so the web page can offer a switcher."""
    users = [u for u in list_users() if (PROCESSED_ROOT / u / "network.json").exists()]
    PROCESSED_ROOT.mkdir(parents=True, exist_ok=True)
    (PROCESSED_ROOT / "users.json").write_text(json.dumps({"users": [{"id": u} for u in users]}))


# ---------------------------------------------------------------- loading
def load_raw(user):
    """Read every streaming-history JSON file in one user's folder into a DataFrame."""
    folder = raw_dir(user)
    files = sorted(
        p for p in folder.rglob("*.json")
        if "streaming" in p.name.lower() or "history" in p.name.lower()
    )
    if not files:
        raise SystemExit(f"No Spotify JSON files found in {folder}")
    frames = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list) and data:
            frames.append(pd.DataFrame(data).dropna(axis=1, how="all"))
    return pd.concat(frames, ignore_index=True), files
