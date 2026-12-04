import argparse
import csv
import hashlib
import json
import random
import re
import time
from collections import Counter
from pathlib import Path

import requests


parser = argparse.ArgumentParser()
parser.add_argument("--pilot", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[2] / "fa26" / "geocoding_output"
out = root / "vol1_improved"
out.mkdir(exist_ok=True)
source = root / "vol1" / "vol1_geocoded.csv"
with source.open(encoding="utf-8-sig", newline="") as handle:
    rows = list(csv.DictReader(handle))

localities = (
    "west roxbury|jamaica plain|south boston|east boston|hyde park|dorchester|"
    "charlestown|roslindale|roxbury|brighton|allston|mattapan|cambridge|brookline|"
    "somerville|medford|malden|everett|chelsea|revere|winthrop|quincy|milton|newton|"
    "watertown|waltham|belmont|arlington|melrose|dedham|needham|lynn|salem|braintree|"
    "weymouth|swampscott|beverly|boston"
)
hoods = set(localities.split("|")[:12])
suffixes = {
    "st": "street",
    "ave": "avenue",
    "av": "avenue",
    "pl": "place",
    "ct": "court",
    "rd": "road",
    "sq": "square",
    "ter": "terrace",
    "pk": "park",
    "blvd": "boulevard",
    "ln": "lane",
    "cir": "circle",
    "dr": "drive",
}


def canon(value):
    tokens = re.findall(r"[a-z0-9]+", value.lower())
    return " ".join(suffixes.get(token, token) for token in tokens)


def prepare(raw):
    value = " ".join(raw.lower().split()).strip(" ,.;")
    value = re.sub(r"^rooms?\s+", "", value)
    if not value:
        return None, "missing"
    if re.search(r"\b(and|at|corner|cor)\b|\d\s*[-/]\s*\d", value):
        return None, "complex_address"
    value = re.sub(r"\s+(?:rooms?|suite|floor)\s+\d+.*$", "", value)
    match = re.search(r"(?:,?\s+)(" + localities + r")$", value)
    city = match[1] if match else "boston"
    if match:
        value = value[: match.start()].strip(" ,")
    if not re.fullmatch(r"[1-9]\d*\s+[a-z][a-z .'-]*", value):
        return None, "insufficient_address"
    street = canon(value)
    tokens = street.split()
    explicit = tokens[-1] in set(suffixes.values()) | {
        "row",
        "way",
        "walk",
        "parkway",
        "alley",
        "lane",
        "highway",
    }
    if not explicit:
        if len(tokens[-1]) == 1 and not (
            city == "south boston" and tokens[-1] in "abcdefghijklmno"
        ):
            return None, "insufficient_address"
        street += " street"
    return (street, city, explicit), "ready"


keys = {}
entries = []
for row in rows:
    for kind in ("Home", "Work"):
        query, status = prepare(row[kind + " address"])
        entries.append((row, kind, query, status))
        if query:
            keys[query[:2]] = hashlib.sha256(repr(query[:2]).encode()).hexdigest()[:24]

items = sorted(keys.items())
print("Records:", len(rows), "Unique revised queries:", len(items), flush=True)
if args.pilot:
    items = random.Random(1916).sample(items, min(500, len(items)))

results = {}
for start in range(0, len(items), 5000):
    chunk = items[start : start + 5000]
    tag = hashlib.sha256(repr(chunk).encode()).hexdigest()[:16]
    input_path = out / f"input_{tag}.csv"
    result_path = out / f"result_{tag}.csv"
    with input_path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(
            (record_id, query[0], query[1], "MA", "") for query, record_id in chunk
        )
    expected = {record_id for _, record_id in chunk}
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
                result_path.write_bytes(response.content)
            with result_path.open(encoding="utf-8-sig", newline="") as handle:
                data = list(csv.reader(handle))
            if len(data) != len(expected) or {
                row[0] for row in data if len(row) >= 3
            } != expected:
                raise ValueError("Invalid response")
            break
        except (ValueError, requests.RequestException) as error:
            result_path.unlink(missing_ok=True)
            print(error, flush=True)
            time.sleep(10 * (attempt + 1))
    else:
        raise SystemExit("Batch failed; rerun to resume cached batches")
    results.update((row[0], row) for row in data)
    print("Completed", start + len(chunk), "/", len(items), flush=True)


def assess(query, result):
    if not result:
        return "request_failed", None
    if result[2] != "Match":
        return result[2], None
    try:
        parts = result[4].split(",")
        longitude, latitude = map(float, result[5].split(","))
        city = parts[1].strip().lower()
        expected = query[1]
        if (
            canon(parts[0]) != query[0]
            or (city != expected and not (expected in hoods and city == "boston"))
            or not (-74 < longitude < -69 and 41 < latitude < 43)
        ):
            return "review_mismatch", None
        return "Match", (longitude, latitude)
    except (ValueError, IndexError):
        return "invalid_response", None


if args.pilot:
    print("API outcomes:", Counter(row[2] for row in results.values()))
    print(
        "Strict candidate outcomes:",
        Counter(assess((*query, True), results[record_id])[0] for query, record_id in items),
    )
    raise SystemExit

counts = Counter()
transitions = Counter()
failures = []
features = []
for row, kind, query, status in entries:
    old_status = row[kind + "_status"]
    result = results.get(keys[query[:2]]) if query else None
    coordinates = None
    if query:
        status, coordinates = assess(query, result)
    values = {
        "status": status,
        "query": query[0] if query else "",
        "city": query[1] if query else "",
        "matched_address": result[4] if result and len(result) > 4 else "",
        "match_type": result[3] if result and len(result) > 3 else "",
        "longitude": "",
        "latitude": "",
        "confidence": "",
        "historical_verification": "not_verified",
    }
    if coordinates:
        values.update(
            longitude=coordinates[0],
            latitude=coordinates[1],
            confidence="explicit_suffix_candidate"
            if query[2]
            else "inferred_suffix_candidate",
        )
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": coordinates},
                "properties": {
                    "record_id": row["geocode_record_id"],
                    "address_type": kind,
                    "occupation": row["Occupation"],
                    "confidence": values["confidence"],
                },
            }
        )
    elif status != "missing":
        failures.append(
            {
                "record_id": row["geocode_record_id"],
                "address_type": kind,
                "address": row[kind + " address"],
                "status": status,
            }
        )
    for field, value in values.items():
        row[kind + "_v2_" + field] = value
    counts[kind, status] += 1
    transitions[kind, old_status, status] += 1


def write_csv(name, data, fields):
    with (out / name).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)


write_csv("vol1_geocoded_improved.csv", rows, list(rows[0]))
write_csv(
    "unmatched_v2.csv",
    failures,
    ["record_id", "address_type", "address", "status"],
)
write_csv(
    "comparison.csv",
    [
        dict(address_type=key[0], first_pass=key[1], second_pass=key[2], count=value)
        for key, value in transitions.items()
    ],
    ["address_type", "first_pass", "second_pass", "count"],
)
(out / "addresses_v2.geojson").write_text(
    json.dumps({"type": "FeatureCollection", "features": features}),
    encoding="utf-8",
)
print(counts)
