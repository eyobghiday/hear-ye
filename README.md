# Hear-Ye

Your listening history, heard differently.

Turns a personal Spotify export into a map of how your taste connects.

## Setup

```
pip install -r requirements.txt
```

Put your Spotify `Streaming_History_Audio_*.json` files in `data/raw/spotify/`
(request them at spotify.com > Account > Privacy > "Extended streaming history").

## Steps

1. `python src/inspect_data.py`  - see what your export contains
2. `python src/clean_data.py`    - build `data/processed/listening_history.csv`
3. Next: stats, then the co-listening artist network, then a D3 page in `web/`

## Server Tips
Rerun the network build and start a local server from the project root:
```
python src/build_network.py
python -m http.server
```
Open http://localhost:8000/web/ in your browser. 

```
Ctrl+C to kill any active servers running.
Restart it: from the hear-ye folder with (.venv) active:
python -m http.server
```

If it says "Address already in use": an old server is still holding the port. Free it with:
```
lsof -ti :8000 | xargs kill
Or skip that and use a different port: python -m http.server 8001, 
``` 
then open http://localhost:8001/web/.

## Privacy

Raw data and the processed history are gitignored. Only publish derived,
aggregated files (e.g. artist play counts and connection strengths) after
checking them.
