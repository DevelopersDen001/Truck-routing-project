"""Rank routes and suggest a better departure time."""


def summarize(checkpoints):
    """Miles at each risk level plus the distance-weighted average risk."""
    miles = {level: 0.0 for level in range(1, 6)}
    for checkpoint in checkpoints:
        miles[checkpoint["level"]] += checkpoint["span"]

    total = sum(miles.values()) or 1
    average = sum(level * mi for level, mi in miles.items()) / total
    return {
        "low_mi": round(miles[1], 1),
        "moderate_mi": round(miles[2], 1),
        "high_mi": round(miles[3], 1),
        "severe_mi": round(miles[4], 1),
        "no_travel_mi": round(miles[5], 1),
        "avg_risk": round(average, 2),
    }


def sort_key(route):
    """No Travel is a gate, then the brief's order: Severe miles, High miles, average risk, duration."""
    s = route["summary"]
    return (s["no_travel_mi"], s["severe_mi"], s["high_mi"], s["avg_risk"], route["duration_min"])


def recommend(routes):
    """Return (best_route, explanation)."""
    best = min(routes, key=sort_key)
    s = best["summary"]

    if s["no_travel_mi"] > 0:
        return best, "Every route hits No Travel weather at this departure time. Consider departing later."

    others = [route for route in routes if route is not best]
    if not others:
        return best, "Only one route was available."

    runner_up = min(others, key=sort_key)["summary"]
    return best, (
        f"Route {best['id'] + 1}: {s['severe_mi']} Severe / {s['high_mi']} High miles vs "
        f"{runner_up['severe_mi']} / {runner_up['high_mi']} on the next-best route."
    )


def suggest_departure(routes, best):
    """Best (route, departure shift) over the next 24 h, reusing the same forecast.

    Returns None when leaving now is already the safest option.
    """

    def key(route_id, option):
        s = option["summary"]
        trip_minutes = option["shift_h"] * 60 + routes[route_id]["duration_min"]
        return (s["no_travel_mi"], s["severe_mi"], s["high_mi"], s["avg_risk"], trip_minutes)

    candidates = [(route["id"], option) for route in routes for option in route["options"]]
    route_id, option = min(candidates, key=lambda pair: key(*pair))

    now, later = best["summary"], option["summary"]
    risk_now = (now["no_travel_mi"], now["severe_mi"], now["high_mi"])
    if option["shift_h"] == 0 or key(route_id, option)[:3] >= risk_now:
        return None

    return {
        "shift_h": option["shift_h"],
        "route_id": route_id,
        "message": (
            f"Leaving {option['shift_h']} h later on Route {route_id + 1} cuts No Travel / Severe / High miles "
            f"from {now['no_travel_mi']} / {now['severe_mi']} / {now['high_mi']} to "
            f"{later['no_travel_mi']} / {later['severe_mi']} / {later['high_mi']}."
        ),
    }
