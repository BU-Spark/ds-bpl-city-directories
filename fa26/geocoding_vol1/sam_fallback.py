"""Boston SAM modern address-point fallback; preserves Census results."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import requests

from reconcile_geocoding import ALIASES, HOODS, SUFFIX, distance, point


URL = "https://gis.boston.gov/arcgis/rest/services/SAM/Live_SAM_Address/MapServer/1/query"
ROOT = Path(__file__).resolve().parents[2] / "fa26" / "geocoding_output"
OUTPUT = ROOT / "vol1_sam"
CACHE = OUTPUT / "sam_pages"
TOWNS = set(
    "cambridge brookline somerville medford malden everett chelsea revere winthrop "
    "quincy milton newton watertown waltham belmont arlington melrose dedham needham "
    "lynn salem braintree weymouth swampscott beverly".split()
)


def canon(value):
    tokens = re.findall(r"[a-z0-9]+", value.lower())
    return " ".join(
        ALIASES.get(token, token)
        if token not in ("n", "s", "e", "w") or index == 0 and len(tokens) > 1
        else token
        for index, token in enumerate(tokens)
    )


def parse(address):
    value = " ".join(address.lower().split()).strip(" ,.;")
    value = re.sub(r"^rooms?\s+", "", value)
    value = re.sub(r"\s+(?:rooms?|suite|floor)\s+\d+$", "", value)
    city = "boston"
    for locality in sorted(HOODS | TOWNS | {"boston"}, key=len, reverse=True):
        if value.endswith(" " + locality):
            value = value[: -len(locality)].strip(" ,")
            city = locality
            break
    if city in TOWNS or re.search(r"\b(and|at|corner|cor)\b", value):
        return None
    match = re.fullmatch(r"([1-9]\d*)\s+([a-z][a-z .'-]*)", value)
    if not match:
        return None
    street = canon(match[2])
    explicit = street.split()[-1] in SUFFIX
    if len(street) == 1 and city != "south boston":
        return None
    return match[1], street, city, explicit


def get(params):
    response = requests.get(URL, params={"f": "json", **params}, timeout=120)
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise RuntimeError(data["error"])
    return data


def load():
    CACHE.mkdir(parents=True, exist_ok=True)
    manifest = CACHE / "ids.json"
    if not manifest.exists():
        ids = get({"where": "1=1", "returnIdsOnly": "true"})["objectIds"]
        manifest.write_text(json.dumps(sorted(ids)), encoding="utf-8")
    ids = json.loads(manifest.read_text(encoding="utf-8"))
    index = defaultdict(set)
    for start in range(0, len(ids), 100):
        chunk = ids[start : start + 100]
        page = CACHE / f"{start}.json"
        if not page.exists():
            data = get(
                {
                    "objectIds": ",".join(map(str, chunk)),
                    "outFields": "objectid,street_number,full_street_name,mailing_neighborhood,unit",
                    "returnGeometry": "true",
                    "outSR": 4326,
                }
            )
            if {feature["attributes"]["objectid"] for feature in data["features"]} != set(chunk):
                raise RuntimeError("Incomplete SAM page")
            page.write_text(json.dumps(data), encoding="utf-8")
        data = json.loads(page.read_text(encoding="utf-8"))
        for feature in data["features"]:
            attributes = feature["attributes"]
            geometry = feature.get("geometry") or {}
            number = str(attributes.get("street_number") or "").strip()
            street = canon(attributes.get("full_street_name") or "")
            neighborhood = (
                attributes.get("mailing_neighborhood") or ""
            ).lower().strip()
            if (
                attributes.get("unit")
                or not number.isdigit()
                or not street
                or not (-71.3 < geometry.get("x", 0) < -70.9 and 42.2 < geometry.get("y", 0) < 42.5)
            ):
                continue
            value = (
                street,
                neighborhood,
                round(geometry["x"], 7),
                round(geometry["y"], 7),
            )
            index[number, street].add(value)
            if street.split()[-1] in SUFFIX and len(street.split()) > 1:
                index[number, street.rsplit(" ", 1)[0]].add(value)
        if start % 10000 == 0:
            print("SAM records loaded:", min(start + 100, len(ids)), "/", len(ids), flush=True)
    return index


def match(query, index):
    if not query:
        return None
    number, street, city, explicit = query
    values = index.get((number, street), set())
    values = {
        value
        for value in values
        if (not explicit or value[0] == street) and (city == "boston" or value[1] == city)
    }
    return next(iter(values)) if len(values) == 1 else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    index = load()
    counts = Counter()
    features = []
    unresolved = []
    source = ROOT / "vol1_reconciled" / "vol1_geocoded_reconciled.csv"
    destination = OUTPUT / ("pilot.csv" if args.pilot else "vol1_geocoded_final.csv")
    with source.open(encoding="utf-8-sig", newline="") as source_handle, destination.open(
        "w", encoding="utf-8-sig", newline=""
    ) as destination_handle:
        reader = csv.DictReader(source_handle)
        fields = [
            "status",
            "source",
            "confidence",
            "longitude",
            "latitude",
            "matched_address",
            "historical_verification",
        ]
        writer = csv.DictWriter(
            destination_handle,
            fieldnames=reader.fieldnames
            + [kind + "_delivery_" + field for kind in ("Home", "Work") for field in fields],
        )
        writer.writeheader()
        for row_index, row in enumerate(reader):
            if args.pilot and row_index >= 1000:
                break
            for kind in ("Home", "Work"):
                prefix = kind + "_final_"
                values = {field: row[prefix + field] for field in fields}
                query = parse(row[kind + " address"])
                candidate = (
                    match(query, index)
                    if values["status"]
                    not in ("missing", "candidate_match", "review_coordinate_conflict")
                    else None
                )
                if candidate:
                    street, neighborhood, longitude, latitude = candidate
                    old = point(row, kind + "_") if row[kind + "_status"] == "Match" else None
                    if old is None or distance(old, (longitude, latitude)) <= 50:
                        values.update(
                            status="candidate_match",
                            source="Boston_SAM",
                            confidence="sam_unique_modern_address",
                            longitude=longitude,
                            latitude=latitude,
                            matched_address=f"{query[0]} {street}, {neighborhood}, MA",
                        )
                row.update(
                    {
                        kind + "_delivery_" + field: value
                        for field, value in values.items()
                    }
                )
                counts[kind, values["status"], values["source"]] += 1
                if values["status"] == "candidate_match":
                    features.append(
                        {
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [
                                    float(values["longitude"]),
                                    float(values["latitude"]),
                                ],
                            },
                            "properties": {
                                "record_id": row["geocode_record_id"],
                                "address_type": kind,
                                "occupation": row["Occupation"],
                                "source": values["source"],
                                "confidence": values["confidence"],
                                "historical_verification": "not_verified",
                            },
                        }
                    )
                elif values["status"] != "missing":
                    unresolved.append(
                        {
                            "record_id": row["geocode_record_id"],
                            "address_type": kind,
                            "address": row[kind + " address"],
                            "status": values["status"],
                        }
                    )
            writer.writerow(row)

    print("Candidate points:", len(features), "Unresolved:", len(unresolved))
    print(counts)
    if not args.pilot:
        (OUTPUT / "addresses_final.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": features}),
            encoding="utf-8",
        )
        for name, rows, columns in (
            (
                "summary.csv",
                [
                    dict(address_type=key[0], status=key[1], source=key[2], count=count)
                    for key, count in sorted(counts.items())
                ],
                ["address_type", "status", "source", "count"],
            ),
            (
                "unresolved.csv",
                unresolved,
                ["record_id", "address_type", "address", "status"],
            ),
        ):
            with (OUTPUT / name).open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)


if __name__ == "__main__":
    main()
