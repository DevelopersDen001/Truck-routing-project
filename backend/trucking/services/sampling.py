"""Turn a route polyline into evenly spaced checkpoints with ETAs."""
import bisect
import math

EARTH_RADIUS_MILES = 3958.8


def haversine(a, b):
    """Great-circle distance in miles between two [lon, lat] points."""
    (lon1, lat1), (lon2, lat2) = a, b
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = phi2 - phi1
    delta_lambda = math.radians(lon2 - lon1)

    h = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


def sample(coords, duration_s, interval):
    """Place a checkpoint every `interval` miles (plus the start and the end).

    coords: [[lon, lat], ...]. Each checkpoint gets an ETA offset (eta_s) and a `span`,
    the number of route miles it represents. The spans add up to the route length.
    """
    cumulative = [0.0]
    for previous, current in zip(coords, coords[1:]):
        cumulative.append(cumulative[-1] + haversine(previous, current))
    total = cumulative[-1]

    marks = [step * interval for step in range(int(total // interval) + 1)]
    if total - marks[-1] > 1e-6:
        marks.append(total)

    checkpoints = []
    for i, mark in enumerate(marks):
        # Find the polyline segment this mile marker falls in, then interpolate inside it
        j = min(max(bisect.bisect_left(cumulative, mark), 1), len(cumulative) - 1)
        segment_length = (cumulative[j] - cumulative[j - 1]) or 1e-9
        t = min(max((mark - cumulative[j - 1]) / segment_length, 0), 1)
        start, end = coords[j - 1], coords[j]

        # The checkpoint "owns" the stretch halfway to each neighbour
        span_start = (marks[i - 1] + mark) / 2 if i > 0 else 0
        span_end = (mark + marks[i + 1]) / 2 if i < len(marks) - 1 else total

        checkpoints.append(
            {
                "mile": round(mark, 1),
                "lng": start[0] + (end[0] - start[0]) * t,
                "lat": start[1] + (end[1] - start[1]) * t,
                "eta_s": duration_s * (mark / total if total else 0),
                "span": span_end - span_start,
            }
        )
    return checkpoints
