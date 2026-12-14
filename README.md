# Hear-Ye

Your listening history, heard visually.

This little fun project turns personal Spotify exports into a map of how your taste connects, with a
timeline, a yearly recap, and links to your songs.

Check it out live on: https://hear-ye.eyobghiday.com

## Setup
You'll need to request `Spotify` data first. Go to your [Account page](accounts.spotify.com) in a web browser, open Privacy Settings, scroll to Download your data, select the package(s) you want (only the listening data is enough), and click Request data. 
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Data layout (one folder per person)

```
data/raw/spotify/<username>/Streaming_History_Audio_*.json     <- you put these here
data/processed/<username>/...                                  <- the scripts build these
data/processed/users.json                                      <- list of users for the page
```

Request exports at spotify.com > Account > Privacy > "Extended streaming history".

## Steps

Run from the project root. With one user folder the user is detected automatically;
with several, add `--user NAME` or `--all`.

```
python src/inspect_data.py --all      
python src/clean_data.py --all      
python src/build_network.py --all    
python src/build_recap.py --all --tz America/Chicago
python -m http.server           
```

You can then open http://localhost:8000/ With more than one user the page shows a tab per person plus a **Mix** tab that combines
everyone (circles split by who listens). Switching tabs does not reload the page.

## Privacy

Everything under `data/` is gitignored. Only publish derived, aggregated files
after checking them.

## Contact

Eyob Ghiday - Feel free to [email](mailto:eyobghiday1@gmail.com) for any feedback or complaints. 