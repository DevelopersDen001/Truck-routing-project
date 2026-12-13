"""Geocoding and truck routing through the HeiGIT / OpenRouteService API."""
import requests
from django.conf import settings

# api.openrouteservice.org was switched off (HTTP 410); the same key works on api.heigit.org
BASE_URL = "https://api.heigit.org"
ROUTES_PER_TRIP = 3
METERS_PER_MILE = 1609.34


class UpstreamError(Exception):
    """A routing / geocoding service failed; the message is safe to show to the user."""


def _check_key():
    key = settings.ORS_API_KEY
    if not key or key.startswith("paste"):
        raise UpstreamError("ORS_API_KEY is not set. Set it in the terminal before starting the server.")


def _json(response, what):
    try:
        return response.json()
    except ValueError:
        raise UpstreamError(f"{what}: HTTP {response.status_code}, reply was not JSON: {response.text[:150]!r}")


def geocode(text):
    """Return [lon, lat] for a place name."""
    _check_key()
    response = requests.get(
        f"{BASE_URL}/pelias/v1/search",
        params={"api_key": settings.ORS_API_KEY, "text": text, "size": 1, "boundary.country": "US,CA"},
        timeout=15,
    )
    if response.status_code >= 400:
        raise UpstreamError(f"Geocoding: HTTP {response.status_code} {response.text[:150]}")

    features = _json(response, "Geocoding").get("features", [])
    if not features:
        raise UpstreamError(f"Could not find location: {text}")
    return features[0]["geometry"]["coordinates"]


def autocomplete(text):
    """City suggestions for the search boxes (labels only)."""
    _check_key()
    response = requests.get(
        f"{BASE_URL}/pelias/v1/autocomplete",
        params={
            "api_key": settings.ORS_API_KEY,
            "text": text,
            "size": 8,
            "boundary.country": "US,CA",
            "layers": "locality,localadmin",
        },
        timeout=8,
    )
    if response.status_code >= 400:
        return []

    features = _json(response, "Autocomplete").get("features", [])
    labels = [feature["properties"]["label"] for feature in features]
    return list(dict.fromkeys(labels))[:6]  # drop duplicates, keep order


def _request(coordinates, alternatives=False, snap=False):
    """Ask for truck (HGV) routes through the given coordinates."""
    body = {"coordinates": coordinates}
    if snap:
        # Let detour points snap to the nearest road at any distance
        body["radiuses"] = [-1] * len(coordinates)
    if alternatives:
        body["alternative_routes"] = {"target_count": ROUTES_PER_TRIP, "share_factor": 0.6, "weight_factor": 1.6}

    response = requests.post(
        f"{BASE_URL}/openrouteservice/v2/directions/driving-hgv/geojson",
        json=body,
        headers={"Authorization": settings.ORS_API_KEY},
        timeout=40,
    )
    if response.status_code == 400:
        return []  # e.g. alternatives are not possible for this trip
    if response.status_code >= 400:
        raise UpstreamError(f"Routing: HTTP {response.status_code} {response.text[:150]}")

    routes = []
    for feature in _json(response, "Routing").get("features", []):
        summary = feature["properties"]["summary"]
        routes.append(
            {
                "coords": feature["geometry"]["coordinates"],
                "distance_mi": summary["distance"] / METERS_PER_MILE,
                "duration_s": summary["duration"],
            }
        )
    return routes


def get_routes(origin, destination):
    """Up to 3 truck routes. If the API returns fewer alternatives, add detours through a side waypoint."""
    routes = _request([origin, destination], alternatives=True)

    mid_x, mid_y = (origin[0] + destination[0]) / 2, (origin[1] + destination[1]) / 2
    delta_x, delta_y = destination[0] - origin[0], destination[1] - origin[1]

    for side in (1, -1, 2, -2):
        if len(routes) >= ROUTES_PER_TRIP:
            break

        # A point pushed sideways from the middle of the straight line between the cities
        detour = [mid_x - delta_y * 0.2 * side, mid_y + delta_x * 0.2 * side]
        try:
            candidates = _request([origin, detour, destination], snap=True)
        except UpstreamError:
            continue  # this detour point failed, try the next one

        for candidate in candidates:
            is_new = all(abs(candidate["distance_mi"] - route["distance_mi"]) > 1 for route in routes)
            if is_new:
                routes.append(candidate)
                break

    if not routes:
        raise UpstreamError("No route found")
    return routes[:ROUTES_PER_TRIP]
