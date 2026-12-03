import argparse
import csv
import hashlib
import json
import re
import time
from collections import Counter
from pathlib import Path

import requests


parser = argparse.ArgumentParser()
parser.add_argument("--volume", choices=["vol1"], required=True)
parser.add_argument("--pilot", action="store_true")
args = parser.parse_args()

root = Path(__file__).resolve().parents[2]
out = root / "fa26" / "geocoding_output" / args.volume
out.mkdir(parents=True, exist_ok=True)
files = sorted((root / "fa26" / "results" / "normalized").glob(args.volume + "-*.csv"))
if not files:
    raise FileNotFoundError(f"No normalized CSVs found for {args.volume}")

neighborhoods = (
    "west roxbury|jamaica plain|south boston|east boston|hyde park|dorchester|"
    "charlestown|roslindale|roxbury|brighton|allston|mattapan"
)


def query(address):
    value = " ".join(address.lower().strip().split())
    value = re.sub(r"^rooms?\s+", "", value)
    value = re.sub(r"\s+(?:room|rooms|suite|floor)\s+\d+.*$", "", value)
    value = value.strip(" ,.;:")
    if not re.match(r"^\d+\s+[a-z]", value) or re.search(r"\b(?:at|house at)\b", value):
        return None
    value = re.sub(r"\s+(" + neighborhoods + r")$", "", value)
    return value if re.match(r"^\d+\s+[a-z]", value) else None


rows = []
unique = {}
for file in files:
    with file.open(encoding="utf-8-sig", newline="") as handle:
        for index, row in enumerate(csv.DictReader(handle), 1):
            row["geocode_record_id"] = f"{file.stem}-{index}"
            rows.append(row)
            for kind in ("Home", "Work"):
                address_query = query(row[kind + " address"])
                row[kind + "_query"] = address_query or ""
                if address_query:
                    unique[address_query] = hashlib.sha256(
                        address_query.encode()
                    ).hexdigest()[:24]

items = sorted(unique.items())
print("Records:", len(rows), "Unique queries:", len(items), flush=True)
if args.pilot:
    items = items[:100]

results = {}
for start in range(0, len(items), 5000):
    chunk = items[start : start + 5000]
    key = hashlib.sha256(repr(chunk).encode()).hexdigest()[:16]
    input_path = out / f"input_{key}.csv"
    result_path = out / f"result_{key}.csv"
    with input_path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows((record_id, address, "Boston", "MA", "") for address, record_id in chunk)
    expected = {record_id for _, record_id in chunk}

    def parse(path):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            data = list(csv.reader(handle))
        if len(data) != len(expected) or {
            row[0] for row in data if len(row) >= 3
        } != expected:
            raise ValueError("Incomplete or invalid batch response")
        return data

    for attempt in range(3):
        try:
            if not result_path.exists():
                with input_path.open("rb") as handle:
                    response = requests.post(
                        "https://geocoding.geo.census.gov/geocoder/locations/addressbatch",
                        files={"addressFile": handle},
                        data={"benchmark": "Public_AR_Current"},
                        timeout=(30, 900),
                    )
                response.raise_for_status()
                temporary_path = result_path.with_suffix(".tmp")
                temporary_path.write_bytes(response.content)
                parse(temporary_path)
                temporary_path.replace(result_path)
            data = parse(result_path)
            break
        except (requests.RequestException, ValueError) as error:
            print("Batch error:", error, flush=True)
            result_path.unlink(missing_ok=True)
            time.sleep(10 * (attempt + 1))
    else:
        continue

    results.update((row[0], row) for row in data)
    print("Completed", start + len(chunk), "/", len(items), flush=True)

if args.pilot:
    print(Counter(row[2] for row in results.values()))
    print("Inspect result CSV in", out)
    raise SystemExit

fields = [
    "status",
    "match_type",
    "matched_address",
    "latitude",
    "longitude",
    "tigerline_id",
    "confidence",
    "historical_verification",
]
counts = Counter()
failures = []
geojson_path = out / "addresses.geojson"
with geojson_path.open("w", encoding="utf-8") as geojson:
    geojson.write('{"type":"FeatureCollection","features":[')
    first = True
    for row in rows:
        for kind in ("Home", "Work"):
            address_query = row[kind + "_query"]
            raw_address = row[kind + " address"]
            values = {field: "" for field in fields}
            values["status"] = (
                "missing" if not raw_address.strip() else "insufficient_address"
            )
            values["historical_verification"] = "not_verified"
            if address_query:
                result = results.get(unique[address_query])
                values["status"] = "request_failed" if result is None else result[2]
                if result and len(result) > 5 and result[2].lower() == "match":
                    values["match_type"] = result[3]
                    values["matched_address"] = result[4]
                    values["tigerline_id"] = result[6] if len(result) > 6 else ""
                    values["confidence"] = "candidate_review_required"
                    try:
                        longitude, latitude = map(float, result[5].split(","))
                        values["longitude"] = longitude
                        values["latitude"] = latitude
                        feature = {
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [longitude, latitude],
                            },
                            "properties": {
                                "record_id": row["geocode_record_id"],
                                "address_type": kind,
                                "query": address_query,
                                "matched_address": result[4],
                                "historical_verification": "not_verified",
                            },
                        }
                        if not first:
                            geojson.write(",")
                        json.dump(feature, geojson)
                        first = False
                    except ValueError:
                        values["status"] = "invalid_coordinates"
            counts[(kind, values["status"])] += 1
            if raw_address.strip() and values["status"].lower() != "match":
                failures.append(
                    {
                        "record_id": row["geocode_record_id"],
                        "address_type": kind,
                        "address": raw_address,
                        "query": address_query,
                        "status": values["status"],
                    }
                )
            for field, value in values.items():
                row[kind + "_" + field] = value
    geojson.write("]}")


def write_csv(name, data, columns):
    with (out / name).open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(data)


write_csv(args.volume + "_geocoded.csv", rows, list(rows[0]))
write_csv(
    "unmatched.csv",
    failures,
    ["record_id", "address_type", "address", "query", "status"],
)
write_csv(
    "summary.csv",
    [
        {"address_type": key[0], "status": key[1], "count": value}
        for key, value in counts.items()
    ],
    ["address_type", "status", "count"],
)
print(counts)
