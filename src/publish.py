"""Step 6: export the PUBLIC data for the website.

Run from the project root:
    python src/publish.py --user NAME [--user NAME2 ...]      (or --all)

Reads   data/processed/<user>/network.json and recap.json     (your private working folder)
Writes  docs/data/users.json
        docs/data/<user>/network.json and recap.json           (the only data GitHub Pages serves)

Nothing else is ever copied: not the raw exports, not the cleaned play-by-play history. The exact day of
your busiest listening and your time zone are removed unless you pass --keep-details.
Publishing is explicit: with more than one user you must say who (--user or --all).
"""
import argparse
import json
import re
import shutil

from common import PROCESSED_ROOT, ROOT, list_users

OUT = ROOT / "docs" / "data"
FILES = ("network.json", "recap.json")  # the only file names that can ever be published


def public_recap(recap, keep_details):
    keep_details = 1
    if keep_details:
        return recap
    recap.pop("tz", None)
    for view in recap.get("views", {}).values():
        view.pop("busiest_day", None)
    return recap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", action="append", help="user to publish (repeat for several)")
    ap.add_argument("--all", action="store_true", help="publish every user that has a built network")
    ap.add_argument("--keep-details", action="store_true", help="keep busiest day and time zone in the recap")
    args = ap.parse_args()

    ready = [u for u in list_users() if (PROCESSED_ROOT / u / "network.json").exists()]
    if not ready:
        raise SystemExit("Nothing to publish yet. Run clean_data.py, build_network.py and build_recap.py first.")
    if args.all:
        chosen = ready
    elif args.user:
        missing = [u for u in args.user if u not in ready]
        if missing:
            raise SystemExit(f"Not built yet: {', '.join(missing)}. Ready: {', '.join(ready)}")
        chosen = args.user
    elif len(ready) == 1:
        chosen = ready
    else:
        raise SystemExit(f"Several users are ready ({', '.join(ready)}). Choose who to publish: --user NAME or --all")

    if OUT.exists():
        shutil.rmtree(OUT)  # only ever docs/data, which this script owns
    OUT.mkdir(parents=True)

    warnings = []
    print("Publishing to docs/data/ :")
    for user in chosen:
        dest = OUT / user
        dest.mkdir()
        src = PROCESSED_ROOT / user
        for name in FILES:
            f = src / name
            if not f.exists():
                print(f"  {user}/{name}: missing, skipped" + ("  (the Recap button will be hidden)" if name == "recap.json" else ""))
                continue
            data = json.loads(f.read_text())
            if name == "recap.json":
                data = public_recap(data, args.keep_details)
            text = json.dumps(data, separators=(",", ":"))
            (dest / name).write_text(text)
            if re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text) or re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", text):
                warnings.append(f"{user}/{name} contains something that looks like a timestamp or IP address")
            print(f"  {user}/{name}: {len(text) / 1024:.0f} KB")
    (OUT / "users.json").write_text(json.dumps({"users": [{"id": u} for u in chosen]}))

    net = json.loads((OUT / chosen[0] / "network.json").read_text())
    print(f"\nPublic: artist names, hours and plays per year, each artist's top songs, who listens alongside whom.")
    print(f"Not public: raw exports, play-by-play history, IP addresses, exact timestamps"
          + ("." if args.keep_details else ", busiest day, time zone."))
    print(f"Years covered: {net['years'][0]}-{net['years'][-1]}.  Review docs/data/ before you commit it.")
    for w in warnings:
        print("WARNING:", w)


if __name__ == "__main__":
    main()
