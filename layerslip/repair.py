"""Move the slipped parts of a surface back to the sheet it started on, without folding or tearing it."""
import heapq

import numpy as np
from numba import njit
from scipy.ndimage import distance_transform_edt

from .contacts import contacts
from .slip import OFF, smooth
from .surface import SPACING, corners, exists, neighbours, on_grid

IGNORED, WHOLE = 4.0, 10.0       # voxels; a smaller slip is left alone, a larger one is undone in full
SPREAD = 2.5             # nodes over which the movement is smoothed
STILL = 5                # nodes around the start point that never move
BEND = 0.5               # movement within a triangle, as a share of its smaller width: below 1 it cannot flip
SPRINGS = 12             # rounds of evening out the spacing between nodes
COLLARS = (0, 1, 2, 3, 5, 8, 12, 18, 28, 40)      # nodes held still around a new contact, wider with every attempt


@njit(cache=True)
def budgets(nodes, triangles):
    """Largest squared movement of the corners against their mean that each triangle allows."""
    out = np.empty(len(triangles))
    for t in range(len(triangles)):
        a, b, c = triangles[t]
        uu = vv = uv = 0.0
        for k in range(3):
            u, v = nodes[b, k] - nodes[a, k], nodes[c, k] - nodes[a, k]
            uu += u * u
            vv += v * v
            uv += u * v
        trace = (2.0 / 3.0) * (uu + vv - uv)
        product = max(0.0, (uu * vv - uv * uv) / 3.0)
        smaller = 2 * product / max(1e-30, trace + np.sqrt(max(0.0, trace * trace - 4 * product)))
        out[t] = smaller * BEND * BEND
    return out


@njit(cache=True, inline='always')
def spread(move, a, b, c):
    total = 0.0
    for k in range(3):
        mean = (move[a, k] + move[b, k] + move[c, k]) / 3.0
        total += (move[a, k] - mean) ** 2 + (move[b, k] - mean) ** 2 + (move[c, k] - mean) ** 2
    return total


@njit(cache=True)
def worst(move, triangles, budget):
    """The largest share of its budget that a triangle uses."""
    high = 0.0
    for t in range(len(triangles)):
        a, b, c = triangles[t]
        high = max(high, spread(move, a, b, c) / max(1e-25, budget[t]))
    return high


@njit(cache=True)
def near_limit(move, triangles, budget):
    keep = np.zeros(len(triangles), np.bool_)
    for t in range(len(triangles)):
        a, b, c = triangles[t]
        keep[t] = spread(move, a, b, c) > budget[t] * 0.94
    return keep


@njit(cache=True)
def sweep(move, triangles, budget, still, rounds):
    """Pull the corners of every triangle that is over its budget towards their mean, forwards and backwards in turn."""
    over = 0
    for r in range(rounds):
        over = 0
        for i in range(len(triangles)):
            t = i if r % 2 == 0 else len(triangles) - 1 - i
            a, b, c = triangles[t]
            total = spread(move, a, b, c)
            if total <= budget[t] * (1 + 2e-4):
                continue
            over += 1
            keep = max(0.0, 1.0 - 1.35 * (1.0 - np.sqrt(budget[t] / max(total, 1e-30))))
            for k in range(3):
                mean = 0.0 if (still[a] or still[b] or still[c]) else (move[a, k] + move[b, k] + move[c, k]) / 3.0
                for corner in (a, b, c):
                    if not still[corner]:
                        move[corner, k] = mean + (move[corner, k] - mean) * keep
        if over == 0:
            break
    return over


def ease(move, triangles, budget, still):
    """Bring most triangles within their budget, in place: a few rounds over all of them, then only where it is tight."""
    if sweep(move, triangles, budget, still, 8):
        for rounds in (4, 8, 16, 32, 48, 64):
            some = near_limit(move, triangles, budget)
            if not some.any():
                break
            sweep(move, triangles[some], budget[some], still, rounds)
            if worst(move, triangles, budget) <= 1.002:
                break


@njit(cache=True)
def even_out(nodes, move, a, b, length, still, triangles):
    """Springs between neighbours, sliding along the surface only. Changes the movement in place."""
    at = nodes + move
    normal, pull, stiffness = np.zeros_like(at), np.zeros_like(at), np.zeros(len(nodes))
    for e in range(len(a)):
        s = 1.0 if length[e] < 7.0 else 0.35
        stiffness[a[e]] += s
        stiffness[b[e]] += s
    for _ in range(SPRINGS):
        normal.fill(0.0)
        pull.fill(0.0)
        for t in range(len(triangles) // 2):                   # one diagonal is enough for the normals
            p, q, r = triangles[t]
            for k in range(3):
                i, j = (k + 1) % 3, (k + 2) % 3
                n = (at[q, i] - at[p, i]) * (at[r, j] - at[p, j]) - (at[q, j] - at[p, j]) * (at[r, i] - at[p, i])
                normal[p, k] += n
                normal[q, k] += n
                normal[r, k] += n
        for e in range(len(a)):
            p, q = a[e], b[e]
            now = np.sqrt((at[p, 0] - at[q, 0]) ** 2 + (at[p, 1] - at[q, 1]) ** 2 + (at[p, 2] - at[q, 2]) ** 2)
            s = (1.0 if length[e] < 7.0 else 0.35) * (1.0 - length[e] / max(1e-10, now))
            for k in range(3):
                f = (at[q, k] - at[p, k]) * s
                pull[p, k] += f
                pull[q, k] -= f
        for p in range(len(at)):
            if still[p]:
                continue
            square = normal[p, 0] ** 2 + normal[p, 1] ** 2 + normal[p, 2] ** 2
            outwards = (pull[p, 0] * normal[p, 0] + pull[p, 1] * normal[p, 1] + pull[p, 2] * normal[p, 2]) / max(1e-12, square)
            for k in range(3):
                at[p, k] += 0.92 * (pull[p, k] - outwards * normal[p, k]) / max(1.0, stiffness[p])
    move[:] = at - nodes


@njit(cache=True)
def constraints(move, triangles, budget):
    """What each triangle allows when its corners make only a share (gain) of their movement.

    With gains between a and b, the movement within the triangle is at most b * D + (b - a) * M, where D is the movement
    within it at full gain and M that of its mean. `first` is the largest gain of each node that keeps b * D within the
    budget; `rule` holds, for every triangle, the numbers of b <= (budget + a * M) / (D + M); then the triangles of each node."""
    first, rule = np.ones(len(move)), np.empty((len(triangles), 2))
    heads = np.zeros(len(move) + 1, np.int32)
    for t in range(len(triangles)):
        a, b, c = triangles[t]
        within, middle = np.sqrt(spread(move, a, b, c)), 0.0
        for k in range(3):
            middle += ((move[a, k] + move[b, k] + move[c, k]) / 3.0) ** 2
        middle, allowed = np.sqrt(middle * 2.0 / 3.0), np.sqrt(budget[t])
        for corner in (a, b, c):
            heads[corner + 1] += 1
            if within > allowed:
                first[corner] = min(first[corner], allowed / within)
        rule[t, 0] = allowed / (within + middle) if within + middle > 1e-15 else 1.0
        rule[t, 1] = middle / (within + middle) if within + middle > 1e-15 else 0.0
    for i in range(1, len(heads)):
        heads[i] += heads[i - 1]
    cursor, members = heads.copy(), np.empty(3 * len(triangles), np.int32)
    for t in range(len(triangles)):
        for corner in triangles[t]:
            members[cursor[corner]] = t
            cursor[corner] += 1
    return first, rule, heads, members


@njit(cache=True)
def gains(first, wanted, rule, heads, members, triangles):
    """The largest share of its movement that every node can make: from the most limited node outwards, like shortest paths."""
    gain = np.minimum(first, wanted)
    queue = [(gain[i], i) for i in range(len(gain)) if gain[i] < 1.0]
    heapq.heapify(queue)
    while len(queue) > 0:
        low, node = heapq.heappop(queue)
        if low > gain[node]:
            continue
        for i in range(heads[node], heads[node + 1]):
            t = members[i]
            high = max(low, rule[t, 0] + rule[t, 1] * low)
            if high >= 1.0:
                continue
            for k in range(3):
                other = np.int64(triangles[t, k])
                if gain[other] > high + 1e-12:
                    gain[other] = high
                    heapq.heappush(queue, (high, other))
    return gain


def wish(found):
    """Where every node should go to undo its slip, before any limit on the shape."""
    mask = found['mask']
    row, column = np.nonzero(mask)
    size = smooth(np.abs(found['slip']), mask, 1)
    slip = found['slip'] * np.clip((size - IGNORED) / (WHOLE - IGNORED), 0, 1)
    move = smooth(found['normal'] * slip[:, None], mask, SPREAD)
    from_start = np.maximum(abs(row - found['centre'][0]), abs(column - found['centre'][1]))
    return move * np.clip((from_start[:, None] - STILL) / 5, 0, 1)


def repair(points, found):
    """A moved copy of the surface and a short report.

    No triangle flips, and no two triangles touch that did not touch before; where they would, the surface is held back
    a little further around that spot. If that never succeeds the surface comes back unchanged."""
    mask, centre = found['mask'], found['centre']
    nodes = points[mask].astype(np.float64)
    a, b, c, d = corners(mask).T
    triangles = np.concatenate([np.stack(t, 1) for t in ((a, b, c), (b, d, c), (a, b, d), (a, d, c))])   # both diagonals
    budget = budgets(nodes, triangles)
    row, column = np.nonzero(mask)
    step = float(np.spacing(np.float32(np.abs(nodes).max() + 256)))        # rounding of the stored coordinates
    thin = budget < (max(0.20, 96 * step) * BEND) ** 2
    fixed = ~found['known']
    fixed[np.unique(triangles[thin])] = True
    still = fixed | ((abs(row - centre[0]) <= STILL) & (abs(column - centre[1]) <= STILL))

    def distance_to(chosen):
        return distance_transform_edt(~on_grid(chosen, mask))[mask]

    move = wish(found)
    if fixed.any():
        move *= np.clip(distance_to(fixed) / 15, 0, 1)[:, None]
    move[still] = 0
    a, b = neighbours(mask, diagonal=True)
    even_out(nodes, move, a, b, np.hypot(row[a] - row[b], column[a] - column[b]) * float(SPACING), still, triangles)
    ease(move, triangles, budget, still)
    first, rule, heads, members = constraints(move, triangles, budget)
    before = contacts(nodes, triangles)

    held, wanted = np.zeros(len(nodes), bool), np.ones(len(nodes))
    for attempt, collar in enumerate(COLLARS, 1):
        if held.any():
            wanted = np.minimum(wanted, np.clip((distance_to(held) - collar) / 11, 0, 1))
        gain = gains(first, wanted, rule, heads, members, triangles)
        moved = (nodes + move * gain[:, None]).astype(np.float32).astype(np.float64)
        if np.sqrt(worst(moved - nodes, triangles, budget)) * BEND >= BEND + 0.018:
            raise ArithmeticError('a triangle moved more than allowed')
        lost = ~exists(moved)
        new = np.array([], np.int64) if lost.any() else np.setdiff1d(contacts(moved, triangles), before, assume_unique=True)
        if not len(new) and not lost.any():
            out = points.copy()
            out[mask] = moved
            return out, dict(attempts=attempt, unchanged=False, contacts_before=len(before),
                             mean_move_voxels=round(float(np.linalg.norm(moved - nodes, axis=1).mean()), 3))
        held[np.unique(triangles[np.concatenate([new // len(triangles), new % len(triangles)])])] = True
        held[lost] = True
    return points.copy(), dict(attempts=len(COLLARS), unchanged=True, contacts_before=len(before), mean_move_voxels=0.0)


def remaining(points, fixed, found):
    """Voxels along the normal that still separate every node from its sheet after the repair. NaN where that is unknown."""
    mask = found['mask']
    moved = ((fixed[mask].astype(np.float64) - points[mask]) * found['normal']).sum(1)
    return on_grid(np.where(found['known'], found['slip'] - moved, np.nan).astype(np.float32), mask, np.nan)


def cut(fixed, left):
    """The repaired surface without the parts that could not be brought back to their sheet."""
    out = fixed.copy()
    out[np.abs(np.nan_to_num(left)) > OFF] = -1
    return out
