"""Shared loading helpers. Handles both Spotify export formats."""
import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "spotify"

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


def load_raw(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Read every streaming-history JSON file under raw_dir into one DataFrame."""
    files = sorted(
        p for p in raw_dir.rglob("*.json")
        if "streaming" in p.name.lower() or "history" in p.name.lower()
    )
    if not files:
        raise SystemExit(f"No Spotify JSON files found in {raw_dir}")
    frames = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list) and data:
            frames.append(pd.DataFrame(data).dropna(axis=1,how="all"))
    return pd.concat(frames, ignore_index=True), files
