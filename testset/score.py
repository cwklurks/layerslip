"""Score a surface in scan voxels. Only NumPy, Numba and the Python standard library.

Run "python score.py" to recompute every supplied trace and repair.
Run "python score.py --help" for scoring your own arrays or exporting the inputs.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
CUTS = (3, 5, 6, 10)
RADII = (650, 1450)


def triangles(grid):
    """Both halves of a cell require all four corners. Use the NE to SW diagonal."""
    a = np.asarray(grid)
    if a.ndim != 3 or a.shape[2] != 3 or a.dtype.kind not in "iuf":
        raise ValueError("expected a numeric (rows, columns, 3) grid in z, y, x order")
    valid = np.isfinite(a).all(-1) & (a > 0).all(-1)
    use = valid[:-1, :-1] & valid[1:, :-1] & valid[:-1, 1:] & valid[1:, 1:]
    nw, sw, ne, se = (q[use] for q in (a[:-1, :-1], a[1:, :-1], a[:-1, 1:], a[1:, 1:]))
    return np.concatenate((np.stack((nw, sw, ne), 1), np.stack((sw, se, ne), 1))).astype(np.float64)


@njit(inline="always")
def _edge(a, b, p):
    length2 = 0.0
    dot = 0.0
    for axis in range(3):
        d = b[axis] - a[axis]
        length2 += d * d
        dot += d * (p[axis] - a[axis])
    t = min(1.0, max(0.0, dot / max(length2, 1e-30)))
    d2 = 0.0
    for axis in range(3):
        d = p[axis] - a[axis] - t * (b[axis] - a[axis])
        d2 += d * d
    return d2


@njit(inline="always")
def _distance2(t, p):
    """Orthogonal projection inside the face, closest of the edges otherwise."""
    a, b, c = t[0], t[1], t[2]
    uu = uv = vv = up = vp = 0.0
    for axis in range(3):
        u = b[axis] - a[axis]
        v = c[axis] - a[axis]
        w = p[axis] - a[axis]
        uu += u * u
        uv += u * v
        vv += v * v
        up += u * w
        vp += v * w
    det = uu * vv - uv * uv
    s, r = up * vv - vp * uv, vp * uu - up * uv
    if det > 1e-18 and s >= 0 and r >= 0 and s + r <= det:
        s /= det
        r /= det
        d2 = 0.0
        for axis in range(3):
            d = p[axis] - a[axis] - s * (b[axis] - a[axis]) - r * (c[axis] - a[axis])
            d2 += d * d
        return d2
    return min(_edge(a, b, p), _edge(a, c, p), _edge(b, c, p))


@njit
def _bins(lo, hi, dims):
    """Index every grid box touched by each triangle's bounding box."""
    depth, height, width = dims
    ptr = np.zeros(depth * height * width + 1, np.int32)
    ids = np.empty(0, np.int32)
    cursor = np.empty(0, np.int32)
    total = 0
    for step in range(2):
        for i in range(len(lo)):
            if step == 0:
                entries = 1
                for k in range(3):
                    entries *= hi[i, k] - lo[i, k] + 1
                total += entries
                if total > 60000000:
                    raise ValueError("surface has too many large or stretched faces for the index")
            for z in range(lo[i, 0], hi[i, 0] + 1):
                for y in range(lo[i, 1], hi[i, 1] + 1):
                    base = (z * height + y) * width
                    for j in range(base + lo[i, 2], base + hi[i, 2] + 1):
                        if step == 0:
                            ptr[j + 1] += 1
                        else:
                            ids[cursor[j]] = i
                            cursor[j] += 1
        if step == 0:
            for j in range(1, len(ptr)):
                ptr[j] += ptr[j - 1]
            cursor = ptr.copy()
            ids = np.empty(total, np.int32)
    return ptr, ids


@njit
def _nearest(points, mesh, origin, dims, step, ptr, ids, limit):
    """Exact up to limit. Skip boxes too far from the point to improve the answer."""
    depth, height, width = dims
    out = np.full(len(points), np.inf)
    for i in range(len(points)):
        p = points[i]
        z, y, x = p[0] - origin[0], p[1] - origin[1], p[2] - origin[2]
        best = limit * limit
        for k in range(max(0, int(np.floor((z - limit) / step))),
                       min(depth, int(np.floor((z + limit) / step)) + 1)):
            dz = max(0.0, k * step - z, z - (k + 1) * step) ** 2
            if dz > best:
                continue
            for j in range(max(0, int(np.floor((y - limit) / step))),
                           min(height, int(np.floor((y + limit) / step)) + 1)):
                dy = dz + max(0.0, j * step - y, y - (j + 1) * step) ** 2
                if dy > best:
                    continue
                base = (k * height + j) * width
                for u in range(max(0, int(np.floor((x - limit) / step))),
                               min(width, int(np.floor((x + limit) / step)) + 1)):
                    if dy + max(0.0, u * step - x, x - (u + 1) * step) ** 2 > best:
                        continue
                    for t in range(ptr[base + u], ptr[base + u + 1]):
                        best = min(best, _distance2(mesh[ids[t]], p))
        if best < limit * limit:
            out[i] = np.sqrt(best)
    return out


def distances(points, mesh):
    """Find point-to-triangle distances through 10 voxels. Larger distances may be infinite."""
    if len(points) == 0 or len(mesh) == 0:
        return np.full(len(points), np.inf)
    step = 12.0
    low = mesh.min(axis=1)
    high = mesh.max(axis=1)
    origin = low.min(axis=0)
    extent = np.floor((high.max(axis=0) - origin) / step) + 1
    if not np.isfinite(extent).all() or np.prod(extent) > 30000000:
        raise ValueError("surface spans too many voxels for a local patch, check units and mask")
    dims = extent.astype(np.int64)
    lo = np.floor((low - origin) / step).astype(np.int64)
    hi = np.floor((high - origin) / step).astype(np.int64)
    ptr, ids = _bins(lo, hi, dims)
    return _nearest(points, mesh, origin, dims, step, ptr, ids, 10.00001)


def _directed(source, target, center, unit):
    centers = source.mean(axis=1)
    radius = np.linalg.norm(centers - center, axis=1)
    take = (radius > 120) & (radius <= max(RADII))
    tri = source[take]
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    # The radial restriction applies to source centroids only. Keep the entire target.
    return radius[take], area * unit, distances(centers[take], target)


def score(candidate, reference, center_zyx, voxel_um):
    """Return two records with areas in cm² and bidirectional scores at each distance."""
    center = np.asarray(center_zyx, dtype=np.float64)
    if center.shape != (3,) or not np.isfinite(center).all():
        raise ValueError("center must be three finite coordinates")
    if not np.isfinite(voxel_um) or voxel_um <= 0:
        raise ValueError("voxel_um must be positive and finite")
    unit = (float(voxel_um) / 10000.0) ** 2
    a, b = triangles(candidate), triangles(reference)
    ra, wa, da = _directed(a, b, center, unit)
    rb, wb, db = _directed(b, a, center, unit)
    result = []
    for outer in RADII:
        ma, mb = ra <= outer, rb <= outer
        area, ref = wa[ma].sum(), wb[mb].sum()
        row = dict(outer_vox=outer, candidate_cm2=float(area), reference_cm2=float(ref))
        for d in CUTS:
            p = wa[ma & (da <= d)].sum() / area if area else 0.0
            r = wb[mb & (db <= d)].sum() / ref if ref else 0.0
            row[f"P{d}"] = float(p)
            row[f"R{d}"] = float(r)
            row[f"F{d}"] = float(2 * p * r / (p + r)) if p + r else 0.0
        result.append(row)
    return result

def catalog():
    with (HERE / "cases.json").open(encoding="utf-8") as f:
        info = json.load(f)
    if info["format"] != 1:
        raise ValueError("unknown case format")
    return info


def _decode(u, reference=False):
    """Undo byte shuffle, zigzag coding and lossless integer finite differences."""
    size = 8 if reference else 4
    if u.dtype != np.uint8 or u.ndim != 4 or u.shape[:2] != (3, size):
        raise ValueError("invalid encoded array")
    b = np.ascontiguousarray(u.transpose(2, 3, 0, 1)).view(f"<i{size}")[..., 0]
    b = (b >> 1) ^ -(b & 1)
    if reference:
        b[1:] = b[1:].cumsum(0)
        b[:, 1:] = b[:, 1:].cumsum(1)
    b = b.cumsum(0).cumsum(1)
    return np.ldexp(b.astype(np.float64 if reference else np.float32), -43 if reference else -15)


def arrays(case, inputs_only=False):
    """Get XYZ grids in z, y, x order. Exporting inputs skips the answers."""
    entry = catalog()["cases"][case]
    path = HERE / "cases" / f"{case}.npz"
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(f"{case} failed its checksum")
    with np.load(path, allow_pickle=False) as f:
        trace = _decode(f["trace"])
        if inputs_only:
            return {"trace": trace}
        return dict(trace=trace, reference=_decode(f["reference"], True),
                    repair=trace + _decode(f["change"]))


def _export(dst, info, cases, answers):
    dst.mkdir(parents=True, exist_ok=False)
    keys = ("trace", "reference", "repair") if answers else ("trace",)
    for key in keys:
        (dst / key).mkdir()
    starts = {}
    for case in cases:
        entry = info["cases"][case]
        for name, grid in arrays(case, inputs_only=not answers).items():
            with (dst / name / f"{case}.npy").open("xb") as out:
                np.save(out, grid, allow_pickle=False)
        starts[case] = dict(scan=entry["scan"], seed_zyx=entry["seed_zyx"],
                            spacing_vox=info["spacing_vox"], **info["scans"][entry["scan"]])
    with (dst / "starts.json").open("x", encoding="utf-8") as f:
        json.dump(starts, f, indent=2)
        f.write("\n")
    print(f"Exported {len(cases)} cases to {dst} ({', '.join(keys)})")


def _expected():
    result = {}
    with (HERE / "runs.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["case"], row["method"], int(row["outer_vox"]))
            if key in result:
                raise ValueError(f"duplicate expected result for {key}")
            result[key] = row
    return result


def _summary(rows, info):
    print(" method    radius  cases  scans       F3       F5       F6      F10       P6       R6")
    for method in dict.fromkeys(r["method"] for r in rows):
        for outer in RADII:
            grouped = {}
            for row in rows:
                if row["outer_vox"] == outer and row["method"] == method:
                    scan = info["cases"][row["case"]]["scan"]
                    grouped.setdefault(scan, []).append([row[k] for k in ("F3", "F5", "F6", "F10", "P6", "R6")])
            if not grouped:
                continue
            mean = np.mean([np.mean(v, axis=0) for v in grouped.values()], axis=0)
            count = sum(map(len, grouped.values()))
            print(f" {method:<10} {outer:>4} {count:>6} {len(grouped):>6} " +
                  " ".join(f"{v:8.5f}" for v in mean))


def run(args):
    info = catalog()
    cases = args.case or list(info["cases"])
    if len(set(cases)) != len(cases):
        raise ValueError("case repeated")
    if args.list:
        for case in cases:
            print(case, info["cases"][case]["scan"])
        return
    if args.answers and args.export is None:
        raise ValueError("--answers needs --export")
    if args.export is not None:
        if args.csv is not None:
            raise ValueError("use --csv only when scoring")
        _export(args.export, info, cases, args.answers)
        return
    if args.csv is not None and args.csv.exists():
        raise FileExistsError(f"{args.csv} exists already")
    if args.candidate is not None:
        root = args.candidate
        if root.is_file() and len(cases) != 1:
            raise ValueError("a single array needs exactly one --case")
        files = {c: root / f"{c}.npy" if root.is_dir() else root for c in cases}
        missing = [str(p) for p in files.values() if not p.is_file()]
        if missing:
            raise FileNotFoundError(f"missing {len(missing)} candidate files, first is {missing[0]}")
        methods = ("candidate",)
        expected = None
    else:
        methods = ("trace", "repair") if args.source == "both" else (args.source,)
        expected = _expected()

    rows = []
    worst = 0.0
    for case in cases:
        entry = info["cases"][case]
        data = arrays(case)
        if expected is None:
            data["candidate"] = np.load(files[case], allow_pickle=False)
            if not isinstance(data["candidate"], np.ndarray):
                raise ValueError("a candidate must be a single .npy array")
        for method in methods:
            values = score(data[method], data["reference"], entry["score_center_zyx"],
                           info["scans"][entry["scan"]]["voxel_um"])
            for row in values:
                if args.outer and row["outer_vox"] != args.outer:
                    continue
                if expected is not None:
                    key = (case, method, row["outer_vox"])
                    original = expected[key]
                    for name, value in row.items():
                        delta = abs(value - float(original[name]))
                        if not np.isfinite(delta) or delta > 1e-10:
                            raise ValueError(f"{key} {name} differs from the stored value by {delta}")
                        worst = max(worst, delta)
                rows.append(dict(case=case, method=method, **row))
        if args.verbose:
            print(f"{case} completed", flush=True)
    _summary(rows, info)
    if expected is not None:
        print(f"Verified {len(rows)} rows against runs.csv (largest absolute difference {worst:.3g})")
    if args.csv is not None:
        with args.csv.open("x", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="list included cases and scan IDs")
    mode.add_argument("--source", choices=("trace", "repair", "both"), default="both",
                      help="verify saved grids against runs.csv (default both)")
    mode.add_argument("--candidate", type=Path, help="directory of CASE.npy grids, or one .npy with --case")
    mode.add_argument("--export", type=Path, help="create a new directory with the original grids and starts")
    parser.add_argument("--answers", action="store_true", help="also export the references and archived repairs")
    parser.add_argument("--case", action="append", choices=list(catalog()["cases"]), metavar="ID",
                        help="restrict to one case, repeat for several")
    parser.add_argument("--outer", type=int, choices=RADII, help="restrict reporting to one radius (default both)")
    parser.add_argument("--csv", type=Path, help="save the individual scores in a new CSV")
    parser.add_argument("--verbose", action="store_true")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
