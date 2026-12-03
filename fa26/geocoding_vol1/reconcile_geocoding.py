"""Conservative reconciliation of Volume 1 Census candidates; no network calls."""

import csv
import json
import math
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "fa26" / "geocoding_output"
SOURCE = ROOT / "vol1_improved" / "vol1_geocoded_improved.csv"
OUTPUT = ROOT / "vol1_reconciled"
ALIASES = dict(
    st="street",
    av="avenue",
    ave="avenue",
    pl="place",
    ct="court",
    rd="road",
    sq="square",
    ter="terrace",
    pk="park",
    blvd="boulevard",
    ln="lane",
    cir="circle",
    dr="drive",
    n="north",
    s="south",
    e="east",
    w="west",
    first="1st",
    second="2nd",
    third="3rd",
    fourth="4th",
    fifth="5th",
    sixth="6th",
    seventh="7th",
    eighth="8th",
    ninth="9th",
    tenth="10th",
)
HOODS = set(
    "west roxbury|jamaica plain|south boston|east boston|hyde park|dorchester|"
    "charlestown|roslindale|roxbury|brighton|allston|mattapan".split("|")
)
SUFFIX = set(
    "street avenue place court road square terrace park boulevard lane circle "
    "drive row way walk parkway alley highway".split()
)


def canon(value):
    tokens = re.findall(r"[a-z0-9]+", value.lower())
    return " ".join(ALIASES.get(token, token) for token in tokens)


def point(row, prefix):
    try:
        longitude = float(row[prefix + "longitude"])
        latitude = float(row[prefix + "latitude"])
        return (longitude, latitude) if -74 < longitude < -69 and 41 < latitude < 43 else None
    except (ValueError, KeyError, TypeError):
        return None


def distance(first, second):
    longitude, latitude = map(math.radians, first)
    other_longitude, other_latitude = map(math.radians, second)
    haversine = (
        math.sin((other_latitude - latitude) / 2) ** 2
        + math.cos(latitude)
        * math.cos(other_latitude)
        * math.sin((other_longitude - longitude) / 2) ** 2
    )
    return 12742000 * math.asin(min(1, math.sqrt(haversine)))


def consistent(row, kind, prefix):
    query = canon(row[kind + "_v2_query"])
    city = row[kind + "_v2_city"].lower().strip()
    parts = row[prefix + "matched_address"].split(",")
    if not query or not city or len(parts) < 3:
        return False
    locality = parts[1].lower().strip()
    if not (locality == city or city in HOODS and locality == "boston"):
        return False
    return bool(re.match(r"^\d+\s", query)) and canon(parts[0]) == query


def choose(row, kind):
    first_prefix = kind + "_"
    second_prefix = kind + "_v2_"
    raw_address = row[kind + " address"].strip()
    first = point(row, first_prefix) if row[first_prefix + "status"] == "Match" else None
    second = (
        point(row, second_prefix)
        if row[second_prefix + "status"] == "Match"
        else None
    )
    separation = distance(first, second) if first and second else None
    if not raw_address:
        return "missing", "", "", None, separation
    if first and second and separation > 50:
        return "review_coordinate_conflict", "", "", None, separation
    if second and consistent(row, kind, second_prefix):
        confidence = (
            "agreement_candidate"
            if first
            else row[second_prefix + "confidence"] or "pass2_candidate"
        )
        return "candidate_match", "pass2", confidence, second, separation
    if (
        first
        and not second
        and row[second_prefix + "status"] == "review_mismatch"
        and consistent(row, kind, first_prefix)
        and row[first_prefix + "match_type"].lower() == "exact"
    ):
        return "candidate_match", "pass1", "rechecked_pass1_candidate", first, separation
    if first or second:
        return "review_candidate", "", "", None, separation
    status = (
        "insufficient_address"
        if row[second_prefix + "status"] == "missing"
        else row[second_prefix + "status"]
    )
    return status, "", "", None, separation


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    features = []
    unresolved = []
    seen = set()
    fields = [
        "status",
        "source",
        "confidence",
        "longitude",
        "latitude",
        "matched_address",
        "pass_distance_m",
        "historical_verification",
    ]
    with SOURCE.open(encoding="utf-8-sig", newline="") as source, (
        OUTPUT / "vol1_geocoded_reconciled.csv"
    ).open("w", encoding="utf-8-sig", newline="") as destination:
        reader = csv.DictReader(source)
        writer = csv.DictWriter(
            destination,
            fieldnames=reader.fieldnames
            + [kind + "_final_" + field for kind in ("Home", "Work") for field in fields],
        )
        writer.writeheader()
        for row in reader:
            record_id = row["geocode_record_id"]
            if record_id in seen:
                raise ValueError(f"Duplicate geocoding record id: {record_id}")
            seen.add(record_id)
            for kind in ("Home", "Work"):
                status, source_name, confidence, coordinates, separation = choose(row, kind)
                counts[kind, status] += 1
                prefix = kind + ("_v2_" if source_name == "pass2" else "_")
                values = {
                    "status": status,
                    "source": source_name,
                    "confidence": confidence,
                    "longitude": coordinates[0] if coordinates else "",
                    "latitude": coordinates[1] if coordinates else "",
                    "matched_address": row[prefix + "matched_address"] if coordinates else "",
                    "pass_distance_m": round(separation, 2) if separation is not None else "",
                    "historical_verification": "not_verified",
                }
                row.update(
                    {kind + "_final_" + field: value for field, value in values.items()}
                )
                if coordinates:
                    features.append(
                        {
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": coordinates,
                            },
                            "properties": {
                                "record_id": record_id,
                                "address_type": kind,
                                "occupation": row["Occupation"],
                                "confidence": confidence,
                                "source": source_name,
                                "historical_verification": "not_verified",
                            },
                        }
                    )
                elif status != "missing":
                    unresolved.append(
                        {
                            "record_id": record_id,
                            "address_type": kind,
                            "address": row[kind + " address"],
                            "status": status,
                            "pass1_status": row[kind + "_status"],
                            "pass2_status": row[kind + "_v2_status"],
                            "pass_distance_m": values["pass_distance_m"],
                        }
                    )
            writer.writerow(row)

    if sum(counts.values()) != 2 * len(seen):
        raise ValueError("Reconciliation count does not match processed records")
    if len(features) != sum(
        count for (kind, status), count in counts.items() if status == "candidate_match"
    ):
        raise ValueError("Reconciliation features do not match candidate counts")

    def write_csv(name, rows, columns):
        with (OUTPUT / name).open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    write_csv(
        "unresolved.csv",
        unresolved,
        [
            "record_id",
            "address_type",
            "address",
            "status",
            "pass1_status",
            "pass2_status",
            "pass_distance_m",
        ],
    )
    write_csv(
        "summary.csv",
        [
            {"address_type": kind, "status": status, "count": count}
            for (kind, status), count in sorted(counts.items())
        ],
        ["address_type", "status", "count"],
    )
    (OUTPUT / "addresses_reconciled.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )
    print(
        "Records:",
        len(seen),
        "Candidate features:",
        len(features),
        "Unresolved nonempty:",
        len(unresolved),
    )
    print(counts)


if __name__ == "__main__":
    main()
