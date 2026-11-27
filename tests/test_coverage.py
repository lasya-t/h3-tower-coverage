import h3
import pytest

from coverage.data import DEAD_ZONES, km, readings, towers
from coverage.hexes import POOR_DBM, best_new_site, detection, summarise


@pytest.fixture(scope="module")
def data():
    tw = towers()
    return tw, readings(tw, n=60_000)


def test_towers_stay_out_of_the_park():
    tw = towers()
    park = next(z for z in DEAD_ZONES if z[0].startswith("park"))
    assert (km(tw.lat.to_numpy(), tw.lon.to_numpy(), park[1], park[2]) > park[3]).all()


def test_every_reading_lands_in_exactly_one_cell(data):
    _, rd = data
    cells = summarise(rd, 8, towers())
    assert cells.readings.sum() == len(rd)
    assert all(h3.get_resolution(c) == 8 for c in cells.index)


def test_status_follows_the_threshold(data):
    tw, rd = data
    cells = summarise(rd, 7, tw)
    known = cells[cells.status != "unknown"]
    assert ((known.status == "poor") == (known.median_dbm < POOR_DBM)).all()


def test_smoothing_cuts_unknown_cells_and_keeps_precision(data):
    tw, rd = data
    raw, smooth = detection(summarise(rd, 8, tw)), detection(summarise(rd, 8, tw, smooth=True))
    assert smooth["unknown"] < raw["unknown"]
    assert smooth["recall"] > raw["recall"]
    assert smooth["precision"] > 0.85


def test_too_fine_a_grid_leaves_most_cells_unknown(data):
    tw, rd = data
    d = detection(summarise(rd, 9, tw))
    assert d["unknown"] > d["cells"] / 2


def test_new_site_sits_near_poor_coverage(data):
    _, rd = data
    site = best_new_site(rd)
    assert site["poor_readings_within_reach"] > 0
    assert site["km_from_its_centre"] < 3
