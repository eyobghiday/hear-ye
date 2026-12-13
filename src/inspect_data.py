"""Step 1: see what your Spotify export actually contains.

Run from the project root:  python src/inspect_data.py [--user NAME | --all]
Safe to paste the output anywhere: it prints no IP addresses.
"""
import argparse

from common import BASIC, EXTENDED, add_user_args, load_raw, select_users

SENSITIVE = {"ip_addr", "ip_addr_decrypted", "user_agent_decrypted", "conn_country"}


def report(user):
    df, files = load_raw(user)
    print(f"\n=== {user} ===")
    print(f"Files read:   {len(files)}")
    print(f"Total rows:   {len(df):,}")

    if "ts" in df.columns:
        fmt, mapping = "extended", EXTENDED
    elif "endTime" in df.columns:
        fmt, mapping = "basic (older export)", BASIC
    else:
        fmt, mapping = "unknown", {}
    print(f"Format:       {fmt}")

    ts_col = "ts" if "ts" in df.columns else "endTime" if "endTime" in df.columns else None
    if ts_col:
        t = df[ts_col].astype(str)
        print(f"Date range:   {t.min()[:10]}  ->  {t.max()[:10]}")

    print("\nColumns (non-empty rows):")
    for col in df.columns:
        flag = "   [sensitive - will be dropped]" if col in SENSITIVE else ""
        print(f"  {col:<40} {df[col].notna().sum():>9,}{flag}")

    artist_col = next((c for c in df.columns if c in ("master_metadata_album_artist_name", "artistName")), None)
    ms_col = next((c for c in df.columns if c in ("ms_played", "msPlayed")), None)
    if artist_col:
        music = df[df[artist_col].notna()]
        print(f"\nMusic rows (artist present): {len(music):,}")
        print(f"Non-music rows (podcasts etc.): {len(df) - len(music):,}")
        print(f"Distinct artists: {music[artist_col].nunique():,}")
        if ms_col:
            print("\nShare of music plays by length:")
            for sec in (5, 15, 30, 60):
                share = (music[ms_col] < sec * 1000).mean() * 100
                print(f"  under {sec:>2}s: {share:5.1f}%")
            print(f"Total listening: {music[ms_col].sum() / 3.6e6:,.0f} hours")

    print("\nUseful fields for later steps:")
    for name in ("skipped", "reason_end", "shuffle", "spotify_track_uri"):
        print(f"  {name:<20} {'yes' if name in df.columns else 'no'}")
    print("  genres               no (not in any Spotify export; enrich later if wanted)")


def main():
    ap = argparse.ArgumentParser()
    add_user_args(ap)
    for user in select_users(ap.parse_args()):
        report(user)


if __name__ == "__main__":
    main()
