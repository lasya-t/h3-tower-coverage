"""Bin readings into H3 cells, classify coverage, and pick where a new tower helps most."""
from __future__ import annotations

import h3
import numpy as np
import pandas as pd

from coverage.data import DEAD_ZONES, expected_rsrp, km

POOR_DBM = -110  # median RSRP below this: calls drop and data crawls


def to_cells(rd: pd.DataFrame, res: int) -> pd.Series:
    return pd.Series([h3.latlng_to_cell(a, b, res) for a, b in zip(rd.lat, rd.lon)], index=rd.index)


def summarise(rd: pd.DataFrame, res: int, tw: pd.DataFrame, min_samples: int = 20, smooth: bool = False) -> pd.DataFrame:
    """Per hexagon: readings, median signal and a status. With `smooth`, a sparse cell borrows the readings
    of its immediate neighbours (grid disk k=1) instead of being 'unknown'."""
    cells = to_cells(rd, res)
    g = rd.groupby(cells).rsrp_dbm
    out = pd.DataFrame({"readings": g.size(), "median_dbm": g.median()})
    if smooth:
        by_cell = {c: v.to_numpy() for c, v in g}
        for c in out.index[out.readings < min_samples]:
            pool = np.concatenate([by_cell[n] for n in h3.grid_disk(c, 1) if n in by_cell])
            if len(pool) >= min_samples:
                out.loc[c, ["median_dbm", "readings"]] = [float(np.median(pool)), len(pool)]
    out["status"] = np.where(out.readings < min_samples, "unknown",
                             np.where(out.median_dbm < POOR_DBM, "poor", "ok"))
    centers = [h3.cell_to_latlng(c) for c in out.index]
    out["lat"], out["lon"] = [c[0] for c in centers], [c[1] for c in centers]
    out["in_dead_zone"] = [any(km(a, b, zl, zo) < r for _, zl, zo, r, _ in DEAD_ZONES) for a, b in centers]
    # truth: what the noise-free propagation model says at the cell centre
    out["truly_poor"] = expected_rsrp(out.lat, out.lon, tw) < POOR_DBM
    return out


def detection(cells: pd.DataFrame) -> dict:
    """How well 'poor' cells match where the noise-free signal is truly below the threshold."""
    flagged, truth = cells.status == "poor", cells.truly_poor
    tp = int((flagged & truth).sum())
    return {"cells": len(cells), "poor": int(flagged.sum()), "unknown": int((cells.status == "unknown").sum()),
            "precision": round(tp / max(flagged.sum(), 1), 3), "recall": round(tp / max(truth.sum(), 1), 3),
            "truly_poor_cells_unknown": int((truth & (cells.status == "unknown")).sum()),
            "dead_zone_cells_flagged": f"{int((cells.in_dead_zone & flagged).sum())}/{int(cells.in_dead_zone.sum())}",
            "km2_per_cell": round(h3.average_hexagon_area(h3.get_resolution(cells.index[0]), unit="km^2"), 3)}


def best_new_site(rd: pd.DataFrame, res: int = 8, reach_km: float = 1.5) -> dict:
    """Candidate = any res-8 cell; score = poor readings within `reach_km` of its centre."""
    poor = rd[rd.rsrp_dbm < POOR_DBM]
    cells = to_cells(poor, res)
    cand = cells.value_counts().index[:300]  # the cells with most poor readings, as candidates
    best = None
    for c in cand:
        lat, lon = h3.cell_to_latlng(c)
        n = int((km(poor.lat.to_numpy(), poor.lon.to_numpy(), lat, lon) < reach_km).sum())
        if best is None or n > best[1]:
            best = (c, n, lat, lon)
    zone = min(DEAD_ZONES, key=lambda z: km(best[2], best[3], z[1], z[2]))
    return {"cell": best[0], "lat": round(best[2], 4), "lon": round(best[3], 4), "poor_readings_within_reach": best[1],
            "share_of_all_poor_readings": round(best[1] / len(poor), 3),
            "nearest_planted_zone": zone[0], "km_from_its_centre": round(float(km(best[2], best[3], zone[1], zone[2])), 2)}
