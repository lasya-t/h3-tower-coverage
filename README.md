# h3-tower-coverage

Finding weak mobile coverage from drive-test readings with Uber's H3 hexagon grid, and picking where one
new tower would help most.

The data is synthetic so the answer is known: 58 towers around Philadelphia, a simple distance-loss model, and
three planted trouble spots (a river valley, a high-rise canyon, and a park nobody built in). 120,000 signal
readings (RSRP) are scattered unevenly around it with noise on top. Because the noise-free signal is known
everywhere, every hexagon can be scored against the truth.

A hexagon is **poor** when its median RSRP is below -110 dBm, and **unknown** when it has fewer than 20 readings.

## Results

`python -m coverage` (from `src/`, or with `PYTHONPATH=src`):

| resolution | km² per cell | smoothing | cells | unknown | precision | recall |
|---|---|---|---|---|---|---|
| 6 | 36.1 | no | 32 | 1 | 1.000 | 0.625 |
| 7 | 5.16 | no | 163 | 7 | 1.000 | 0.807 |
| 7 | 5.16 | yes | 163 | 0 | 1.000 | 0.860 |
| 8 | 0.74 | no | 1,018 | 75 | 0.907 | 0.766 |
| **8** | **0.74** | **yes** | **1,018** | **2** | **0.919** | **0.897** |
| 9 | 0.105 | no | 6,760 | 4,605 | 0.917 | 0.006 |
| 9 | 0.105 | yes | 6,760 | 165 | 0.901 | 0.875 |

What this shows:

- **Big cells are precise but blind.** At resolution 6 everything flagged is truly bad, but a 36 km² cell
  averages a small dead spot away, so more than a third of the weak cells are missed.
- **Small cells starve.** At resolution 9 most cells get too few readings and end up unknown: recall falls to
  0.6%. Nothing is wrong with the data; the grid is just finer than the drive tests.
- **Borrowing from neighbours fixes most of it.** A sparse cell takes the readings of its six neighbours
  (`grid_disk(cell, 1)`). At resolution 8 that cuts unknown cells from 75 to 2 and lifts recall from 0.77 to
  0.90 with precision unchanged. Resolution 8 with smoothing is the setting I'd use.
- **The planted zones are found but not all of them fully.** At resolution 8, 7 of the 16 cells inside the
  zones are flagged. Of the other 9, 7 are close enough to a tower that the true signal stays above -110 dBm,
  so leaving them ok is right. The last 2 are true misses: their true signal is just under the line, and the
  measured median came out at -109.4 and -107.0 dBm.

### Where to put one new tower

Every cell with many poor readings is a candidate; the score is how many poor readings fall within 1.5 km of it.
The winner is cell `882a1348e5fffff` (40.0045, -75.209): 448 poor readings in reach, 3.2% of all poor readings,
0.51 km from the centre of the planted river-valley zone. That cell is itself one of the two misses above: its
median reads ok, yet it has the most weak readings around it. Counting poor readings in reach finds it
where a per-cell median doesn't.

`docs/coverage_map.html` shows the resolution-8 result: green ok, red poor, grey unknown, blue towers, and the
suggested site. Cells of one status are merged into a single shape, which keeps the file at about 90 KB
instead of 1 MB.

## Layout

```
src/coverage/data.py      towers, dead zones, the noise-free signal, noisy readings
src/coverage/hexes.py     binning, smoothing, status, scoring, new-site search
src/coverage/mapping.py   folium map
tests/                    pytest
```

## Run

```
pip install -r requirements.txt
PYTHONPATH=src python -m coverage
pytest -q
```

## Limits

The propagation model is a single log-distance curve with flat extra loss in the zones: no terrain, no
buildings, no sectors, no load. Real drive tests also cluster on roads, which this data only roughly copies.
The new-site search counts readings, not people or traffic, so it favours wherever the drive tests happened
to go.
