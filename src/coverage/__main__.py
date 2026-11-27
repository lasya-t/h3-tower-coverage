"""python -m coverage   (writes docs/coverage_map.html)"""
from pathlib import Path

import pandas as pd

from coverage.data import readings, towers
from coverage.hexes import best_new_site, detection, summarise
from coverage.mapping import draw

pd.set_option("display.width", 180)


def main() -> None:
    tw = towers()
    rd = readings(tw)
    print(f"towers={len(tw)}  readings={len(rd):,}  median signal {rd.rsrp_dbm.median():.1f} dBm")
    rows = []
    for res in (6, 7, 8, 9):
        for smooth in (False, True):
            rows.append({"resolution": res, "neighbour_smoothing": smooth, **detection(summarise(rd, res, tw, smooth=smooth))})
    print("\n== finding weak coverage (median RSRP < -110 dBm), scored against the noise-free signal")
    print(pd.DataFrame(rows).to_string(index=False))
    site = best_new_site(rd)
    print("\n== best spot for one new tower", site)
    out = draw(summarise(rd, 8, tw, smooth=True), tw, site, Path("docs/coverage_map.html"))
    print(f"\nwrote {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
