import requests
import math
import sqlite3

def haversine(lat1, lon1, lat2, lon2):
    # distance in km
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def nearest_station_from_coords(lat, lon, db_path="data/railway.db"):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT station_code, station_name, latitude, longitude FROM stations WHERE latitude IS NOT NULL AND longitude IS NOT NULL")
    stations = cur.fetchall()
    conn.close()

    nearest = None
    min_dist = float("inf")
    for code, name, s_lat, s_lon in stations:
        if s_lat is None or s_lon is None: 
            continue
        dist = haversine(float(lat), float(lon), float(s_lat), float(s_lon))
        if dist < min_dist:
            min_dist = dist
            nearest = (code, name, dist)

    return nearest  # (station_code, station_name, distance_km)
def fetch_station_from_osm(place):
    """
    Query OpenStreetMap Nominatim API to find nearest railway stations
    matching a place name. Returns list of (station_name, lat, lon).
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": f"{place} railway station",
        "format": "json",
        "limit": 5
    }
    try:
        r = requests.get(url, params=params, headers={"User-Agent": "RailwayBot/1.0"}, timeout=5)
        r.raise_for_status()
        data = r.json()
        results = []
        for d in data:
            results.append((d.get("display_name"), d.get("lat"), d.get("lon")))
        return results
    except Exception as e:
        print(f"Internet resolver failed: {e}")
        return []