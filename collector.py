"""Collect one or repeated Vélib' station-availability snapshots."""
import argparse
import time
from datetime import datetime, timezone

from database import initialize_database, save_snapshot
from gbfs_client import fetch_station_feeds


def collect_once():
    print("Fetching Vélib' station information and live availability...")
    feeds = fetch_station_feeds()
    captured_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    result = save_snapshot(
        stations_information=feeds["information"],
        stations_status=feeds["status"],
        captured_at=captured_at,
        status_updated_at=feeds["status_updated_at"],
        information_updated_at=feeds["information_updated_at"],
    )
    print(
        f"Saved snapshot {result['run_id']}: "
        f"{result['station_count']} stations at {result['captured_at']}"
    )
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Collect current Vélib' station availability into SQLite."
    )
    parser.add_argument(
        "--repeat",
        action="store_true",
        help="Keep collecting at the selected interval until stopped with Ctrl+C.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Seconds between collections when --repeat is used (default: 60).",
    )
    args = parser.parse_args()

    if args.interval < 30:
        parser.error("--interval must be at least 30 seconds.")

    initialize_database()
    try:
        while True:
            try:
                collect_once()
            except Exception as error:
                print(f"Collection failed: {error}")
                if not args.repeat:
                    raise SystemExit(1) from error
            if not args.repeat:
                break
            print(f"Next collection in {args.interval} seconds. Press Ctrl+C to stop.")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nCollector stopped.")


if __name__ == "__main__":
    main()
