#!/usr/bin/env python3
"""Populate a local geocode cache for Mumbai places using Nominatim."""

from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE_CSVS = [
    ROOT / "data" / "mumbai_master_places_pipe.csv",
    ROOT / "data" / "mumbai_added_places_pipe.csv",
    ROOT / "data" / "mumbai_image_places_pipe.csv",
]
GEOCODE_CACHE = ROOT / "data" / "geocode-cache.json"

USER_AGENT = "yash-mumbai-map/1.0 (local planning map)"


HOME = {
    "name": "Kabra Prarthana",
    "area": "Gulmohar Road / MHADA Colony Juhu / Vile Parle West",
}


MANUAL_QUERIES = {
    "Kabra Prarthana": [
        "Kabra Prarthana Gulmohar Road Juhu Vile Parle West Mumbai Maharashtra India",
        "Kabra Prarthana Juhu Mumbai Maharashtra India",
        "Kabra Prarthana Vile Parle West Mumbai Maharashtra India",
    ],
    "Juhu Beach": ["Juhu Beach Mumbai Maharashtra India"],
    "Juhu Beach Kayaking": ["Juhu Beach Mumbai Maharashtra India"],
    "Kala Ghoda": ["Kala Ghoda Mumbai Maharashtra India"],
    "Chor Bazaar": ["Chor Bazaar Mumbai Maharashtra India"],
    "Kanheri Caves": ["Kanheri Caves Mumbai Maharashtra India"],
    "Elephanta Caves": ["Elephanta Caves Mumbai Maharashtra India"],
    "Sanjay Gandhi National Park": ["Sanjay Gandhi National Park Mumbai Maharashtra India"],
}


def fetch_json(url: str) -> list[dict]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def geocode_query(query: str) -> dict | None:
    encoded = urllib.parse.urlencode(
        {
            "q": query,
            "format": "jsonv2",
            "limit": 1,
            "countrycodes": "in",
        }
    )
    url = f"https://nominatim.openstreetmap.org/search?{encoded}"
    results = fetch_json(url)
    if not results:
        return None
    result = results[0]
    return {
        "query": query,
        "lat": float(result["lat"]),
        "lng": float(result["lon"]),
        "display_name": result.get("display_name"),
        "source": "geocoded-nominatim",
    }


def load_cache() -> dict:
    if GEOCODE_CACHE.exists():
        return json.loads(GEOCODE_CACHE.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict) -> None:
    GEOCODE_CACHE.write_text(json.dumps(cache, indent=2, sort_keys=True), encoding="utf-8")


def candidate_queries(name: str, area: str) -> list[str]:
    if name in MANUAL_QUERIES:
        return MANUAL_QUERIES[name]
    return [
        f"{name}, {area}, Mumbai, Maharashtra, India",
        f"{name}, Mumbai, Maharashtra, India",
        f"{area}, Mumbai, Maharashtra, India",
    ]


def load_source_rows() -> list[tuple[str, str]]:
    seen = set()
    rows: list[tuple[str, str]] = []
    for path in SOURCE_CSVS:
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle, delimiter="|")
            for row in reader:
                name = (row.get("Name") or "").strip()
                area = (row.get("Area/Address") or "").strip()
                if not name:
                    continue
                normalized = name.lower()
                if normalized in seen:
                    continue
                seen.add(normalized)
                rows.append((name, area))
    return rows


def main() -> None:
    cache = load_cache()

    entries = [(HOME["name"], HOME["area"])]
    entries.extend(load_source_rows())

    total = len(entries)
    for index, (name, area) in enumerate(entries, start=1):
        if name in cache and cache[name].get("lat") is not None and cache[name].get("lng") is not None:
            print(f"[{index}/{total}] cached: {name}")
            continue

        print(f"[{index}/{total}] geocoding: {name}")
        result = None
        for query in candidate_queries(name, area):
            try:
                result = geocode_query(query)
            except Exception as exc:  # pragma: no cover - network path
                print(f"  query failed: {query} :: {exc}")
                time.sleep(1.2)
                continue
            if result:
                break
            time.sleep(1.1)

        if result:
            cache[name] = result
            print(f"  -> {result['lat']:.6f}, {result['lng']:.6f}")
        else:
            cache[name] = {
                "query": None,
                "lat": None,
                "lng": None,
                "display_name": None,
                "source": "unresolved",
            }
            print("  -> unresolved")

        save_cache(cache)
        time.sleep(1.1)


if __name__ == "__main__":
    main()
