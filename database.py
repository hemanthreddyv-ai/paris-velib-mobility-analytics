"""SQLite database setup and connection helpers."""
from contextlib import contextmanager
import sqlite3

from config import DB_PATH

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stations (
    station_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    capacity INTEGER,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS collection_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    captured_at TEXT NOT NULL UNIQUE,
    provider_status_updated_at TEXT,
    provider_information_updated_at TEXT,
    station_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES collection_runs(run_id) ON DELETE CASCADE,
    station_id TEXT NOT NULL REFERENCES stations(station_id) ON DELETE CASCADE,
    bikes_available INTEGER NOT NULL DEFAULT 0,
    mechanical_bikes INTEGER NOT NULL DEFAULT 0,
    electric_bikes INTEGER NOT NULL DEFAULT 0,
    docks_available INTEGER NOT NULL DEFAULT 0,
    is_installed INTEGER,
    is_renting INTEGER,
    is_returning INTEGER,
    last_reported INTEGER,
    UNIQUE(run_id, station_id)
);

CREATE INDEX IF NOT EXISTS idx_snapshots_station_run
    ON snapshots(station_id, run_id);
CREATE INDEX IF NOT EXISTS idx_runs_captured_at
    ON collection_runs(captured_at);
"""


@contextmanager
def database_connection():
    """Yield a configured SQLite connection and always close it."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    """Create the database tables and indexes if they do not exist."""
    with database_connection() as connection:
        connection.executescript(SCHEMA)


def save_snapshot(
    stations_information,
    stations_status,
    captured_at,
    status_updated_at=None,
    information_updated_at=None,
):
    """Save one complete station-availability snapshot to SQLite."""
    if not stations_status:
        raise ValueError("The station status feed contained no station records.")

    information_by_id = {
        str(item.get("station_id")): item
        for item in stations_information
        if item.get("station_id") is not None
    }

    with database_connection() as connection:
        run_cursor = connection.execute(
            """INSERT INTO collection_runs
               (captured_at, provider_status_updated_at,
                provider_information_updated_at, station_count)
               VALUES (?, ?, ?, ?)""",
            (
                captured_at,
                status_updated_at,
                information_updated_at,
                len(stations_status),
            ),
        )
        run_id = run_cursor.lastrowid

        saved_count = 0
        for status in stations_status:
            raw_station_id = status.get("station_id")
            if raw_station_id is None:
                continue
            station_id = str(raw_station_id)
            information = information_by_id.get(station_id, {})
            name = str(information.get("name") or f"Station {station_id}")

            connection.execute(
                """INSERT INTO stations
                   (station_id, name, latitude, longitude, capacity, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(station_id) DO UPDATE SET
                       name = excluded.name,
                       latitude = excluded.latitude,
                       longitude = excluded.longitude,
                       capacity = excluded.capacity,
                       updated_at = excluded.updated_at""",
                (
                    station_id,
                    name,
                    _as_float(information.get("lat")),
                    _as_float(information.get("lon")),
                    _as_int(information.get("capacity")),
                    captured_at,
                ),
            )

            bikes_available = _as_int(
                status.get("num_bikes_available", status.get("numBikesAvailable"))
            ) or 0
            docks_available = _as_int(
                status.get("num_docks_available", status.get("numDocksAvailable"))
            ) or 0

            mechanical_bikes, electric_bikes = _extract_bike_types(status)

            connection.execute(
                """INSERT INTO snapshots
                   (run_id, station_id, bikes_available, mechanical_bikes,
                    electric_bikes, docks_available, is_installed,
                    is_renting, is_returning, last_reported)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    run_id,
                    station_id,
                    bikes_available,
                    mechanical_bikes,
                    electric_bikes,
                    docks_available,
                    _as_int(status.get("is_installed")),
                    _as_int(status.get("is_renting")),
                    _as_int(status.get("is_returning")),
                    _as_int(status.get("last_reported")),
                ),
            )
            saved_count += 1

        if saved_count == 0:
            raise ValueError("No valid station records were saved.")

        connection.execute(
            "UPDATE collection_runs SET station_count = ? WHERE run_id = ?",
            (saved_count, run_id),
        )

    return {"run_id": run_id, "station_count": saved_count, "captured_at": captured_at}


def _as_int(value):
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _extract_bike_types(status):
    """Read mechanical/ebike counts from the GBFS bike-type array."""
    types = status.get("num_bikes_available_types") or []
    if not types or not isinstance(types, list) or not isinstance(types[0], dict):
        return 0, 0
    first = types[0]
    return (
        _as_int(first.get("mechanical")) or 0,
        _as_int(first.get("ebike")) or 0,
    )
