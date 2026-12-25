"""Find triangles of a surface that cut through each other."""
import numpy as np
from numba import njit

BOX = 10.0               # voxels; triangles are compared within boxes of this size


@njit(cache=True, inline='always')
def side(x, i, j):
    return x[j, 0] - x[i, 0], x[j, 1] - x[i, 1], x[j, 2] - x[i, 2]


@njit(cache=True, inline='always')
def cross(e, f):
    return e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]


@njit(cache=True, inline='always')
def apart(p, q, axis):
    """True when the plane perpendicular to the axis can be put between the two triangles."""
    x, y, z = axis
    o0, o1, o2 = p[0, 0], p[0, 1], p[0, 2]
    a = (p[1, 0] - o0) * x + (p[1, 1] - o1) * y + (p[1, 2] - o2) * z
    b = (p[2, 0] - o0) * x + (p[2, 1] - o1) * y + (p[2, 2] - o2) * z
    c = (q[0, 0] - o0) * x + (q[0, 1] - o1) * y + (q[0, 2] - o2) * z
    d = (q[1, 0] - o0) * x + (q[1, 1] - o1) * y + (q[1, 2] - o2) * z
    e = (q[2, 0] - o0) * x + (q[2, 1] - o1) * y + (q[2, 2] - o2) * z
    gap = max(min(c, d, e) - max(0.0, a, b), min(0.0, a, b) - max(c, d, e))
    return gap > 0 and gap * gap > 1e-18 * (x * x + y * y + z * z)


@njit(cache=True)
def touch(p, q):
    """Separating-axis test for two triangles in space, coplanar ones included."""
    np_ = cross(side(p, 0, 1), side(p, 0, 2))
    if apart(p, q, np_):
        return False
    nq = cross(side(q, 0, 1), side(q, 0, 2))
    if apart(p, q, nq):
        return False
    for i in range(3):
        for j in range(3):
            if apart(p, q, cross(side(p, i, (i + 1) % 3), side(q, j, (j + 1) % 3))):
                return False
    for k in range(3):
        if apart(p, q, cross(np_, side(p, k, (k + 1) % 3))) or apart(p, q, cross(nq, side(q, k, (k + 1) % 3))):
            return False
    return True


@njit(cache=True)
def fill_boxes(first, last, dims):
    """Lists of the triangles in every box: heads[g] to heads[g + 1] in members."""
    heads = np.zeros(1 + dims[0] * dims[1] * dims[2], np.int64)
    members = np.empty(0, np.int32)
    cursor = heads
    for fill in range(2):
        for t in range(len(first)):
            for a in range(first[t, 0], last[t, 0] + 1):
                for b in range(first[t, 1], last[t, 1] + 1):
                    for c in range(first[t, 2], last[t, 2] + 1):
                        g = (a * dims[1] + b) * dims[2] + c
                        if fill:
                            members[cursor[g]] = t
                            cursor[g] += 1
                        else:
                            heads[g + 1] += 1
        if not fill:
            heads = np.cumsum(heads)
            members, cursor = np.empty(heads[-1], np.int32), heads.copy()
    return heads, members


@njit(cache=True)
def search(faces, triangles, low, high, first, dims, heads, members):
    pairs = []
    for g in range(len(heads) - 1):
        for u in range(heads[g], heads[g + 1]):
            a = members[u]
            for v in range(u + 1, heads[g + 1]):
                b = members[v]
                if (high[a, 0] < low[b, 0] or high[b, 0] < low[a, 0] or high[a, 1] < low[b, 1]
                        or high[b, 1] < low[a, 1] or high[a, 2] < low[b, 2] or high[b, 2] < low[a, 2]):
                    continue
                home = ((max(first[a, 0], first[b, 0]) * dims[1] + max(first[a, 1], first[b, 1])) * dims[2]
                        + max(first[a, 2], first[b, 2]))
                if home != g:                                  # the pair is looked at in one box only
                    continue
                shared = False
                for k in range(3):
                    corner = triangles[a, k]
                    shared |= corner == triangles[b, 0] or corner == triangles[b, 1] or corner == triangles[b, 2]
                if not shared and touch(faces[a], faces[b]):
                    pairs.append((a, b))
    return pairs


def contacts(nodes, triangles):
    """Pairs of triangles without a common corner that touch, as sorted numbers a * len(triangles) + b."""
    faces = nodes[triangles].astype(np.float64)
    low, high = faces.min(1), faces.max(1)
    base = low.min(0)
    first, last = (np.floor((x - base) / BOX).astype(np.int64) for x in (low, high))
    dims = last.max(0) + 1
    if np.prod(dims.astype(float)) > 4e8 or (last - first).max() > 40:
        raise ValueError('the surface is too large or too stretched to check for contacts')
    heads, members = fill_boxes(first, last, dims)
    pairs = np.array(search(faces, triangles, low, high, first, dims, heads, members), np.int64).reshape(-1, 2)
    return np.unique(pairs[:, 0] * len(triangles) + pairs[:, 1])
