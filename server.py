"""Local HTTP server for the dashboard and JSON API."""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from analytics import get_history, get_latest_stations, get_summary
from charts import historical_availability_chart, station_availability_chart
from config import DEFAULT_HOST, DEFAULT_PORT, STATIC_DIR
from database import initialize_database


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_png(self, content):
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        try:
            if parsed.path == "/api/health":
                return self._send_json({"ok": True})
            if parsed.path == "/api/summary":
                return self._send_json(get_summary())
            if parsed.path == "/api/stations":
                search = query.get("search", [""])[0]
                availability = query.get("availability", ["all"])[0]
                return self._send_json(
                    get_latest_stations(search=search, availability=availability)
                )
            if parsed.path == "/api/history":
                return self._send_json(get_history())
            if parsed.path == "/api/charts/stations.png":
                image = station_availability_chart()
                if image is None:
                    return self._send_json(
                        {"error": "No snapshot yet. Run collector.py first."}, 404
                    )
                return self._send_png(image)
            if parsed.path == "/api/charts/history.png":
                image = historical_availability_chart()
                if image is None:
                    return self._send_json(
                        {"error": "No history yet. Run collector.py first."}, 404
                    )
                return self._send_png(image)
        except Exception as error:
            print(f"Dashboard request failed for {parsed.path}: {error}")
            return self._send_json({"error": "The dashboard could not process this request."}, 500)

        return super().do_GET()

    def log_message(self, format_string, *args):
        # Keep normal request logging while making it clear this is the local dashboard.
        super().log_message(format_string, *args)


def main():
    initialize_database()
    server = ThreadingHTTPServer((DEFAULT_HOST, DEFAULT_PORT), DashboardHandler)
    print("Paris Vélib' Mobility Analytics dashboard")
    print(f"Open http://{DEFAULT_HOST}:{DEFAULT_PORT} in your browser.")
    print("Keep this terminal open while using the dashboard. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
