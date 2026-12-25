# Real tracing errors on four Herculaneum scrolls

Can a repair bring a trace back onto the intended sheet? This set contains **20 input traces**, the corresponding registered reference surfaces and the 20 outputs of the layerslip repair. All three are 3-D grids in scan coordinates. No volume, model, network access or graphics card is needed to score them. For sources, registration and limits see [SOURCES.md](SOURCES.md).

## Try one, then score all twenty

Use Python with NumPy and Numba. Run these commands in this directory. The first call includes compilation time.

```
python score.py --case T841ag144p17_06
python score.py --csv replay.csv
python test_score.py
python table.py
```

For the example on PHerc0841 the six-voxel F1 goes from 0.18245 to 0.31853 in the larger region. The second command recomputes and checks all 80 rows in [runs.csv](runs.csv). The last command reconstructs the wider study from [results.csv](results.csv).

| Supplied grids | Outer radius | F1 at 3 | F1 at 5 | F1 at 6 | F1 at 10 |
|---|---:|---:|---:|---:|---:|
| Trace | 650 | .42984 | .53671 | .57295 | .66363 |
| Repair | 650 | .45141 | .56657 | .60557 | .70096 |
| Trace | 1450 | .26965 | .34442 | .37089 | .43532 |
| Repair | 1450 | .29780 | .38198 | .41139 | .48219 |

The table averages cases within each scan, then gives each of the four scans equal weight. At 1450 and six voxels, 19 cases improve and one gets slightly worse. Inspect `T841w00p16_02` for the loss and `T1447w058p16_02` for the largest gain. An improvement can leave substantial errors.

## Score your own method

```
python score.py --list
python score.py --export inputs
python score.py --candidate inputs/trace --outer 650 --csv baseline.csv
```

The export writes `inputs/trace/CASE.npy` and `inputs/starts.json`. Each entry in the JSON gives a start point, grid spacing, scan ID, shape, voxel size and public prediction location. Use **only those inputs** for the method. The third command scores an unchanged copy. Replace `inputs/trace` with the folder containing your grids. Supply all twenty files or use `--case ID` for a subset. All destinations must be new.

* Save a single numeric `.npy` per case with shape `(rows, columns, 3)`, **z, y, x** last, in native scan voxels. The supplied grids have a nominal six-voxel spacing. Your rows and columns can differ. Every finite point with all three coordinates positive is present. Use `(-1, -1, -1)` for a hole.
* A single array also works with `python score.py --case T841ag144p17_06 --candidate my_result.npy`. To inspect the answers separately use `python score.py --export inspection --answers`. This adds `reference/` and `repair/`.
* From Python, `score.arrays(case)` returns the three grids. `score.arrays(case, inputs_only=True)` decodes only the trace. `score.score(grid, reference, center_zyx, voxel_um)` returns both radius records. The CLI supplies the right center and voxel size for each case.

### Optional trip through the repair program

The adapter requires tifffile. These commands assume the repair program is one directory above this one, its dependencies are installed, and `work/` is new. **The repair step reads the public m7 prediction over the network** unless you replace its URL with a local copy of that array. The adapter and scorer stay offline.

```
URL=$(python tifxyz.py write T841ag144p17_06 work/input)
python ../fix_surface.py work/input work/output --prediction "$URL" --cache-mb 1100
python tifxyz.py read work/output work/output.npy
python score.py --candidate work/output.npy --case T841ag144p17_06
```

The adapter writes the seed in x, y, z order in `meta.json` as expected by the repair tool. It reverses that convention for NumPy.

## Exactly what counts

The unit is the native scan voxel. Six voxels span approximately 52 to 56 µm here. For each four-corner cell, use the two triangles separated by the top-right to bottom-left diagonal. Skip the whole cell if any corner is missing.

1. Take source triangles whose centroids have Euclidean distance **greater than 120 and at most 650 or 1450** from `score_center_zyx` in [cases.json](cases.json). The fixed center can differ from the seed handed to the repair. The exclusion keeps the seed patch out of the score.
2. Measure each centroid to the closest point of any triangle on the **entire** opposite mesh. A distance equal to the cutoff counts. At each cutoff, precision P is the share of candidate area close to the reference. Reverse the direction to get recall R, the share of reference area close to the candidate.
3. F1 is `2 P R / (P + R)`. An empty denominator scores zero. The area columns in the CSV are in cm². The score measures geometric proximity. Two neighboring sheets can be closer than the cutoff. A torn edge, fold or missing reference region can also affect it.

The larger radius reproduces the original long-trace comparison. The smaller one isolates the area near the start. A point close to the trace in grid coordinates can be far away in 3-D, and vice versa.

## Rebuild the larger study

`python table.py` needs only NumPy. Use `python table.py --json` for both baselines, unrounded values and the count of changes smaller than .005. This recomputes the estimates from the recorded areas for 298 surfaces. Only the 20 cases above include geometry for repeating the underlying measurement.

| Group | Surfaces | What a scan contributes |
|---|---:|---|
| own | 24 | Mean six-voxel F1 of the selected trace at each place, 5 scans |
| official | 96 | Mean six-voxel F1 of 12 traces at each of 8 places, then mean of places, 4 scans |
| atlas | 116 | Total covered area divided by total reference area across the small patches in that scan, 21 scans |
| later | 62 | Same coverage measure on new patches in 16 of those scans |

The **own without 0358** row is the twenty files above. The other rows below the four main rows are subsets. Do not add them again. The two small-patch rows use a different measure. They test coverage at reference vertices beyond 100 voxels from the starting point, assigning each vertex one third of each incident triangle’s area. They do not penalize extra candidate area. The long-trace rows use F1 at radius 1450.

Each scan counts equally. For 50,000 paired draws, sample scans with replacement, then places within each drawn scan with replacement. Keep the twelve repeats of an official start together and apply the same draws to all three methods. The range uses the 2.5th and 97.5th percentiles of the paired changes. A single scan gets no range. Few scans, shared prediction errors and reuse of locations limit the inference. On the later half of the official starts alone, the range for improvement over the trace includes zero.

In `results.csv`, `trace`, `v7` and `repair` denote the input, the comparison program and layerslip. At six voxels, `area_cm2` and `matched_cm2` refer to the candidate, `covered_cm2` to the reference and `score` to the row metric. Suffixes 3, 5 and 10 give scores at other distances where recorded. Blank fields were not measured. `sequence` restores the original draw order after sorting. `wave` separates the two rounds of official starts. Small-patch identifiers preserve grouping without giving locations. The history, credits and sampling limits are in [SOURCES.md](SOURCES.md).

Tested with Python 3.12.3, NumPy 2.5.5 and Numba 0.68.1 on Linux. To check file integrity from this folder on Linux run `sha256sum -c SHA256SUMS`.
