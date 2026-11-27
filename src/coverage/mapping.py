"""An HTML map: hexagons coloured by coverage, towers, and the suggested new site."""
from __future__ import annotations

from pathlib import Path

import folium
import h3
import pandas as pd

COLOURS = {"ok": "#2b8a3e", "poor": "#c92a2a", "unknown": "#adb5bd"}


def draw(cells: pd.DataFrame, towers: pd.DataFrame, site: dict, path: Path) -> Path:
    m = folium.Map(location=[39.97, -75.16], zoom_start=11, tiles="OpenStreetMap")
    # one merged shape per status keeps the file small (a polygon per cell made it ~1 MB)
    for status, group in cells.groupby("status"):
        shape = h3.cells_to_geo(list(group.index))
        folium.GeoJson(shape, style_function=lambda _, c=COLOURS[status]: {
            "fillColor": c, "color": c, "weight": 0, "fillOpacity": 0.45},
            tooltip=f"{status}: {len(group)} cells").add_to(m)
    for t in towers.itertuples():
        folium.CircleMarker([t.lat, t.lon], radius=3, color="#1c7ed6", fill=True, tooltip=t.tower_id).add_to(m)
    folium.Marker([site["lat"], site["lon"]], tooltip=f"suggested new site: {site['poor_readings_within_reach']} "
                                                      "poor readings within 1.5 km",
                  icon=folium.Icon(color="red", icon="plus")).add_to(m)
    path.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(path))
    return path
