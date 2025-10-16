import json
import sqlite3

DB_PATH = "data/railway.db"

def create_tables():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Drop old
    cur.execute("DROP TABLE IF EXISTS stations")
    cur.execute("DROP TABLE IF EXISTS trains")
    cur.execute("DROP TABLE IF EXISTS schedules")

    # Stations
    cur.execute("""
    CREATE TABLE stations (
        station_code TEXT PRIMARY KEY,
        station_name TEXT,
        state TEXT,
        zone TEXT,
        latitude REAL,
        longitude REAL,
        address TEXT
    )
    """)

    # Trains
    cur.execute("""
    CREATE TABLE trains (
        train_number TEXT PRIMARY KEY,
        train_name TEXT,
        from_station_code TEXT,
        to_station_code TEXT,
        distance INTEGER,
        duration TEXT,
        classes TEXT
    )
    """)

    # Schedules
    cur.execute("""
    CREATE TABLE schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        train_number TEXT,
        train_name TEXT,
        station_code TEXT,
        station_name TEXT,
        stop_sequence INTEGER,
        arrival TEXT,
        departure TEXT,
        day INTEGER,
        distance_km INTEGER
    )
    """)

    conn.commit()
    conn.close()


def load_json_to_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Load stations.json
    with open("data/stations.json", "r", encoding="utf-8") as f:
        stations = json.load(f)
        for feature in stations["features"]:
            props = feature["properties"]
            coords = feature["geometry"]["coordinates"] if feature["geometry"] else [None, None]
            cur.execute("""
            INSERT INTO stations (station_code, station_name, state, zone, latitude, longitude, address)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                props.get("code"),
                props.get("name"),
                props.get("state"),
                props.get("zone"),
                coords[1],   # latitude
                coords[0],   # longitude
                props.get("address")
            ))

    # Load trains.json
    with open("data/trains.json", "r", encoding="utf-8") as f:
        trains = json.load(f)
        for feature in trains["features"]:
            props = feature["properties"]
            duration = f"{props.get('duration_h',0)}h {props.get('duration_m',0)}m"
            classes = []
            for c in ["first_ac","second_ac","third_ac","sleeper","chair_car","first_class"]:
                if props.get(c, 0) > 0:
                    classes.append(c)
            cur.execute("""
            INSERT INTO trains (train_number, train_name, from_station_code, to_station_code, distance, duration, classes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                props.get("number"),
                props.get("name"),
                props.get("from_station_code"),
                props.get("to_station_code"),
                props.get("distance"),
                duration,
                ",".join(classes)
            ))

    # Load schedules.json
    with open("data/schedules.json", "r", encoding="utf-8") as f:
        schedules = json.load(f)
        for idx, sc in enumerate(schedules, start=1):
            cur.execute("""
            INSERT INTO schedules (train_number, train_name, station_code, station_name, stop_sequence, arrival, departure, day, distance_km)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                sc.get("train_number"),
                sc.get("train_name"),
                sc.get("station_code"),
                sc.get("station_name"),
                sc.get("id", idx),
                sc.get("arrival"),
                sc.get("departure"),
                sc.get("day"),
                sc.get("distance")
            ))

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    load_json_to_db()
    print("✅ railway.db built successfully from JSONs!")