# Mumbai Field Guide

Installable GitHub Pages web app optimized for iPhone-sized screens.

## Features

- Mumbai map with eateries, sights, religious places, your home base, metro lines, and Mumbai local lines
- Live location marker with nearest overall, metro, and local station suggestions
- Local custom-place creation by tapping the map or using current location
- One-day planning lists stored in `localStorage`
- PWA manifest and service worker so the site can be added to the iPhone home screen

## Run locally

```bash
cd /Users/yash/mumbai-map
python3 scripts/prepare_data.py
python3 -m http.server 8000
```

Open `http://localhost:8000`.

## Data workflow

1. Update `data/mumbai_master_places_pipe.csv` when the source list changes.
2. Run `python3 scripts/geocode_places.py` if you want a new geocoding pass.
3. Run `python3 scripts/prepare_data.py` to regenerate frontend data.

## Notes

- Base places are stored in generated JSON files under `data/`.
- User-added places and day plans are stored only in the browser on that device.
- Distance values are planning estimates, not turn-by-turn routing distances.
- The app is a hosted PWA, not a native iOS App Store build.
