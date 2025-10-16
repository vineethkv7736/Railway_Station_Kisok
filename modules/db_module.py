import sqlite3
from rapidfuzz import process
from modules.internet_resolver import fetch_station_from_osm,nearest_station_from_coords
import datetime

DB_PATH = "data/railway.db"

def connect_db():
    return sqlite3.connect(DB_PATH)

def get_trains_between_any(from_station, to_station, date_filter=None):
    conn = connect_db()
    cur = conn.cursor()
    query = """
    SELECT DISTINCT t.train_number, t.train_name, s1.departure, s2.arrival, s1.day
    FROM schedules s1
    JOIN schedules s2 ON s1.train_number = s2.train_number
    JOIN trains t ON t.train_number = s1.train_number
    WHERE s1.station_code = ?
      AND s2.station_code = ?
      AND s1.stop_sequence < s2.stop_sequence
      
    ORDER BY s1.departure
    LIMIT 50
    """
    cur.execute(query, (from_station, to_station))
    results = cur.fetchall()
    conn.close()

    # Day filtering
    if date_filter:
        today = datetime.datetime.strptime(date_filter, "%Y-%m-%d")
        weekday = today.strftime("%a").lower()  # mon, tue, wed...
        now_time = datetime.datetime.now().time()

        filtered = []
        for r in results:
            train_no, train_name, dep, arr, run_day = r
            # if run_day = "daily" or includes weekday
            if run_day.lower() == "daily" or weekday in run_day.lower():
                # skip past departures if searching for today
                if today.date() == datetime.date.today():
                    if dep and dep < now_time.strftime("%H:%M:%S"):
                        continue
                filtered.append(r)
        return filtered

    return results

def get_trains_between(from_station, to_station):
    conn = connect_db()
    cur = conn.cursor()
    query = """
    SELECT train_number, train_name 
    FROM trains 
    WHERE (? = '%' OR from_station_code=?) 
      AND (? = '%' OR to_station_code=?)
    """
    cur.execute(query, (from_station, from_station, to_station, to_station))
    result = cur.fetchall()
    conn.close()
    return result

def get_train_status(train_number, station_code=None):
    conn = connect_db()
    cur = conn.cursor()
    if station_code:
        query = "SELECT arrival, departure FROM schedules WHERE train_number=? AND station_code=?"
        cur.execute(query, (train_number, station_code))
    else:
        query = "SELECT * FROM trains WHERE train_number=?"
        cur.execute(query, (train_number,))
    result = cur.fetchall()
    conn.close()
    return result

def get_station_info(code_or_name):
    conn = connect_db()
    cur = conn.cursor()
    query = "SELECT * FROM stations WHERE station_code=? OR station_name LIKE ?"
    cur.execute(query, (code_or_name, f"%{code_or_name}%"))
    result = cur.fetchall()
    conn.close()
    return result
def find_station_by_name(name):
    """
    Find station by exact, partial, or fuzzy match.
    Priority:
      1. Exact match (code or name)
      2. Partial LIKE match
      3. Fuzzy match (fallback)
    """
    conn = connect_db()
    cur = conn.cursor()

    # 1. Exact match
    cur.execute("SELECT station_code, station_name FROM stations WHERE UPPER(station_name)=UPPER(?) OR UPPER(station_code)=UPPER(?)",
                (name, name))
    exact = cur.fetchall()
    if exact:
        conn.close()
        return exact

    # 2. Partial match
    cur.execute("SELECT station_code, station_name FROM stations WHERE station_name LIKE ? OR station_code LIKE ? LIMIT 10",
                (f"%{name}%", f"%{name}%"))
    partial = cur.fetchall()
    if partial:
        conn.close()
        return partial

    conn.close()

    # 3. Fuzzy fallback
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT station_code, station_name FROM stations")
    all_stations = cur.fetchall()
    conn.close()

    station_names = [s[1] for s in all_stations]
    best = process.extractOne(name, station_names, score_cutoff=80)  # stricter cutoff
    if best:
        match_name = best[0]
        for code, st_name in all_stations:
            if st_name == match_name:
                return [(code, st_name)]

    return []

def get_trains_at_station(station_code):
    conn = connect_db()
    cur = conn.cursor()
    query = """
    SELECT DISTINCT s.train_number, t.train_name, s.arrival, s.departure
    FROM schedules s
    JOIN trains t ON s.train_number = t.train_number
    WHERE s.station_code=?
    ORDER BY s.arrival
    LIMIT 50
    """
    cur.execute(query, (station_code,))
    result = cur.fetchall()
    conn.close()
    return result

def resolve_station_query(query):
    # First try offline DB
    matches = find_station_by_name(query)
    if matches:
        return matches

    # Fallback → fuzzy offline
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT station_code, station_name FROM stations")
    all_stations = cur.fetchall()
    conn.close()

    from rapidfuzz import process
    station_names = [s[1] for s in all_stations]
    best = process.extractOne(query, station_names, score_cutoff=70)
    if best:
        for code, st_name in all_stations:
            if st_name == best[0]:
                return [(code, st_name)]

    # Last resort → Internet check
    internet_results = fetch_station_from_osm(query)
    if internet_results:
        # Take first OSM result
        name, lat, lon = internet_results[0]
        nearest = nearest_station_from_coords(float(lat), float(lon))
        if nearest:
            code, st_name, dist = nearest
            print(f"DEBUG: Internet fallback mapped {query} → {st_name} ({code}), {dist:.1f} km away")
            return [(code, st_name)]

    return []
def get_trains_between_any(from_station, to_station):
    """
    Find trains that stop at 'from_station' and later at 'to_station'.
    Uses schedules table to check stop order.
    """
    conn = connect_db()
    cur = conn.cursor()
    query = """
    SELECT DISTINCT t.train_number, t.train_name
    FROM schedules s1
    JOIN schedules s2 ON s1.train_number = s2.train_number
    JOIN trains t ON t.train_number = s1.train_number
    WHERE s1.station_code = ?
      AND s2.station_code = ?
      AND s1.stop_sequence < s2.stop_sequence
    ORDER BY t.train_number
    LIMIT 50
    """
    cur.execute(query, (from_station, to_station))
    result = cur.fetchall()
    conn.close()
    return result