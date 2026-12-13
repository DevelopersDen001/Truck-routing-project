import math

class Storm:
    """Deterministic demo storm: a cell centred mid-route that peaks when the truck would pass it,
    so shifting the departure time visibly changes the risk."""
    def __init__(self, center_lonlat, peak_h, radius_deg=1.2, width_h=5):
        self.lon, self.lat = center_lonlat
        self.peak_h, self.r, self.w = peak_h, radius_deg, width_h

    def delta(self, lat, lng, rel_h):
        """Extra (wind_mph, snow_in_hr) at a place, `rel_h` hours after the requested departure."""
        d = math.hypot((lng - self.lon) * math.cos(math.radians(self.lat)), lat - self.lat)
        k = max(0, 1 - d / self.r) * max(0, 1 - abs(rel_h - self.peak_h) / self.w)
        return 52 * k, 1.8 * k
