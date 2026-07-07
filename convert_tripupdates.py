import json
import argparse
from collections import defaultdict
from datetime import datetime
from openpyxl import Workbook


def convert_tripupdates(input_file: str, output_file: str) -> None:
    with open(input_file, "r", encoding="utf-8") as f:
        feed = json.load(f)

    arrivals_by_stop = defaultdict(list)

    for entity in feed.get("entity", []):
        trip_update = entity.get("tripUpdate", {})
        trip = trip_update.get("trip", {})

        route_id = trip.get("routeId", "")
        vehicle_id = trip_update.get("vehicle", {}).get("id", "")

        for stop_update in trip_update.get("stopTimeUpdate", []):
            stop_id = stop_update.get("stopId")
            arrival_time = stop_update.get("arrival", {}).get("time")

            if not stop_id or not arrival_time:
                continue

            epoch = int(arrival_time)
            formatted_time = datetime.fromtimestamp(epoch).strftime("%H:%M:%S")

            arrivals_by_stop[stop_id].append({
                "epoch": epoch,
                "arrival": formatted_time,
                "route": route_id,
                "vehicle": vehicle_id,
            })

    wb = Workbook()
    ws = wb.active
    ws.title = "Arrivals by Stop"

    headers = ["Stop ID"]
    for i in range(1, 5):
        headers.extend([f"Arrival {i}", f"Route {i}", f"Vehicle {i}"])

    ws.append(headers)

    for stop_id in sorted(arrivals_by_stop.keys(), key=str):
        arrivals = sorted(arrivals_by_stop[stop_id], key=lambda x: x["epoch"])[:4]

        row = [stop_id]
        for item in arrivals:
            row.extend([item["arrival"], item["route"], item["vehicle"]])

        while len(row) < len(headers):
            row.append("")

        ws.append(row)

    wb.save(output_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Convert GTFS-rt Trip Updates JSON into arrivals-by-stop Excel format."
    )
    parser.add_argument("input_file", help="Path to GTFS-rt Trip Updates JSON file")
    parser.add_argument("output_file", help="Path for output .xlsx file")

    args = parser.parse_args()
    convert_tripupdates(args.input_file, args.output_file)