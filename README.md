# Hear-Ye

Your listening history, heard visually: an interactive map of how ones Spotify/AppleMusic listening connects, with an overview timeline and yearly recaps. It handles several listeners side by side or mixed, and has a built-in player to sample. Created out of bordem, this little fun project turns your music exports into a digital print.

Try: https://hear-ye.eyobghiday.com

## How it is organized

```
data/raw/spotify/<username>/Streaming_History_Audio_*.json   private: your Spotify export (never committed)
data/processed/<username>/...                                private: cleaned history and built files (never committed)
src/                                                         python code
docs/                                                        public website
docs/data/                                                   web artifact: only what publish.py writes
```

`data/` is gitignored. `docs/data/` is committed on purpose, because it is the only data the website loads.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Request your export by going to spotify.com > Account > Privacy > "Extended streaming history" or [here](https://www.spotify.com/us/account/privacy/https://www.spotify.com/us/account/privacy/) and put the JSON
files in `data/raw/spotify/<username>/`. You can choose any username you'd like (be anonymous - no judging here lol). For Apple music exports refer to this [page]([https://mystats.music/guides/apple-music-history). 
Also don't worry if you children songs  - the algo will fiter out outliers and skewed scores. 

`There's no bad music, just bad litsteners!` - [Batman](https://youtube.com/watch?v=PPQbtDlMXmA&t=88s) the wise or something something [dark-side](https://youtu.be/DsC8jQXRbQE?si=B21a5lX6WqS8eGE9&t=20).

## Build, preview, publish

Run from the project root. With one user folder the user is detected automatically; with several, add
`--user NAME` or `--all`.

```
python src/clean_data.py                         # cleaned play-by-play table (private)
python src/build_network.py                      # artist network + users list (private)
python src/build_recap.py --tz America/Chicago   # yearly recaps (private)
python src/publish.py --user NAME                # copy ONLY the public files into docs/data/
python -m http.server --directory docs           # preview at http://localhost:8000/
```

Then commit and push. GitHub Pages is set to deploy from the `main` branch, `/docs` folder.

## Privacy

`publish.py` writes only `network.json` and `recap.json` per person plus `users.json`. They contain artist names,
hours and plays per year, each artist's top songs and which artists are heard together. They do not contain the
raw export, the play-by-play history, exact timestamps, the busiest listening day or the time zone.
<!-- (unless you pass `--keep-details`). -->

## Contact

Eyob Ghiday - Feel free to [email](mailto:info@eyobghiday.com) me for any feedback or complaints. 