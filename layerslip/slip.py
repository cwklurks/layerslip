"""Find where a traced surface has slipped onto a neighbouring layer.

At every node the surface prediction is sampled along the normal. The sheets of a rolled scroll show up there as a row
of peaks. Between two neighbouring nodes on one sheet the row of peaks stays where it is. When the surface slips towards
the next sheet, the row moves past the surface. That movement is measured between every pair of neighbours, and the best
fitting sum of all the movements, starting from the start point, says how far away the sheet is that the surface began on.

This is done five times. In every pass the profiles are first shifted by what is known so far, so that the sheets lie
flat and neighbouring profiles can be averaged, and the rest is measured again. Each pass ends on the middle of the
nearest sheet. No ink, no reference and no second trace is used."""
import numpy as np
from scipy import sparse
from scipy.ndimage import gaussian_filter, label
from scipy.sparse.linalg import splu

from .surface import neighbours, normals_and_areas, on_grid

REACH = 72                                                           # voxels sampled on either side of the surface
OFFSETS = np.arange(-REACH, REACH + 1, dtype=np.float32)
NEAR = np.arange(-36, 37, dtype=np.float32)                          # the part around the sheet that is compared
PERIODS = np.array([9, 11.5, 14, 17.5, 22, 27, 33], np.float32)      # distances between sheets, in voxels
WINDOW = 13.0                                                        # weight of the profile, a Gaussian around the sheet
LARGEST_STEP = 8.0                                                   # voxels between neighbours
TOLERANCE = 0.3                                                      # voxels; links that miss by more lose their weight
FARTHEST = 60.0                                                      # voxels; a slip beyond this is not followed
PASSES = (((1,), 0),) + (((1, 2), 1),) * 4                            # nodes between linked profiles; averaging over nodes
OFF = 6.0                                                            # voxels; from here on a node counts as slipped


def smooth(values, mask, sigma, **options):
    """Gaussian mean over the nodes of the mask, for one or more values a node."""
    total = gaussian_filter(on_grid(values, mask), (sigma, sigma) + (0,) * (values.ndim - 1), **options)[mask]
    weight = np.maximum(gaussian_filter(mask.astype(values.dtype), sigma, **options)[mask], 1e-9)
    return total / weight.reshape(-1, *(1,) * (values.ndim - 1))


def profiles(volume, points, normals, block=2400):
    """Prediction along the normal, 0 to 255: one row for every node."""
    out = np.empty((len(points), len(OFFSETS)), np.uint8)
    points, normals = points.astype(np.float32), normals.astype(np.float32)
    for k in range(0, len(points), block):
        out[k:k + block] = np.rint(volume.sample(points[k:k + block, None] + normals[k:k + block, None] * OFFSETS[None, :, None]))
    return out


def around(rows, slip, offsets):
    """The profiles read around the sheet that is `slip` voxels away from the surface, 0 to 1."""
    at = np.clip(offsets[None] + slip[:, None] + REACH, 0, 2 * REACH - 0.001)
    low = at.astype(np.int32)
    part = (at - low).astype(np.float32)
    row = np.arange(len(rows))[:, None]
    return (rows[row, low] * (1 - part) + rows[row, low + 1] * part) / np.float32(255)


def waves(rows):
    """Strength and phase of each period in each profile."""
    weight = np.exp(-0.5 * (NEAR / WINDOW) ** 2)
    wave = np.exp(2j * np.pi * NEAR[:, None] / PERIODS[None])
    wave = (wave - np.average(wave, weights=weight, axis=0)) * weight[:, None]
    return rows @ (wave / np.sqrt((weight * weight).sum())).astype(np.complex64)


def steps(wave, a, b, every=0.5):
    """How far the sheets move from node a to node b, in voxels, how alike the two profiles are then, and how much signal there is."""
    shifts = np.arange(-LARGEST_STEP, LARGEST_STEP + every / 2, every, dtype=np.float32)
    turn = np.exp(-2j * np.pi * shifts[None] / PERIODS[:, None]).astype(np.complex64)
    cross = wave[b] * wave[a].conj()
    energy = np.maximum(np.abs(wave[a]) ** 2, np.abs(wave[b]) ** 2).sum(1) + 1e-7
    match = (cross @ turn).real
    best, row = match.argmax(1), np.arange(len(a))
    top = match[row, best]
    inner = np.clip(best, 1, len(shifts) - 2)
    left, middle, right = (match[row, inner + k] for k in (-1, 0, 1))
    bend = left - 2 * middle + right
    fine = np.where((bend < 0) & (inner == best), 0.5 * (left - right) / np.where(bend < 0, bend, 1), 0)     # top of a parabola
    signal = 1 - np.exp(-np.minimum(10, np.abs(cross).sum(1)))
    return shifts[best] + every * np.clip(fine, -0.5, 0.5), np.maximum(top, 0) / energy, signal


def integrate(a, b, step, weight, fixed, rounds=6):
    """One value for every node so that differences between linked nodes match the steps; 0 around the start point.
    Every round trusts links less that did not fit in the one before."""
    links = np.arange(len(a), dtype=np.int32)
    difference = sparse.csr_matrix((np.tile([-1.0, 1.0], len(a)), (np.repeat(links, 2), np.stack((a, b), -1).ravel())),
                                   shape=(len(a), len(fixed)))
    trust = weight.astype(np.float64)
    for _ in range(rounds):
        weighted = difference.T @ sparse.diags(trust)
        system = (weighted @ difference + sparse.diags(1e-6 + 2.0 * fixed)).tocsc()
        # This ordering keeps a system of millions of nodes within seconds.
        value = splu(system, permc_spec='MMD_AT_PLUS_A', diag_pivot_thresh=0, options=dict(SymmetricMode=True)).solve(weighted @ step)
        error = step - (value[b] - value[a])
        trust = weight / np.sqrt(1 + (error / TOLERANCE) ** 2)
    return value, error


def settle(rows, slip, mask, reach=5):
    """From the estimate to the middle of the sheet that is nearest to it; no change where there is none."""
    offsets = np.arange(-reach, reach + 1, dtype=np.float32)
    near = smooth(around(rows, slip, offsets), mask, 1, truncate=2.5)
    weight = np.maximum(near - 0.15, 0) * np.exp(-0.5 * (offsets / 3.0) ** 2)
    total = weight.sum(1)
    return np.where(total > 0.2, (weight * offsets).sum(1) / np.maximum(total, 1e-6), 0)


def follow(rows, mask, centre):
    """Distance along the normal from every node to the sheet the surface started on, and how well each node fits its links."""
    row, column = np.nonzero(mask)
    around_start = ((abs(row - centre[0]) <= 3) & (abs(column - centre[1]) <= 3)).astype(float)
    slip = np.zeros(len(rows))
    for spans, averaged in PASSES:
        flat = around(rows, slip, NEAR)
        wave = waves(smooth(flat, mask, averaged, truncate=2.5) if averaged else flat)
        found = []
        for span in spans:
            a, b = neighbours(mask, span)
            step, match, signal = steps(wave, a, b)
            found.append((a, b, step, (0.002 + match ** 4 * signal) / span ** 0.5, match))
        a, b, step, weight, match = (np.concatenate(k) for k in zip(*found))
        change, error = integrate(a, b, step, weight, around_start)
        slip = np.clip(slip + change, -FARTHEST, FARTHEST)
        slip = slip + settle(rows, slip, mask)
    slip = slip + settle(rows, slip, mask)
    count = np.maximum(1, np.bincount(a, minlength=len(row)) + np.bincount(b, minlength=len(row)))
    agreement, misfit = ((np.bincount(a, weights=v, minlength=len(row)) + np.bincount(b, weights=v, minlength=len(row))) / count
                         for v in (match, np.abs(error)))
    return slip, agreement, misfit


def nearest_node(points, mask, start):
    """Row and column of the node of a complete cell that is nearest to the start point, and its distance."""
    distance = np.linalg.norm(points[mask].astype(np.float64) - np.asarray(start, float), axis=1)
    k = int(distance.argmin())
    return tuple(int(i[k]) for i in np.nonzero(mask)), float(distance[k])


def measure(points, start, volume):
    """Slip of every node, in voxels along its normal, relative to the start point.

    Returns a dictionary. `mask` marks the nodes of complete cells; `slip`, `agreement`, `misfit`, `known` and `normal`
    have one entry for each of them. Nodes that are not `known` have no signal or no connection to the start."""
    area, normal = normals_and_areas(points)
    mask = area > 0
    if not mask.any():
        raise ValueError('the surface has no complete cell')
    centre, miss = nearest_node(points, mask, start)
    parts, _ = label(mask)
    rows = profiles(volume, points[mask], normal[mask])
    slip, agreement, misfit = follow(rows, mask, centre)
    signal = (np.abs(waves(around(rows, np.zeros(len(rows)), NEAR))) ** 2).sum(1)
    known = (parts[mask] == parts[centre]) & (signal > 1e-6)
    return dict(mask=mask, centre=centre, miss=miss, area=area[mask], normal=normal[mask], slip=slip,
                agreement=agreement, misfit=misfit, known=known)


def maps(found):
    """The measurements as grids: slip in voxels, and a warning (0 fine, 1 slipped, 255 unknown)."""
    mask, known = found['mask'], found['known']
    out = {name: on_grid(np.where(known, found[name], np.nan).astype(np.float32), mask, np.nan) for name in ('slip', 'agreement', 'misfit')}
    out['warning'] = on_grid(np.where(known, np.abs(found['slip']) >= OFF, 255).astype(np.uint8), mask, 255)
    return out
