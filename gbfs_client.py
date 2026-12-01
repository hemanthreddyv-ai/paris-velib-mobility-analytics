"""Small standard-library client for the Vélib' GBFS JSON feeds."""
import json
import urllib.error
import urllib.request

from config import (
    REQUEST_TIMEOUT_SECONDS,
    STATION_INFORMATION_URL,
    STATION_STATUS_URL,
    USER_AGENT,
)


class FeedError(RuntimeError):
    """Raised when a Vélib' feed cannot be fetched or parsed."""


def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            raw_data = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        raise FeedError(f"The data provider returned HTTP {error.code} for {url}") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise FeedError(f"Could not reach the Vélib' data feed: {error}") from error

    try:
        return json.loads(raw_data)
    except json.JSONDecodeError as error:
        raise FeedError(f"The provider returned invalid JSON for {url}") from error


def _feed_stations(payload, feed_name):
    stations = payload.get("data", {}).get("stations")
    if not isinstance(stations, list):
        raise FeedError(f"The {feed_name} feed does not contain data.stations.")
    return stations


def _provider_updated_at(payload):
    # GBFS 1.0 feed uses lastUpdatedOther; some feeds also expose last_updated.
    value = payload.get("lastUpdatedOther", payload.get("last_updated"))
    if value is None:
        return None
    return str(value)


def fetch_station_feeds():
    """Fetch both feeds and return normalized records plus provider timestamps."""
    information_payload = fetch_json(STATION_INFORMATION_URL)
    status_payload = fetch_json(STATION_STATUS_URL)

    information = _feed_stations(information_payload, "station_information")
    status = _feed_stations(status_payload, "station_status")

    return {
        "information": information,
        "status": status,
        "information_updated_at": _provider_updated_at(information_payload),
        "status_updated_at": _provider_updated_at(status_payload),
    }
