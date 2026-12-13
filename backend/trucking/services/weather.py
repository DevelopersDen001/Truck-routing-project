"""Hourly forecasts from Open-Meteo (free, no API key)."""
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests
from django.core.cache import cache

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_VARIABLES = "wind_speed_10m,rain,showers,snowfall"
CACHE_SECONDS = 30 * 60
MAX_ATTEMPTS = 3


def _get_chunk(params):
    """One batched Open-Meteo request, cached and retried when the service is slow."""
    cache_key = "om:" + hashlib.md5(json.dumps(params, sort_keys=True).encode()).hexdigest()
    data = cache.get(cache_key)
    if data is not None:
        return data

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(FORECAST_URL, params=params, timeout=40)
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(1.5 * attempt)

    data = response.json()
    data = data if isinstance(data, list) else [data]  # a single location comes back as a dict
    cache.set(cache_key, data, CACHE_SECONDS)
    return data


def fetch(points, start, end, chunk_size=40):
    """Hourly forecast for [(lat, lng), ...] covering start..end. Chunks run in parallel."""

    def fetch_chunk(chunk):
        return _get_chunk(
            {
                "latitude": ",".join(f"{lat:.3f}" for lat, _ in chunk),
                "longitude": ",".join(f"{lng:.3f}" for _, lng in chunk),
                "hourly": HOURLY_VARIABLES,
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                # Local-time arrays plus utc_offset_seconds. Dates are padded by a day
                # so the UTC window is always covered whatever the local offset is.
                "timezone": "auto",
                "start_date": (start - timedelta(days=1)).date().isoformat(),
                "end_date": (end + timedelta(days=1)).date().isoformat(),
            }
        )

    chunks = [points[i : i + chunk_size] for i in range(0, len(points), chunk_size)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return [location for result in pool.map(fetch_chunk, chunks) for location in result]


def at(location, when):
    """(wind_mph, rain_in_per_hr, snow_in_per_hr) for the forecast hour nearest `when` (aware UTC datetime)."""
    hourly = location["hourly"]
    offset = timedelta(seconds=location.get("utc_offset_seconds", 0))
    first_hour_utc = datetime.fromisoformat(hourly["time"][0]).replace(tzinfo=timezone.utc) - offset

    index = round((when - first_hour_utc).total_seconds() / 3600)
    index = max(0, min(index, len(hourly["time"]) - 1))

    wind = hourly["wind_speed_10m"][index] or 0
    rain = (hourly["rain"][index] or 0) + (hourly["showers"][index] or 0)
    snow = hourly["snowfall"][index] or 0
    return wind, rain, snow


def local_info(location):
    """(utc_offset_seconds, timezone abbreviation) of a forecast location."""
    return location.get("utc_offset_seconds", 0), location.get("timezone_abbreviation", "")
