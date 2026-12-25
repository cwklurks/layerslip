# Sources and limitations

## Data credits

The grid data in `cases/` are adaptations of the [Vesuvius Challenge data](https://scrollprize.org/data_segments). The scan data and derived grids carry the [Creative Commons Attribution–NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/) terms. Retain the attribution, source and license links, and indicate changes when reusing them. A software license on a surrounding project does not change the data terms.

**Dataset citation.** G. Angelotti, S. Parsons, S. Johnson, E. R. Dal Prà, J. Rudolph, P. Tafforeau, A. Mirone, P. Henderson, H. Schilling, F. McDonald, D. Josey, Y. Nader, C. S. Parker and W. B. Seales. *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. Vesuvius Challenge.

The five published reference surfaces are listed below. [sources.json](sources.json) gives the precise source locations, SHA-256 digests of the original three TIFF planes and metadata, and zero-based crop centers in the original row and column order. [cases.json](cases.json) links each case to a reference, scan and m7 prediction. The Vesuvius Challenge provided the scans and m7 predictions.

| Key | Scan | Published reference |
|---|---|---|
| 211 | PHerc0211 | Vesuvius Challenge, `20261028201525-crop1711-lines123-v9` |
| 343 | PHerc0343 | Erwin Nieuwlaar, [joined w047 and w048 spiral fit](https://github.com/Nieuwlaar/pherc343-first-letters/tree/e8370f1f88a211166056df62ea6fcfffe4a1063e/outputs/concat_w047-w048_R5B2_z9500-11000.tifxyz), [mesh terms](https://github.com/Nieuwlaar/pherc343-first-letters#license) |
| 841w00 | PHerc0841 | Vesuvius Challenge, `20260220213127-w00` |
| 841ag144 | PHerc0841 | Vesuvius Challenge, `20260220214732-auto_grown_20260220144552896` |
| 1447w058 | PHerc1447 | Vesuvius Challenge, `20260928183143-w058` |

The 0343 grid used here is 128 × 336 nodes. A similarly named reprocessed surface has 133 × 339 nodes. Use the pinned original. The two 0841 surfaces can cover overlapping physical areas. The second is labeled auto-grown. The references can contain their own defects.

## How these grids were made

1. Each surface supplies four places, labeled p16 to p19. We sampled possible centers on valid nodes and required a valid local neighborhood, sufficient surrounding coverage and a clear m7 peak near the start. This favors usable starting points. The candidate traces can still fail away from them.
2. Estimate the source grid step as the median distance between adjacent valid columns. Crop a square with half-width `ceil(1560 / step)` source nodes. Mask out-of-bounds and missing points. Fill holes from the nearest node for interpolation and normal estimation, resample bilinearly at a nominal voxel per pixel, then take every sixth sample. A point is present only when its interpolated validity exceeds .999. Derive normals from the cross product of column and row gradients after Gaussian smoothing with sigma equal to the estimated step in pixels.
3. For each place, try offsets from −9 through +9 voxels by 0.5 along these normals. Choose the largest mean m7 response on the central 11 × 11 nodes. The response must exceed half scale and the absolute offset must be under eight voxels. Apply this **one offset to the entire reference**, for every method. The included offsets range from −6 to +3.5 voxels. The center of the shifted reference defines the distance regions.
4. The local tracer started from an 11 × 11 patch of that registered reference. At each place one run used the center and seven runs used small random shifts of up to four grid steps per axis, with variations in growth parameters. We kept one of the eight traces by symmetric agreement with its peers. The selection used the traces themselves. The supplied repair used that trace, a point from its seed patch and the scan's m7 prediction, with no cutting. The registration, tracer and repair share a signal. The center exclusion in the score reduces direct credit for the known seed.
5. The included trace and repair are float32 grids. The registered reference is float64. The archives store lossless scaled coordinate differences, including a difference from trace to repair. `score.arrays` restores the coordinates and checks each file against its digest. No interpolation or further adjustment is done during decoding.

**Optional source check.** Put the four original files named in [sources.json](sources.json) into a folder for the corresponding surface. For a bucket URL append each filename to the given prefix. For 0343 use the original files in the linked Git revision. With SciPy and tifffile installed, run e.g. `python check_reference.py T841ag144p17_06 original_841ag144`. This verifies the input hashes and rebuilds the reference grid using the saved window and scalar offset. It does not reselect the place or re-estimate the offset. On the build machine all twenty reconstructed references agreed exactly, including the holes.

## Interpreting the comparisons

* This is a reusable test of repair from a known start. The answers and baseline outcomes are visible. Earlier methods were evaluated at these places. Use fresh held-out sites for a claim of generalization. The proximity score cannot prove a reading, a change of winding or correct physical sheet identity.
* The full study includes additional traces from the Vesuvius Challenge `vc_grow_seg_from_seed` program. Half of those starts were used during development (p10). The other half (p11) are reported separately. Earlier and later ATLAS groups are distinct patches, with scans in common. The ATLAS surfaces and the repair can share errors through surface prediction.
* The other program in the table is Jin Kan’s [tifxyz-mesh-correct-open v7](https://github.com/Kaymue-commits/tifxyz-mesh-correct-open/tree/fb81973cc88fa17a2c46670afef88499d3295027), using the default settings with CT and m7. It targets local errors. The small-patch references come from Qualzz20’s [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k). Only numerical results for those comparisons are included here.
* The four scans in the geometry package use native voxel sizes of about 8.64, 9.362 or 9.366 µm. Coordinates belong to the stated scan only. The distributed files contain neither volume chunks nor ink maps. Check the [current challenge rules](https://scrollprize.org/prizes) separately before using any data for challenge training or evaluation.
