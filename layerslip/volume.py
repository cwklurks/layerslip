"""Read a published surface prediction, over https or from disk, and sample it between voxels."""
import concurrent.futures as cf
import json
import os

import numcodecs
import numpy as np
import urllib3
from numba import njit

ABSENT, WANTED = -1, -2


@njit(nogil=True, cache=True)
def trilinear(points, bank, slots, chunk, last, used, now, wanted):
    """Values at the points, and the chunks that were missing (listed in `wanted`)."""
    out = np.empty(len(points), np.float32)
    missing = 0
    for i in range(len(points)):
        z, y, x = points[i]
        z0, y0, x0 = int(np.floor(z)), int(np.floor(y)), int(np.floor(x))
        fz, fy, fx = z - z0, y - y0, x - x0
        value = 0.0
        for corner in range(8):
            a, b, c = corner >> 2, (corner >> 1) & 1, corner & 1
            u, v, w = min(max(z0 + a, 0), last[0]), min(max(y0 + b, 0), last[1]), min(max(x0 + c, 0), last[2])
            key = (u // chunk[0], v // chunk[1], w // chunk[2])
            slot = slots[key]
            if slot < 0:
                if slot == ABSENT:
                    if missing == len(wanted):
                        raise ValueError('the cache is too small for this surface')
                    wanted[missing] = key
                    slots[key] = WANTED
                    missing += 1
                continue
            used[slot] = now
            value += (bank[slot, u % chunk[0], v % chunk[1], w % chunk[2]] * (fz if a else 1.0 - fz)
                      * (fy if b else 1.0 - fy) * (fx if c else 1.0 - fx))
        out[i] = value
    return out, missing


class Volume:
    """One level of a uint8 OME-Zarr (v2, any numcodecs compressor). The chunks used last stay in memory."""

    def __init__(self, path, cache_mb=1500, threads=24, level=0):
        self.path = f"{path.rstrip('/').removesuffix('/0')}/{level}"                   # a path to level 0 is fine too
        self.http = None
        if '://' in self.path:
            retry = urllib3.Retry(6, backoff_factor=0.4, status_forcelist=[429, 500, 502, 503, 504])
            self.http = urllib3.PoolManager(maxsize=threads, block=True, timeout=40, retries=retry)
        header = self._read('.zarray')
        if header is None:
            raise OSError(f'{self.path}: not a zarr array')
        meta = json.loads(header)
        if meta['dtype'] != '|u1' or meta['order'] != 'C' or meta.get('filters') or meta.get('fill_value'):
            raise ValueError('only uint8 volumes with fill value 0 are supported')
        self.shape, self.chunk = tuple(meta['shape']), np.array(meta['chunks'])
        self.codec = numcodecs.get_codec(meta['compressor']) if meta['compressor'] else None
        self.separator = meta.get('dimension_separator', '.')
        self.pool = cf.ThreadPoolExecutor(threads)
        count = max(cache_mb * 2 ** 20 // int(self.chunk.prod()), 8)
        self.last = np.array(self.shape) - 1
        self.slots = np.full(tuple(self.last // self.chunk + 1), ABSENT, np.int32)
        self.bank = np.empty((count, *self.chunk), np.uint8)
        self.keys = np.full((count, 3), -1, np.int64)
        self.used = np.full(count, -1, np.int64)
        self.now = 0

    def _read(self, name):
        if self.http is None:
            path = os.path.join(self.path, name)
            return open(path, 'rb').read() if os.path.exists(path) else None
        answer = self.http.request('GET', f'{self.path}/{name}')
        if answer.status in (403, 404):                        # empty chunks are not stored
            return None
        if answer.status != 200:
            raise OSError(f'{self.path}/{name}: status {answer.status}')
        return answer.data

    def _load(self, slot, key):
        data = self._read(self.separator.join(str(int(k)) for k in key))
        if data is None:
            self.bank[slot] = 0
        else:
            self.bank[slot] = np.frombuffer(self.codec.decode(data) if self.codec else data, np.uint8).reshape(self.chunk)

    def sample(self, points):
        """Trilinear values, 0 to 255, at points (..., 3) given as z, y, x in voxels."""
        flat = np.ascontiguousarray(points, np.float32).reshape(-1, 3)
        if not np.isfinite(flat).all():
            raise ValueError('points must be finite')
        self.now += 1
        wanted = np.empty((len(self.bank), 3), np.int64)
        values, missing = trilinear(flat, self.bank, self.slots, self.chunk, self.last, self.used, self.now, wanted)
        if missing:
            free = np.argsort(self.used, kind='stable')[:missing]
            if self.used[free[-1]] == self.now:
                raise ValueError('the cache is too small for this surface')
            for slot in free:
                if self.keys[slot, 0] >= 0:
                    self.slots[tuple(self.keys[slot])] = ABSENT
            list(self.pool.map(self._load, free, wanted[:missing]))
            for slot, key in zip(free, wanted):
                self.keys[slot] = key
                self.slots[tuple(key)] = slot
            values, missing = trilinear(flat, self.bank, self.slots, self.chunk, self.last, self.used, self.now, wanted)
        return values.reshape(np.shape(points)[:-1])
