
import pandas as pd
import folium
from folium.plugins import HeatMap
from pathlib import Path

root = Path(__file__).resolve().parents[2]
folder = root / "fa26/geocoding_output/vol2"

df = pd.read_csv(
    folder / "vol2_geocoded.csv",
    low_memory=False
)

m = folium.Map(
    location=[42.34, -71.08],
    zoom_start=12,
    tiles="OpenStreetMap"
)

for kind, gradient in [
    ("Home", {0.2: "blue", 0.5: "cyan", 1: "darkblue"}),
    ("Work", {0.2: "yellow", 0.5: "orange", 1: "red"})
]:
    columns = [
        f"{kind}_latitude",
        f"{kind}_longitude"
    ]

    points = df.loc[
        df[f"{kind}_status"] == "Match",
        columns
    ].dropna()

    layer = folium.FeatureGroup(
        name=f"{kind} addresses ({len(points):,})",
        show=(kind == "Home")
    )

    HeatMap(
        points.values.tolist(),
        radius=12,
        blur=15,
        gradient=gradient
    ).add_to(layer)

    layer.add_to(m)

folium.LayerControl().add_to(m)

title = """
<h3 style="position:fixed; top:10px; left:60px;
z-index:9999; background:white; padding:12px;">
1916 Boston City Directory — Volume 2<br>
<small>First-pass geocoded locations;
historical accuracy not verified</small>
</h3>
"""

m.get_root().html.add_child(folium.Element(title))

output = folder / "vol2_interactive_map.html"
m.save(str(output))

print("Map saved to:", output)
