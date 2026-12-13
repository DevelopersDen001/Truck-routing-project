"""API endpoints."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services import risk, weather
from .services.demo import Storm
from .services.recommend import recommend, suggest_departure, summarize
from .services.routing import UpstreamError, autocomplete, geocode, get_routes
from .services.sampling import sample

# Alternative departures to score: now .. +24 h every 3 h (same forecast, so no extra API calls)
DEPARTURE_SHIFTS_H = range(0, 25, 3)
HEATMAP_HOURS = 48
MAX_HEATMAP_POINTS = 150


def _risk_at(forecast, lat, lng, when, hours_after_departure, load_lb, storm):
    """(wind, rain, snow, level, reasons) at one place and time, optionally with the demo storm added."""
    wind, rain, snow = weather.at(forecast, when)
    if storm:
        extra_wind, extra_snow = storm.delta(lat, lng, hours_after_departure)
        wind += extra_wind
        snow += extra_snow
    level, reasons = risk.checkpoint_level(wind, rain, snow, load_lb)
    return wind, rain, snow, level, reasons


def analyze_route(route_id, route, departure, load_lb, interval, storm):
    checkpoints = sample(route["coords"], route["duration_s"], interval)
    forecasts = weather.fetch(
        [(c["lat"], c["lng"]) for c in checkpoints],
        departure,
        departure + timedelta(hours=24, seconds=route["duration_s"]),
    )

    # Score every candidate departure; shift 0 is the one the user asked for
    options = []
    requested = None
    for shift in DEPARTURE_SHIFTS_H:
        scored = []
        for checkpoint, forecast in zip(checkpoints, forecasts):
            hours = shift + checkpoint["eta_s"] / 3600
            when = departure + timedelta(hours=hours)
            scored.append(
                _risk_at(forecast, checkpoint["lat"], checkpoint["lng"], when, hours, load_lb, storm)
            )

        levels = [{"level": s[3], "span": c["span"]} for s, c in zip(scored, checkpoints)]
        options.append({"shift_h": shift, "summary": summarize(levels)})
        if shift == 0:
            requested = scored

    # Fill in the details the map and cards show for the requested departure
    for checkpoint, forecast, (wind, rain, snow, level, reasons) in zip(checkpoints, forecasts, requested):
        utc_offset, tz_name = weather.local_info(forecast)
        arrival = departure + timedelta(seconds=checkpoint.pop("eta_s"))
        local_arrival = arrival + timedelta(seconds=utc_offset)
        checkpoint.update(
            eta=arrival.isoformat(),
            eta_local=local_arrival.strftime("%a %b %d, %I:%M %p ") + tz_name,
            wind=round(wind, 1),
            rain=round(rain, 2),
            snow=round(snow, 2),
            level=level,
            level_name=risk.NAMES[level],
            reasons=reasons,
        )

    # Keep the response small: at most ~1500 points per polyline
    step = max(1, len(route["coords"]) // 1500)
    return {
        "id": route_id,
        "coords": route["coords"][::step] + [route["coords"][-1]],
        "distance_mi": round(route["distance_mi"], 1),
        "duration_min": round(route["duration_s"] / 60),
        "arrival": checkpoints[-1]["eta"],
        "arrival_local": checkpoints[-1]["eta_local"],
        "summary": options[0]["summary"],
        "options": options,
        "checkpoints": checkpoints,
    }


def build_heatmap(raw_routes, departure, load_lb, storm):
    """Risk on a grid around the routes for each of the next 48 hours (one weather call serves all hours)."""
    grid = {}
    for route in raw_routes:
        for c in sample(route["coords"], route["duration_s"], 50):
            # The route point plus four neighbours to widen the corridor
            for d_lat, d_lng in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.3), (0, -0.3)):
                grid[(round(c["lat"] + d_lat, 1), round(c["lng"] + d_lng, 1))] = True

    points = list(grid)
    if len(points) > MAX_HEATMAP_POINTS:
        stride = -(-len(points) // MAX_HEATMAP_POINTS)  # ceiling division
        points = points[::stride]

    forecasts = weather.fetch(points, departure, departure + timedelta(hours=HEATMAP_HOURS))
    frames = []
    for hour in range(HEATMAP_HOURS):
        when = departure + timedelta(hours=hour)
        frames.append(
            [
                _risk_at(forecast, lat, lng, when, hour, load_lb, storm)[3]
                for (lat, lng), forecast in zip(points, forecasts)
            ]
        )
    return {"points": [[lat, lng] for lat, lng in points], "frames": frames}


def _parse_request(data):
    """Validate the POST body. Returns (load_lb, interval, departure) or raises ValueError."""
    try:
        load_lb = float(data["load_lb"])
        interval = int(data.get("interval_miles", 25))
        departure = datetime.fromisoformat(str(data["departure_time"]).replace("Z", "+00:00"))
        if departure.tzinfo is None:
            departure = departure.replace(tzinfo=timezone.utc)
        valid = interval in (10, 25, 50) and 0 < load_lb <= 120_000 and data["origin"] and data["destination"]
    except (KeyError, TypeError):
        raise ValueError("Invalid input")
    if not valid:
        raise ValueError("Invalid input")
    return load_lb, interval, departure


@api_view(["POST"])
def analyze(request):
    data = request.data
    try:
        load_lb, interval, departure = _parse_request(data)
    except ValueError:
        return Response({"error": "Invalid input"}, status=400)

    try:
        raw_routes = get_routes(geocode(data["origin"]), geocode(data["destination"]))

        storm = None
        if data.get("demo"):
            first = raw_routes[0]
            middle = first["coords"][len(first["coords"]) // 2]
            storm = Storm(middle, peak_h=first["duration_s"] / 7200)  # peaks when the truck is halfway

        with ThreadPoolExecutor(max_workers=4) as pool:
            heatmap_job = pool.submit(build_heatmap, raw_routes, departure, load_lb, storm)
            routes = list(
                pool.map(
                    lambda item: analyze_route(item[0], item[1], departure, load_lb, interval, storm),
                    enumerate(raw_routes),
                )
            )
            heatmap = heatmap_job.result()
    except (UpstreamError, requests.RequestException) as error:
        return Response({"error": f"Upstream service error: {error}"}, status=502)

    best, reason = recommend(routes)
    return Response(
        {
            "routes": routes,
            "recommended_id": best["id"],
            "reason": reason,
            "suggestion": suggest_departure(routes, best),
            "demo": storm is not None,
            "heat": heatmap,
        }
    )


@api_view(["GET"])
def suggest(request):
    """City suggestions for the search boxes."""
    query = request.query_params.get("q", "").strip()
    if len(query) < 3:
        return Response([])
    try:
        return Response(autocomplete(query))
    except (UpstreamError, requests.RequestException):
        return Response([])
