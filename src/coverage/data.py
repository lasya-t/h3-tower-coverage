"""Towers around Philadelphia and signal readings reported by phones.

Signal (RSRP, dBm) falls with distance from the nearest tower, plus terrain loss in three planted dead
zones (a river valley, a stretch of dense high-rises, a park with no nearby tower) and random noise.
Readings cluster where people are, so some areas have thousands of samples and others almost none.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CENTER = (39.97, -75.16)
DEAD_ZONES = [  # (name, lat, lon, radius_km, extra loss dB)
    ("river valley", 40.005, -75.215, 1.2, 22),
    ("high-rise canyon", 39.952, -75.165, 0.6, 18),
    ("park without a tower", 40.03, -75.10, 1.5, 25),
]


def km(lat1, lon1, lat2, lon2):
    dy = (lat2 - lat1) * 111.0
    dx = (lon2 - lon1) * 111.0 * np.cos(np.radians((lat1 + lat2) / 2))
    return np.sqrt(dx ** 2 + dy ** 2)


def towers(n: int = 60, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    lat = CENTER[0] + rng.normal(0, 0.05, n)
    lon = CENTER[1] + rng.normal(0, 0.06, n)
    keep = km(lat, lon, DEAD_ZONES[2][1], DEAD_ZONES[2][2]) > 2.5  # nobody built in the park
    return pd.DataFrame({"tower_id": [f"T{i:03d}" for i in range(n)], "lat": lat, "lon": lon})[keep].reset_index(drop=True)


def expected_rsrp(lat, lon, tw: pd.DataFrame) -> np.ndarray:
    """The signal the propagation model predicts with no noise: distance loss plus dead-zone terrain loss."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    d = np.min(np.stack([km(lat, lon, t.lat, t.lon) for t in tw.itertuples()]), axis=0)
    rsrp = -70 - 22 * np.log10(np.maximum(d, 0.05) / 0.05)
    for _, zl, zo, r, loss in DEAD_ZONES:
        dz = km(lat, lon, zl, zo)
        rsrp = np.where(dz < r, rsrp - loss * (1 - dz / r), rsrp)
    return rsrp


def readings(tw: pd.DataFrame, n: int = 120_000, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # people cluster: 70% near towns (around towers), 30% spread out
    near = rng.random(n) < 0.7
    pick = rng.integers(0, len(tw), n)
    lat = np.where(near, tw.lat.to_numpy()[pick] + rng.normal(0, 0.008, n), CENTER[0] + rng.uniform(-0.12, 0.12, n))
    lon = np.where(near, tw.lon.to_numpy()[pick] + rng.normal(0, 0.01, n), CENTER[1] + rng.uniform(-0.15, 0.15, n))
    d = np.min(np.stack([km(lat, lon, t.lat, t.lon) for t in tw.itertuples()]), axis=0)
    rsrp = -70 - 22 * np.log10(np.maximum(d, 0.05) / 0.05) + rng.normal(0, 6, n)
    zone = np.full(n, "", dtype=object)
    for name, zl, zo, r, loss in DEAD_ZONES:
        inside = km(lat, lon, zl, zo) < r
        rsrp = np.where(inside, rsrp - loss * (1 - km(lat, lon, zl, zo) / r), rsrp)
        zone[inside] = name
    return pd.DataFrame({"lat": lat, "lon": lon, "rsrp_dbm": np.round(rsrp, 1), "true_zone": zone})
