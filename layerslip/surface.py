"""Surfaces in the public tifxyz format, resampled to one node every six voxels.

Everything inside this package uses z, y, x in voxels of the scan. Nodes without a surface are -1."""
import json
import os

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

SPACING = 6              # voxels between neighbouring nodes


def exists(points):
    return np.isfinite(points).all(-1) & (points > 0).all(-1)


def load(folder, shrink=1):
    """The surface as float32 nodes (rows, columns, 3), its own spacing in voxels, and its meta.json.
    With `shrink`, everything is in voxels of a copy of the scan that is this many times smaller."""
    meta = json.load(open(os.path.join(folder, 'meta.json')))
    points = np.stack([tifffile.imread(os.path.join(folder, f'{k}.tif')).astype(np.float32) for k in 'zyx'], -1)
    points = np.where(exists(points)[..., None], points / shrink, -1).astype(np.float32)
    row, column = (1 / s / shrink for s in meta['scale'])
    if not np.isclose(row, column, rtol=1e-3):
        raise ValueError('rows and columns must have the same scale')
    return points, float(row), meta


def resample(points, spacing):
    """Nodes six voxels apart, by linear interpolation. A surface that has this spacing already is not changed."""
    if np.isclose(spacing, SPACING, rtol=1e-3):
        return points.copy()
    present = exists(points)
    # Same grid as sampling every sixth voxel of a full-resolution surface.
    at = np.meshgrid(*(np.arange(0, int((n - 1) * spacing) + 1, SPACING) / spacing for n in present.shape), indexing='ij')
    nearest = distance_transform_edt(~present, return_distances=False, return_indices=True)
    filled = points[tuple(nearest)]
    out = np.stack([map_coordinates(filled[..., k], at, order=1) for k in range(3)], -1).astype(np.float32)
    out[map_coordinates(present.astype(np.float32), at, order=1) <= 0.999] = -1
    return out


def save(folder, points, meta, maps, shrink=1):
    """Write the surface in voxels of the full scan, and next to it one tif for every map (same rows and columns)."""
    os.makedirs(folder, exist_ok=True)
    points = np.where(exists(points)[..., None], points * shrink, -1)
    for k, name in enumerate('zyx'):
        tifffile.imwrite(os.path.join(folder, f'{name}.tif'), points[..., k].astype(np.float32), compression='deflate')
    for name, values in maps.items():
        tifffile.imwrite(os.path.join(folder, f'{name}.tif'), values, compression='deflate')
    present = points[exists(points)].astype(float)
    keep = {k: v for k, v in meta.items() if k not in ('scale', 'bbox', 'uuid', 'area_cm2', 'area_vx2', 'max_gen')}
    new = dict(type='seg', format='tifxyz', scale=[1 / (SPACING * shrink)] * 2, uuid=os.path.basename(os.path.abspath(folder)),
               bbox=[present.min(0)[::-1].tolist(), present.max(0)[::-1].tolist()])
    json.dump({**keep, **new}, open(os.path.join(folder, 'meta.json'), 'w'), indent=1)


def corners(mask):
    """The four corner nodes of every complete cell, as indices into the nodes of the mask."""
    index = np.full(mask.shape, -1, np.int32)
    index[mask] = np.arange(mask.sum())
    cells = np.stack([index[:-1, :-1], index[1:, :-1], index[:-1, 1:], index[1:, 1:]], -1)
    return cells[(cells >= 0).all(-1)]


def neighbours(mask, span=1, diagonal=False):
    """Pairs of nodes that lie `span` rows or columns apart, as indices into the nodes of the mask."""
    index = np.full(mask.shape, -1, np.int32)
    index[mask] = np.arange(mask.sum())
    pairs = [(index[:-span], index[span:]), (index[:, :-span], index[:, span:])]
    if diagonal:
        pairs += [(index[:-span, :-span], index[span:, span:]), (index[:-span, span:], index[span:, :-span])]
    return np.concatenate([np.stack([a[(a >= 0) & (b >= 0)], b[(a >= 0) & (b >= 0)]]) for a, b in pairs], axis=1)


def on_grid(values, mask, empty=0):
    """Values of the nodes in the mask, back on the full grid."""
    out = np.full((*mask.shape, *values.shape[1:]), empty, values.dtype)
    out[mask] = values
    return out


def normals_and_areas(points):
    """Smoothed unit normal and area of every node. The area is zero where no complete cell touches the node."""
    a, b, c, d = np.s_[:-1, :-1], np.s_[1:, :-1], np.s_[:-1, 1:], np.s_[1:, 1:]
    present = exists(points)
    cell = present[a] & present[b] & present[c] & present[d]
    q = np.where(present[..., None], points, 0.0).astype(np.float64)
    area, normal = np.zeros(present.shape), np.zeros(q.shape)
    for i, j, k in ((a, b, c), (b, d, c)):
        third = np.cross(q[j] - q[i], q[k] - q[i]) * cell[..., None] / 6
        for corner in (i, j, k):
            area[corner] += np.linalg.norm(third, axis=-1)
            normal[corner] += third
    normal = gaussian_filter(normal, (1, 1, 0), mode='constant', truncate=3)
    return area, normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-12)
