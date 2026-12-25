"""Optional cross-check from one original tifxyz folder. Adds SciPy and tifffile."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

import score


def reconstruct(folder, source, window, offset):
    for name, expected in source["sha256"].items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} does not match the source in sources.json")
    planes = [tifffile.imread(folder / f"{k}.tif") for k in "zyx"]
    grid = np.stack(planes, -1).astype(np.float64)
    ok = np.isfinite(grid).all(-1) & (grid > 0).all(-1)
    distances = np.linalg.norm(np.diff(grid, axis=1), axis=-1)
    step = float(np.median(distances[ok[:, 1:] & ok[:, :-1]]))
    w = int(np.ceil(1560.0 / step))
    size = int(2 * w * step) + 1
    if w != window["half_width_nodes"] or size != window["canvas_px"]:
        raise ValueError("wrong sampling grid")

    # Crop in node coordinates. Extend the data for normal estimation only.
    y, x = window["center_ij"]
    padded = np.pad(grid, ((w, w), (w, w), (0, 0)), constant_values=-1)
    patch = padded[y:y + 2 * w + 1, x:x + 2 * w + 1].astype(np.float32)
    valid = np.isfinite(patch).all(-1) & (patch > 0).all(-1)
    index = distance_transform_edt(~valid, return_distances=False, return_indices=True)
    filled = patch[tuple(index)]
    axis = np.arange(size) / step
    coords = np.stack(np.meshgrid(axis, axis, indexing="ij"))
    mask = map_coordinates(valid.astype(np.float32), coords[:, ::6, ::6], order=1) > 0.999
    if mask.sum() != window["count"]:
        raise ValueError("wrong number of valid reference nodes")
    points, cols, rows = [], [], []
    for channel in filled.transpose(2, 0, 1):
        image = map_coordinates(channel, coords, order=1)
        points.append(image[::6, ::6].copy())
        smooth = gaussian_filter(image, step)
        cols.append(np.gradient(smooth, axis=1)[::6, ::6].copy())
        rows.append(np.gradient(smooth, axis=0)[::6, ::6].copy())
    n = np.cross(np.stack(cols[::-1], -1), np.stack(rows[::-1], -1))[..., ::-1]
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    q = np.stack(points, -1).astype(np.float64) + offset * n.astype(np.float64)
    return np.where(mask[..., None], q, -1.0)


def main():
    info = score.catalog()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=list(info["cases"]), metavar="ID")
    parser.add_argument("folder", type=Path, help="folder with the original x.tif, y.tif, z.tif, meta.json")
    args = parser.parse_args()
    try:
        manifest = json.loads((score.HERE / "sources.json").read_text(encoding="utf-8"))
        rec = info["cases"][args.case]
        q = reconstruct(args.folder, manifest["sources"][rec["reference"]],
                        manifest["windows"][args.case], rec["offset_vox"])
        reference = score.arrays(args.case)["reference"]
        err = float(np.max(np.abs(q - reference)))
        print(f"{args.case}  maximum absolute difference {err:.10g} voxels")
        if not err <= 1e-5:
            raise ValueError("reconstruction differs from supplied reference")
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
