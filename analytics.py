"""SQL-backed indicators for the Vélib' dashboard."""
from database import database_connection, initialize_database
from config import LOW_AVAILABILITY_THRESHOLD


def get_summary():
    initialize_database()
    with database_connection() as connection:
        latest = connection.execute(
            "SELECT run_id, captured_at, station_count FROM collection_runs "
            "ORDER BY captured_at DESC LIMIT 1"
        ).fetchone()
        if latest is None:
            return {
                "has_data": False,
                "station_count": 0,
                "total_bikes": 0,
                "mechanical_bikes": 0,
                "electric_bikes": 0,
                "total_docks": 0,
                "low_availability_stations": 0,
                "full_dock_stations": 0,
                "last_collected_at": None,
                "collection_runs": 0,
            }

        values = connection.execute(
            """SELECT
                   COUNT(*) AS station_count,
                   COALESCE(SUM(bikes_available), 0) AS total_bikes,
                   COALESCE(SUM(mechanical_bikes), 0) AS mechanical_bikes,
                   COALESCE(SUM(electric_bikes), 0) AS electric_bikes,
                   COALESCE(SUM(docks_available), 0) AS total_docks,
                   SUM(CASE WHEN bikes_available <= ? THEN 1 ELSE 0 END)
                       AS low_availability_stations,
                   SUM(CASE WHEN docks_available = 0 THEN 1 ELSE 0 END)
                       AS full_dock_stations
               FROM snapshots WHERE run_id = ?""",
            (LOW_AVAILABILITY_THRESHOLD, latest["run_id"]),
        ).fetchone()
        run_count = connection.execute(
            "SELECT COUNT(*) AS count FROM collection_runs"
        ).fetchone()["count"]

        return {
            "has_data": True,
            "station_count": values["station_count"],
            "total_bikes": values["total_bikes"],
            "mechanical_bikes": values["mechanical_bikes"],
            "electric_bikes": values["electric_bikes"],
            "total_docks": values["total_docks"],
            "low_availability_stations": values["low_availability_stations"] or 0,
            "full_dock_stations": values["full_dock_stations"] or 0,
            "last_collected_at": latest["captured_at"],
            "collection_runs": run_count,
        }


def get_latest_stations(search="", availability="all", limit=500):
    initialize_database()
    search = (search or "").strip()[:80]
    availability = (availability or "all").strip().lower()
    limit = max(1, min(int(limit), 1000))

    conditions = ["sn.run_id = (SELECT MAX(run_id) FROM collection_runs)"]
    params = []
    if search:
        conditions.append("(st.name LIKE ? OR st.station_id LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
    if availability == "low":
        conditions.append("sn.bikes_available <= ?")
        params.append(LOW_AVAILABILITY_THRESHOLD)
    elif availability == "available":
        conditions.append("sn.bikes_available > ?")
        params.append(LOW_AVAILABILITY_THRESHOLD)

    params.append(limit)
    sql = f"""SELECT st.station_id, st.name, st.latitude, st.longitude,
                     st.capacity, sn.bikes_available, sn.mechanical_bikes,
                     sn.electric_bikes, sn.docks_available,
                     sn.is_installed, sn.is_renting, sn.is_returning,
                     cr.captured_at
              FROM snapshots sn
              JOIN stations st ON st.station_id = sn.station_id
              JOIN collection_runs cr ON cr.run_id = sn.run_id
              WHERE {' AND '.join(conditions)}
              ORDER BY sn.bikes_available ASC, st.name COLLATE NOCASE ASC
              LIMIT ?"""

    with database_connection() as connection:
        rows = connection.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def get_history(limit=48):
    initialize_database()
    limit = max(1, min(int(limit), 500))
    with database_connection() as connection:
        rows = connection.execute(
            """SELECT cr.captured_at,
                      COUNT(sn.snapshot_id) AS station_count,
                      COALESCE(SUM(sn.bikes_available), 0) AS bikes_available,
                      COALESCE(SUM(sn.docks_available), 0) AS docks_available
               FROM collection_runs cr
               LEFT JOIN snapshots sn ON sn.run_id = cr.run_id
               GROUP BY cr.run_id
               ORDER BY cr.captured_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(row) for row in reversed(rows)]
