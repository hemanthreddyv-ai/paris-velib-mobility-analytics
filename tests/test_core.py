"""Offline tests for database persistence and analytical queries."""
import tempfile
import unittest
from pathlib import Path

import database
import analytics


class ProjectCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "test_velib.db"
        database.initialize_database()

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_save_snapshot_and_read_summary(self):
        information = [
            {
                "station_id": 1001,
                "name": "Test Station A",
                "lat": 48.8566,
                "lon": 2.3522,
                "capacity": 20,
            },
            {
                "station_id": 1002,
                "name": "Test Station B",
                "lat": 48.8600,
                "lon": 2.3400,
                "capacity": 18,
            },
        ]
        status = [
            {
                "station_id": 1001,
                "num_bikes_available": 2,
                "num_docks_available": 4,
                "num_bikes_available_types": [{"mechanical": 1, "ebike": 1}],
                "is_installed": 1,
                "is_renting": 1,
                "is_returning": 1,
            },
            {
                "station_id": 1002,
                "num_bikes_available": 7,
                "num_docks_available": 0,
                "num_bikes_available_types": [{"mechanical": 5, "ebike": 2}],
                "is_installed": 1,
                "is_renting": 1,
                "is_returning": 1,
            },
        ]

        saved = database.save_snapshot(
            information,
            status,
            captured_at="2026-12-01T10:00:00+00:00",
            status_updated_at="1764583200",
            information_updated_at="1764583200",
        )

        self.assertEqual(saved["station_count"], 2)
        summary = analytics.get_summary()
        self.assertTrue(summary["has_data"])
        self.assertEqual(summary["station_count"], 2)
        self.assertEqual(summary["total_bikes"], 9)
        self.assertEqual(summary["mechanical_bikes"], 6)
        self.assertEqual(summary["electric_bikes"], 3)
        self.assertEqual(summary["total_docks"], 4)
        self.assertEqual(summary["low_availability_stations"], 1)
        self.assertEqual(summary["full_dock_stations"], 1)

    def test_search_and_availability_filter(self):
        information = [
            {"station_id": "A", "name": "Alpha Station", "capacity": 10},
            {"station_id": "B", "name": "Beta Station", "capacity": 10},
        ]
        status = [
            {"station_id": "A", "num_bikes_available": 1, "num_docks_available": 5},
            {"station_id": "B", "num_bikes_available": 8, "num_docks_available": 2},
        ]
        database.save_snapshot(information, status, "2026-12-01T10:01:00+00:00")

        low = analytics.get_latest_stations(availability="low")
        searched = analytics.get_latest_stations(search="Beta")
        self.assertEqual([row["station_id"] for row in low], ["A"])
        self.assertEqual([row["station_id"] for row in searched], ["B"])

    def test_empty_database_summary(self):
        summary = analytics.get_summary()
        self.assertFalse(summary["has_data"])
        self.assertEqual(summary["station_count"], 0)


if __name__ == "__main__":
    unittest.main()
