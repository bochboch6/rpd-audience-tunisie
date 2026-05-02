"""
Tunisian Routes Traffic Estimation using TomTom API
====================================================
Uses TomTom Traffic Flow + Routing APIs to estimate live traffic
conditions on major Tunisian roads and routes.

APIs used:
  - Traffic Flow Segment Data: live speed vs free-flow speed
  - Routing API: travel time with/without traffic
  - Traffic Incidents: accidents, road closures, jams

Get a free API key: https://developer.tomtom.com/
"""

import os
import requests
from datetime import datetime
from typing import Optional

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
API_KEY = os.environ.get("TOMTOM_API_KEY", "YOUR_API_KEY_HERE")
BASE_FLOW   = "https://api.tomtom.com/traffic/services/4/flowSegmentData"
BASE_ROUTE  = "https://api.tomtom.com/routing/1/calculateRoute"
BASE_INCID  = "https://api.tomtom.com/traffic/services/5/incidentDetails"

# Major Tunisian cities (lat, lon)
TUNISIAN_CITIES = {
    "Tunis":         (36.8065, 10.1815),
    "Sfax":          (34.7406, 10.7603),
    "Sousse":        (35.8256, 10.6369),
    "Kairouan":      (35.6781, 10.0963),
    "Bizerte":       (37.2744, 9.8739),
    "Gabes":         (33.8815, 10.0982),
    "Ariana":        (36.8625, 10.1956),
    "Gafsa":         (34.4250, 8.7842),
    "Monastir":      (35.7643, 10.8113),
    "Ben Arous":     (36.7533, 10.2289),
    "Nabeul":        (36.4561, 10.7376),
    "Medenine":      (33.3399, 10.4955),
}

# Key routes to monitor (origin, destination)
KEY_ROUTES = [
    ("Tunis",  "Sousse"),    # A1 motorway
    ("Sousse", "Sfax"),      # A1 motorway south
    ("Tunis",  "Bizerte"),   # A4 motorway
    ("Tunis",  "Nabeul"),    # Cap Bon route
    ("Sfax",   "Gabes"),     # Southern axis
    ("Tunis",  "Kairouan"),  # Central route
]


# ---------------------------------------------------------------------------
# Traffic flow at a single point
# ---------------------------------------------------------------------------
def get_traffic_flow(lat: float, lon: float, zoom: int = 10) -> Optional[dict]:
    """Fetch live traffic flow at a coordinate."""
    url = f"{BASE_FLOW}/absolute/{zoom}/json"
    params = {"point": f"{lat},{lon}", "key": API_KEY, "unit": "KMPH"}

    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json().get("flowSegmentData", {})
    except requests.RequestException as e:
        print(f"  [error] {e}")
        return None

    current = data.get("currentSpeed", 0)
    freeflow = data.get("freeFlowSpeed", 1)
    ratio = current / freeflow if freeflow else 0

    if   ratio >= 0.85: level, emoji = "Fluid",       "🟢"
    elif ratio >= 0.65: level, emoji = "Moderate",    "🟡"
    elif ratio >= 0.40: level, emoji = "Heavy",       "🟠"
    else:               level, emoji = "Congested",   "🔴"

    return {
        "current_speed":   current,
        "freeflow_speed":  freeflow,
        "current_travel":  data.get("currentTravelTime", 0),
        "freeflow_travel": data.get("freeFlowTravelTime", 0),
        "confidence":      data.get("confidence", 0),
        "road_closure":    data.get("roadClosure", False),
        "ratio":           ratio,
        "level":           level,
        "emoji":           emoji,
    }


# ---------------------------------------------------------------------------
# Route between two cities with traffic
# ---------------------------------------------------------------------------
def get_route_traffic(origin: tuple, destination: tuple) -> Optional[dict]:
    """Calculate route with live traffic between two coordinates."""
    o_lat, o_lon = origin
    d_lat, d_lon = destination
    url = f"{BASE_ROUTE}/{o_lat},{o_lon}:{d_lat},{d_lon}/json"

    params = {
        "key": API_KEY,
        "traffic": "true",
        "computeTravelTimeFor": "all",
        "routeType": "fastest",
        "travelMode": "car",
    }

    try:
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()
    except requests.RequestException as e:
        print(f"  [error] {e}")
        return None

    if not data.get("routes"):
        return None

    summary = data["routes"][0]["summary"]
    live    = summary.get("travelTimeInSeconds", 0)
    nofx    = summary.get("noTrafficTravelTimeInSeconds", live)
    delay   = summary.get("trafficDelayInSeconds", 0)

    return {
        "distance_km":       summary.get("lengthInMeters", 0) / 1000,
        "live_min":          live  / 60,
        "freeflow_min":      nofx  / 60,
        "delay_min":         delay / 60,
        "delay_pct":         (delay / nofx * 100) if nofx else 0,
        "departure":         summary.get("departureTime"),
        "arrival":           summary.get("arrivalTime"),
    }


# ---------------------------------------------------------------------------
# Incidents in a bounding box
# ---------------------------------------------------------------------------
def get_incidents(min_lat: float, min_lon: float,
                  max_lat: float, max_lon: float) -> list:
    """Fetch active traffic incidents in a bounding box."""
    params = {
        "key":     API_KEY,
        "bbox":    f"{min_lon},{min_lat},{max_lon},{max_lat}",
        "fields":  "{incidents{type,geometry{type,coordinates},"
                   "properties{iconCategory,magnitudeOfDelay,events{description}}}}",
        "language": "en-GB",
    }

    try:
        r = requests.get(BASE_INCID, params=params, timeout=10)
        r.raise_for_status()
        return r.json().get("incidents", [])
    except requests.RequestException as e:
        print(f"  [error] {e}")
        return []


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def report_city_traffic():
    print("\n" + "=" * 68)
    print(f"  TRAFFIC FLOW — TUNISIAN CITIES")
    print(f"  {datetime.now():%Y-%m-%d %H:%M:%S}")
    print("=" * 68)
    print(f"{'City':<14}{'Speed':>10}{'Free':>10}{'Ratio':>10}  Status")
    print("-" * 68)

    for city, (lat, lon) in TUNISIAN_CITIES.items():
        flow = get_traffic_flow(lat, lon)
        if not flow:
            print(f"{city:<14}  -- no data --")
            continue
        print(f"{city:<14}{flow['current_speed']:>7} km/h"
              f"{flow['freeflow_speed']:>7} km/h"
              f"{flow['ratio']*100:>9.0f}%  "
              f"{flow['emoji']} {flow['level']}"
              f"{'  ⚠ CLOSED' if flow['road_closure'] else ''}")


def report_routes():
    print("\n" + "=" * 68)
    print("  ROUTE TRAFFIC — KEY TUNISIAN AXES")
    print("=" * 68)

    for origin, dest in KEY_ROUTES:
        o_coords = TUNISIAN_CITIES[origin]
        d_coords = TUNISIAN_CITIES[dest]
        print(f"\n→ {origin} → {dest}")
        route = get_route_traffic(o_coords, d_coords)
        if not route:
            print("    no data")
            continue

        print(f"    Distance:    {route['distance_km']:.1f} km")
        print(f"    Live time:   {route['live_min']:.0f} min")
        print(f"    Free-flow:   {route['freeflow_min']:.0f} min")
        print(f"    Delay:       +{route['delay_min']:.0f} min "
              f"({route['delay_pct']:.0f}%)")

        if   route['delay_pct'] < 10:  print("    Status:      🟢 Smooth")
        elif route['delay_pct'] < 25:  print("    Status:      🟡 Slow")
        elif route['delay_pct'] < 50:  print("    Status:      🟠 Heavy")
        else:                          print("    Status:      🔴 Severe")


def report_incidents():
    """Tunisia bounding box: roughly 30.2 → 37.5 N, 7.5 → 11.6 E."""
    print("\n" + "=" * 68)
    print("  ACTIVE INCIDENTS — TUNISIA")
    print("=" * 68)

    incidents = get_incidents(30.2, 7.5, 37.5, 11.6)
    if not incidents:
        print("  No active incidents reported.")
        return

    for i, inc in enumerate(incidents[:15], 1):
        props = inc.get("properties", {})
        events = props.get("events", [])
        desc = events[0].get("description", "Unknown") if events else "Unknown"
        mag = props.get("magnitudeOfDelay", 0)
        coords = inc.get("geometry", {}).get("coordinates", [])
        loc = f"{coords[1]:.3f},{coords[0]:.3f}" if len(coords) >= 2 else "n/a"
        print(f"  {i:>2}. [{loc}] mag={mag} — {desc}")


# ---------------------------------------------------------------------------
def main():
    if API_KEY == "YOUR_API_KEY_HERE":
        print("Set TOMTOM_API_KEY env var or edit the script.")
        print("Get a free key: https://developer.tomtom.com/")
        return

    report_city_traffic()
    report_routes()
    report_incidents()
    print("\n" + "=" * 68 + "\n")


if __name__ == "__main__":
    main()
