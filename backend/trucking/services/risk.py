"""Weather risk rules from the assessment brief.

Boundary convention: lower bound inclusive, so 25 mph is Moderate.
The top of the Severe band for rain and snow is inclusive too:
exactly 1.00 in/hr of rain is Severe, anything above it is No Travel.
"""

LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = 1, 2, 3, 4, 5
NAMES = {LOW: "Low", MODERATE: "Moderate", HIGH: "High", SEVERE: "Severe", NO_TRAVEL: "No Travel"}


def _classify(value, cutoffs, no_travel_inclusive):
    """Map a reading to a level. `cutoffs` are the upper bounds of Low, Moderate, High and Severe."""
    for level, cutoff in enumerate(cutoffs[:3], start=1):
        if value < cutoff:
            return level

    below_severe_cutoff = value < cutoffs[3]
    exactly_on_cutoff = value == cutoffs[3] and not no_travel_inclusive
    return SEVERE if below_severe_cutoff or exactly_on_cutoff else NO_TRAVEL


def classify_wind(mph):
    return _classify(mph, (25, 35, 45, 55), no_travel_inclusive=True)


def classify_rain(inches_per_hour):
    return _classify(inches_per_hour, (0.10, 0.25, 0.50, 1.00), no_travel_inclusive=False)


def classify_snow(inches_per_hour):
    return _classify(inches_per_hour, (0.5, 1.0, 2.0, 3.0), no_travel_inclusive=False)


def checkpoint_level(wind, rain, snow, load_lb):
    """Return (level, reasons) for one checkpoint. `wind` is sustained 10 m wind speed in mph."""
    readings = [
        ("wind", wind, "mph", classify_wind),
        ("rain", rain, "in/hr", classify_rain),
        ("snow", snow, "in/hr", classify_snow),
    ]

    level = LOW
    reasons = []
    for name, value, unit, classify in readings:
        reading_level = classify(value)
        level = max(level, reading_level)
        if reading_level > LOW:
            reasons.append(f"{name} {value:.1f} {unit} = {NAMES[reading_level]}")

    # Load rules from the brief override the table for wind.
    if wind >= 55:
        level = NO_TRAVEL
    elif wind >= 45 and load_lb > 30_000:
        level = NO_TRAVEL
        reasons.append(f"wind {wind:.0f} mph + load {load_lb:,.0f} lb > 30,000 = No Travel")
    elif wind >= 35 and load_lb > 40_000:
        level = max(level, SEVERE)
        reasons.append(f"wind {wind:.0f} mph + load {load_lb:,.0f} lb > 40,000 = Severe")

    return level, reasons
