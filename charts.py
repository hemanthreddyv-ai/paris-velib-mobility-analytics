"""Matplotlib chart generation for the web dashboard."""
from io import BytesIO

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analytics import get_history, get_latest_stations


def station_availability_chart():
    stations = get_latest_stations(limit=1000)
    if not stations:
        return None

    # Show the 15 stations with the highest bicycle availability.
    selected = sorted(stations, key=lambda row: row["bikes_available"], reverse=True)[:15]
    selected.reverse()
    names = [row["name"][:34] for row in selected]
    values = [row["bikes_available"] for row in selected]

    figure, axis = plt.subplots(figsize=(10, 5.2))
    axis.barh(names, values)
    axis.set_title("15 stations with the most bicycles available")
    axis.set_xlabel("Bicycles available in the latest snapshot")
    axis.grid(axis="x", alpha=0.2)
    axis.set_axisbelow(True)
    figure.tight_layout()

    output = BytesIO()
    figure.savefig(output, format="png", dpi=140, bbox_inches="tight")
    plt.close(figure)
    output.seek(0)
    return output.getvalue()


def historical_availability_chart():
    history = get_history(limit=48)
    if not history:
        return None

    labels = [row["captured_at"].replace("T", " ")[:16] for row in history]
    bikes = [row["bikes_available"] for row in history]

    figure, axis = plt.subplots(figsize=(10, 4.2))
    axis.plot(labels, bikes, marker="o", linewidth=1.8)
    axis.set_title("Total bicycles available across collected snapshots")
    axis.set_ylabel("Bicycles available")
    axis.set_xlabel("Collection time")
    axis.grid(alpha=0.22)
    axis.tick_params(axis="x", rotation=35, labelsize=8)
    figure.tight_layout()

    output = BytesIO()
    figure.savefig(output, format="png", dpi=140, bbox_inches="tight")
    plt.close(figure)
    output.seek(0)
    return output.getvalue()
