"""Find where a traced surface slipped onto a neighbouring layer, and move those parts back.

    python fix_surface.py SURFACE OUT --prediction URL

SURFACE     a traced surface in the public tifxyz format (x.tif, y.tif, z.tif, meta.json), of any node spacing
OUT         folder for the result: the repaired surface as tifxyz, one node every 6 voxels, with these maps on the same grid:
              slip.tif       voxels along the normal from the given surface to the sheet it started on (NaN: unknown)
              warning.tif    0 fine, 1 at least 6 voxels away from that sheet, 255 unknown
              agreement.tif  how alike neighbouring profiles are, 0 to 1
              misfit.tif     how badly a node fits its neighbours, in voxels
              moved.tif      how far the repair moved each node, in voxels
              remaining.tif  voxels between the repaired surface and that sheet; the rules against folds and contacts
                             can hold a part back
prediction  the published surface prediction of the same scan (OME-Zarr, uint8), a url or a folder
level       some predictions were made on a smaller copy of the scan. Level 2 means a quarter of the size, and stands as L2
            in the name of the prediction. SURFACE, OUT and the start point stay in voxels of the full scan. The maps
            and all distances named here are in voxels of the prediction.

The result is relative to the start point: the sheet there is taken as the right one, and the surface near it stays still.
Without --start the seed in meta.json is used. If there is none, the sheet that most of the surface lies on is the right one.
With --cut, parts that are still more than 6 voxels from that sheet are taken out of the result."""
import argparse
import json
import os
import sys
import time

import numpy as np


def most_common_sheet(points, found, near=3.0):
    """A node on the sheet that most of the surface lies on, or None if the start point is on it already."""
    slip, area, known = found['slip'], found['area'], found['known']
    bins = np.arange(-60, 61)
    amount = np.histogram(slip[known], np.append(bins, 61) - 0.5, weights=area[known])[0]
    usual = bins[np.convolve(amount, np.ones(5), 'same').argmax()]
    if abs(usual) <= near:
        return None
    rows, columns = np.nonzero(found['mask'])
    there = known & (np.abs(slip - usual) <= near)
    if not there.any():
        return None
    middle = [np.average(v[there], weights=area[there]) for v in (rows, columns)]
    # A node near the middle of that part, where neighbours agree.
    cost = np.hypot(rows - middle[0], columns - middle[1]) + 1e9 * ~there + 100 * (1 - found['agreement'])
    k = cost.argmin()
    return points[rows[k], columns[k]].tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('surface')
    parser.add_argument('out')
    parser.add_argument('--prediction', required=True)
    parser.add_argument('--level', type=int, default=0, help='level of the scan the prediction was made at (default 0)')
    parser.add_argument('--start', type=float, nargs=3, metavar=('Z', 'Y', 'X'), help='a point on the right sheet, in voxels of the scan')
    parser.add_argument('--cut', action='store_true', help='leave out the parts that could not be brought back')
    parser.add_argument('--cache-mb', type=int, default=1500)
    args = parser.parse_args()
    if os.path.exists(args.out):
        sys.exit(f'{args.out} exists already')

    from layerslip import repair, slip, surface
    from layerslip.volume import Volume

    clock, shrink = time.time(), 2 ** args.level
    given, spacing, meta = surface.load(args.surface, shrink)
    points = surface.resample(given, spacing)
    present = surface.exists(points)
    if not present.any():
        sys.exit('the surface is empty')
    if args.start:
        start, source = [v / shrink for v in args.start], 'given'
    elif isinstance(meta.get('seed'), list) and len(meta['seed']) == 3:
        start, source = [v / shrink for v in meta['seed'][::-1]], 'seed in meta.json'       # stored as x, y, z
    else:
        rows, columns = np.nonzero(present)
        k = np.hypot(rows - np.median(rows), columns - np.median(columns)).argmin()
        start, source = points[rows[k], columns[k]].tolist(), 'sheet of most of the surface'
    volume = Volume(args.prediction, args.cache_mb)
    found = slip.measure(points, start, volume)
    if source.startswith('sheet'):
        better = most_common_sheet(points, found)
        if better:
            start = better
            found = slip.measure(points, start, volume)
    fixed, report = repair.repair(points, found)

    known, area = found['known'], found['area']
    off = known & (np.abs(found['slip']) >= slip.OFF)
    out = slip.maps(found)
    out['moved'] = np.where(found['mask'], np.linalg.norm(fixed - points, axis=-1), np.nan).astype(np.float32)
    left = out['remaining'] = repair.remaining(points, fixed, found)
    held = np.abs(np.nan_to_num(left[found['mask']])) > slip.OFF
    if args.cut:
        fixed = repair.cut(fixed, left)
    report.update(start_zyx=[float(v) * shrink for v in start], start_from=source, start_to_surface_voxels=round(found['miss'], 2),
                  nodes=int(found['mask'].sum()), share_known=round(float(area[known].sum() / area.sum()), 4),
                  share_slipped=round(float(area[off].sum() / area.sum()), 4),
                  share_not_brought_back=round(float(area[held].sum() / area.sum()), 4), cut=args.cut, level=args.level, seconds=round(time.time() - clock, 1))
    surface.save(args.out, fixed, meta, out, shrink)
    json.dump(dict(surface=os.path.abspath(args.surface), prediction=args.prediction, **report),
              open(os.path.join(args.out, 'report.json'), 'w'), indent=1)
    print(json.dumps(report, indent=1))
    if not known.any():
        print('warning: the prediction is empty around this surface, so nothing could be measured', file=sys.stderr)
    if found['miss'] > 10:
        print('warning: the start point is far from the surface, so the sheet it began on is not certain', file=sys.stderr)


if __name__ == '__main__':
    main()
