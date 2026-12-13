from trucking.services.risk import *
from trucking.services.sampling import sample
from trucking.services.recommend import recommend, summarize

def test_wind_boundaries():
    assert [classify_wind(v) for v in (24.9, 25, 34.9, 35, 44.9, 45, 54.9, 55)] == [1, 2, 2, 3, 3, 4, 4, 5]

def test_rain_snow_boundaries():
    assert [classify_rain(v) for v in (0.09, 0.10, 0.25, 0.50, 1.0, 1.01)] == [1, 2, 3, 4, 4, 5]
    assert [classify_snow(v) for v in (0.4, 0.5, 1.0, 2.0, 3.0, 3.1)] == [1, 2, 3, 4, 4, 5]

def test_load_rules():
    assert checkpoint_level(55, 0, 0, 1000)[0] == NO_TRAVEL
    assert checkpoint_level(50, 0, 0, 30_000)[0] == SEVERE      # not >30,000
    assert checkpoint_level(50, 0, 0, 30_001)[0] == NO_TRAVEL
    assert checkpoint_level(40, 0, 0, 40_000)[0] == HIGH        # not >40,000
    assert checkpoint_level(40, 0, 0, 40_001)[0] == SEVERE

def test_sampling_spans_cover_route():
    coords = [[-100 + i * 0.1, 40] for i in range(200)]
    cps = sample(coords, 3600, 25)
    assert cps[0]["mile"] == 0 and abs(sum(c["span"] for c in cps) - cps[-1]["mile"]) < 0.06
    assert cps[-1]["eta_s"] == 3600

def _route(i, sev, high, avg, dur, nt=0):
    return {"id": i, "duration_min": dur, "summary": {"no_travel_mi": nt, "severe_mi": sev, "high_mi": high, "avg_risk": avg}}

def test_recommendation_order():
    best, _ = recommend([_route(0, 5, 0, 1, 100), _route(1, 0, 50, 2, 300), _route(2, 0, 10, 3, 400)])
    assert best["id"] == 2
    best, why = recommend([_route(0, 0, 0, 1, 100, nt=3), _route(1, 9, 0, 2, 200)])
    assert best["id"] == 1 or "No Travel" in why
    assert recommend([_route(0, 0, 0, 1, 100, nt=3), _route(1, 9, 0, 2, 200, nt=0)])[0]["id"] == 1

def test_storm_peaks_at_center_and_fades():
    from trucking.services.demo import Storm
    s = Storm([-100, 40], peak_h=10)
    assert s.delta(40, -100, 10)[0] == 52 and s.delta(40, -100, 20) == (0, 0) and s.delta(45, -100, 10) == (0, 0)

def test_suggests_later_departure_when_it_is_safer():
    from trucking.services.recommend import suggest_departure
    def s(nt, sev): return {"no_travel_mi": nt, "severe_mi": sev, "high_mi": 0, "avg_risk": 1}
    r = {"id": 0, "duration_min": 600, "summary": s(0, 40), "options": [{"shift_h": 0, "summary": s(0, 40)}, {"shift_h": 6, "summary": s(0, 0)}]}
    sg = suggest_departure([r], r)
    assert sg["shift_h"] == 6 and "Route 1" in sg["message"]
    r["options"][1]["summary"] = s(0, 40)
    assert suggest_departure([r], r) is None
