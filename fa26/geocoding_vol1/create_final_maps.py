"""Generate Volume 1 visualizations from final SAM output; no geocoding calls."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import folium
import matplotlib
import numpy as np
from folium.plugins import HeatMap

matplotlib.use("Agg")
import matplotlib.pyplot as plt


parser = argparse.ArgumentParser()
parser.add_argument(
    "--input",
    type=Path,
    default=Path(__file__).resolve().parents[2]
    / "fa26"
    / "geocoding_output"
    / "vol1_sam",
)
parser.add_argument("--output", type=Path)
args = parser.parse_args()
output = args.output or args.input / "maps"
output.mkdir(parents=True, exist_ok=True)
with (args.input / "addresses_final.geojson").open(encoding="utf-8") as handle:
    features = json.load(handle)["features"]

points = {kind: Counter() for kind in ("Home", "Work")}
sources = Counter()
occupations = Counter()
for feature in features:
    longitude, latitude = feature["geometry"]["coordinates"]
    properties = feature["properties"]
    kind = properties["address_type"]
    points[kind][(latitude, longitude)] += 1
    sources[properties["source"]] += 1
    occupation = properties.get("occupation", "").strip()
    if kind == "Work" and occupation:
        occupations[occupation] += 1

map_view = folium.Map(location=[42.35, -71.07], zoom_start=12, tiles="OpenStreetMap")
for kind in points:
    layer = folium.FeatureGroup(
        name=f"{kind} — {sum(points[kind].values()):,} candidate entries",
        show=kind == "Home",
    )
    HeatMap(
        [[latitude, longitude, count] for (latitude, longitude), count in points[kind].items()],
        radius=12,
        blur=15,
    ).add_to(layer)
    layer.add_to(map_view)
folium.LayerControl(collapsed=False).add_to(map_view)
map_view.get_root().html.add_child(
    folium.Element(
        '<div style="position:fixed;bottom:25px;left:15px;z-index:9999;'
        'background:white;color:black;padding:12px;max-width:320px;font:14px Arial">'
        "<b>1916 Boston City Directory | Volume 1</b><br>"
        "Modern candidate locations, not individually historically verified. "
        "Heat intensity represents address entries, including repeated locations.</div>"
    )
)
map_view.save(str(output / "interactive_map.html"))

for kind, name in (("Home", "residential"), ("Work", "workplace")):
    coordinates = np.array(
        [(longitude, latitude, count) for (latitude, longitude), count in points[kind].items()]
    ).reshape((-1, 3))
    figure, axis = plt.subplots(figsize=(9, 8))
    if len(coordinates):
        heatmap = axis.hexbin(
            coordinates[:, 0],
            coordinates[:, 1],
            C=coordinates[:, 2],
            reduce_C_function=np.sum,
            gridsize=85,
            bins="log",
            mincnt=1,
        )
        figure.colorbar(heatmap, ax=axis, label="Address entries per cell (log scale)")
    else:
        axis.text(0.5, 0.5, "No candidate locations", ha="center", va="center")
    axis.set(
        title=f"1916 Boston directory | {name.title()} candidate density",
        xlabel="Longitude",
        ylabel="Latitude",
    )
    axis.set_aspect(1 / np.cos(np.deg2rad(42.35)))
    figure.text(
        0.1,
        0.02,
        "Coordinate grid, no basemap. Modern candidate locations; historical accuracy not established.",
        fontsize=9,
    )
    figure.tight_layout(rect=(0, 0.05, 1, 1))
    figure.savefig(output / f"{name}_density.png", dpi=160)
    plt.close(figure)


def bars(counter, title, filename, label):
    items = counter.most_common(15)[::-1]
    figure, axis = plt.subplots(figsize=(10, 7))
    axis.barh([item[0] for item in items], [item[1] for item in items])
    axis.set(title=title, xlabel=label)
    figure.tight_layout()
    figure.savefig(output / filename, dpi=160)
    plt.close(figure)


bars(
    occupations,
    "Most frequent historical occupations | geocoded workplace entries",
    "occupation_distribution.png",
    "Workplace address entries",
)
bars(sources, "Final candidate locations by geocoding source", "geocoding_sources.png", "Address entries")
with (args.input / "summary.csv").open(encoding="utf-8-sig", newline="") as handle:
    summary = list(csv.DictReader(handle))
status_counts = Counter()
for row in summary:
    status_counts[row["status"]] += int(row["count"])
bars(
    Counter({key: value for key, value in status_counts.items() if key != "missing"}),
    "Outcomes for nonempty address entries",
    "geocoding_coverage.png",
    "Address entries",
)
print("Candidate entries:", sum(sources.values()), "Maps saved to", output)
