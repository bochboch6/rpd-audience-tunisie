# Tunisia Traffic Estimator 🇹🇳

Live traffic monitoring for major Tunisian cities and routes, powered by the [TomTom Traffic API](https://developer.tomtom.com/).

## What it does

Pulls real-time traffic data from three TomTom endpoints and prints a consolidated report:

| Endpoint | What you get |
|---|---|
| `flowSegmentData` | Live speed vs free-flow speed at each city center |
| `calculateRoute` | Travel time + traffic delay on key inter-city axes |
| `incidentDetails` | Active accidents, closures, and jams across Tunisia |

**Cities monitored:** Tunis, Sfax, Sousse, Kairouan, Bizerte, Gabès, Ariana, Gafsa, Monastir, Ben Arous, Nabeul, Médenine.

**Routes monitored:** Tunis–Sousse (A1), Sousse–Sfax (A1), Tunis–Bizerte (A4), Tunis–Nabeul, Sfax–Gabès, Tunis–Kairouan.

## Requirements

- Python 3.8+
- `requests` library
- A free TomTom API key

## Setup

### 1. Get an API key

Register at [developer.tomtom.com](https://developer.tomtom.com/) — the free tier gives **2,500 requests/day**, more than enough for periodic monitoring.

### 2. Install dependencies

```bash
pip install requests
```

### 3. Configure your key

Either export it as an environment variable (recommended):

```bash
# Linux / macOS
export TOMTOM_API_KEY="your_key_here"

# Windows PowerShell
$env:TOMTOM_API_KEY="your_key_here"

# Windows CMD
set TOMTOM_API_KEY=your_key_here
```

Or hardcode it inside `tunisia_traffic.py`:

```python
API_KEY = "your_key_here"
```

### 4. Run

```bash
python tunisia_traffic.py
```

## Sample output

```
====================================================================
  TRAFFIC FLOW — TUNISIAN CITIES
  2026-05-02 14:32:18
====================================================================
City              Speed      Free     Ratio  Status
--------------------------------------------------------------------
Tunis           42 km/h   58 km/h       72%  🟡 Moderate
Sfax            55 km/h   60 km/h       92%  🟢 Fluid
Sousse          38 km/h   55 km/h       69%  🟡 Moderate
...

====================================================================
  ROUTE TRAFFIC — KEY TUNISIAN AXES
====================================================================

→ Tunis → Sousse
    Distance:    142.3 km
    Live time:   98 min
    Free-flow:   85 min
    Delay:       +13 min (15%)
    Status:      🟡 Slow
...
```

## Traffic level legend

| Indicator | Speed ratio | Meaning |
|---|---|---|
| 🟢 Fluid     | ≥ 85% | Traffic flowing normally |
| 🟡 Moderate  | 65–85% | Light slowdown |
| 🟠 Heavy     | 40–65% | Significant congestion |
| 🔴 Congested | < 40% | Severe jam or near-standstill |

## Customizing

### Add or modify cities

Edit the `TUNISIAN_CITIES` dict — keys are display names, values are `(lat, lon)`:

```python
TUNISIAN_CITIES = {
    "Tozeur":  (33.9197, 8.1335),
    "Tabarka": (36.9544, 8.7581),
    # ...
}
```

### Add new routes

Edit `KEY_ROUTES` — each entry is a `(origin, destination)` tuple referencing keys in `TUNISIAN_CITIES`:

```python
KEY_ROUTES = [
    ("Tunis", "Tabarka"),
    ("Gabes", "Medenine"),
]
```

### Adjust zoom level for flow data

The `zoom` parameter (default `10`) controls which road class TomTom samples — higher zoom = finer street detail, lower zoom = motorways only:

```python
get_traffic_flow(lat, lon, zoom=12)  # neighborhood streets
get_traffic_flow(lat, lon, zoom=8)   # highways only
```

## Project structure

```
.
├── tunisia_traffic.py    # main script
└── README.md
```

## Extending the project

Some natural next steps:

- **REST API** — wrap the report functions in a FastAPI app to serve JSON to a frontend
- **Caching** — add Redis with a 60–120s TTL (TomTom flow data refreshes every ~2 min)
- **Time series** — log hourly samples to PostgreSQL to analyze congestion patterns over time
- **Map visualization** — render results on a Leaflet or Mapbox map with colored route segments
- **Alerts** — send a notification when delay on a watched route exceeds a threshold
- **Multi-stop routes** — extend `get_route_traffic` to accept waypoints (`{lat,lon}:{lat,lon}:{lat,lon}`)

## API reference

- [Traffic Flow Segment Data](https://developer.tomtom.com/traffic-api/documentation/traffic-flow/flow-segment-data)
- [Routing API — Calculate Route](https://developer.tomtom.com/routing-api/documentation/routing/calculate-route)
- [Traffic Incident Details](https://developer.tomtom.com/traffic-api/documentation/traffic-incidents/incident-details)

## Notes

- The TomTom API enforces per-second and per-day rate limits. The script makes ~12 city + 6 route + 1 incident request per run = 19 calls total, well under any limit.
- Confidence values below 0.7 in flow responses indicate sparse data — common on minor Tunisian roads outside major corridors.
- Times shown are in the local timezone of the request; for production, normalize to UTC.

## License

MIT — use freely for academic and commercial work.
