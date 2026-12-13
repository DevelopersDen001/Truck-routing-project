<<<<<<< HEAD
# Weather-Aware Truck Routing (React + Django)
Pick an origin, destination, departure time and load weight. The app builds 3 truck routes, forecasts the weather
at the time the truck reaches each checkpoint, scores the risk with the assessment's rules and recommends a route.

## Features
- 3 HGV route options, checkpoints every 10 / 25 / 50 miles with local-time ETAs
- Risk per checkpoint (Low to No Travel) including the load-weight rules, with the reason shown
- Route ranking: No Travel gate, then Severe miles, High miles, average risk, travel time
- "Leave later" suggestion: re-scores departures over the next 24 h using the same forecast
- Weather heatmap along the corridor with a 0-48 h slider
- City suggestions in the search boxes, plus a demo storm mode for presentations

## APIs
OpenRouteService / HeiGIT (geocoding + routing, free key), Open-Meteo (weather, no key), OpenStreetMap tiles + MapLibre.

## Run it
Backend (Windows PowerShell shown; on Mac/Linux use `export ORS_API_KEY=...`):

    cd backend
    python -m pip install -r requirements.txt
    $env:ORS_API_KEY="your_key"
    python manage.py runserver

Frontend:

    cd frontend
    npm install
    npm run dev

Tests: `cd backend && python -m pytest`

## How it works
1. Geocode both cities and request 3 routes (via-waypoint fallback when the API returns fewer).
2. Walk each route polyline and drop a checkpoint every N miles, interpolating the ETA.
3. One batched Open-Meteo call per route; pick the forecast hour that matches each ETA.
4. Classify wind / rain / snow, apply the load rules, total the miles per risk level, rank the routes.

## Assumptions
Wind is sustained 10 m speed. Lower bounds are inclusive (25 mph = Moderate; 1.00 in/hr rain = Severe).
Rain = rain + showers. Each checkpoint represents half the distance to its neighbours. Heatmap hours count from departure.
ETAs use the routing API's truck durations (no hours-of-service breaks).

## Layout
    backend/trucking/services/  risk.py, sampling.py, weather.py, routing.py, recommend.py, demo.py
    backend/trucking/views.py   API endpoints
    frontend/src/               App.jsx, api.js, constants.js, styles.css, components/
=======
# Truck-routing-project
>>>>>>> 71ab5d9ce70610c13580656f35c6ba89b4e863c5
