"""Windings of one scroll, given in order: does each next winding lie on the next sheet?

    python check_neighbours.py WINDING_1 WINDING_2 WINDING_3 ... --prediction URL [--picture OUT.png]

Counts the predicted sheets between a winding and the one after it, along the normal of the first, every 96 voxels.
0 = both lie on the same sheet, 1 = the next one lies on the next sheet, 2 = one sheet is left out.
It also gives the distance between the two windings, which needs neither the prediction nor the scan.
The picture shows every sample as it was counted. Nothing is filled in or smoothed."""
import argparse, os, re
import numpy as np
from scipy.signal import find_peaks
from scipy.spatial import cKDTree
from layerslip import surface
from layerslip.volume import Volume

REACH, STEP, NEAR = 100, 16, 7            # voxels to either side, nodes between two samples, voxels a surface may lie off its sheet
COLOURS = {1: (186, 200, 190), 0: (244, 114, 48), 2: (37, 125, 224)}
OTHER, UNKNOWN = (40, 40, 40), (238, 238, 236)


def count(volume, first, second):
    """Sheets from the first to the second surface at a grid of nodes, and the area each node stands for."""
    area, normal = surface.normals_and_areas(first)
    row, column = [x.ravel() for x in np.meshgrid(np.arange(8, first.shape[0], STEP), np.arange(8, first.shape[1], STEP), indexing='ij')]
    order = np.lexsort((column, row, column // 128, row // 128))                 # block by block, so that little is loaded twice
    row, column = row[order], column[order]
    there = area[row, column] > 0
    row, column = row[there], column[there]
    tree, offset = cKDTree(second[surface.exists(second)]), np.arange(-REACH, REACH + 1)
    gap, sheets = np.full((2, len(row)), np.nan)
    for s in range(0, len(row), 64):
        r, c = row[s:s + 64], column[s:s + 64]
        points = first[r, c][:, None] + offset[None, :, None] * normal[r, c][:, None]
        distance = tree.query(points, distance_upper_bound=4)[0]
        distance = np.where(np.isfinite(distance), distance, 99) + abs(offset) * 1e-3
        gap[s:s + 64] = np.where(distance.min(1) < 5, offset[distance.argmin(1)], np.nan)
        for i, line in enumerate(volume.sample(points.astype(np.float32)).astype(float), s):
            peaks = offset[find_peaks(np.pad(line, 1), height=max(40, line.max() * .3), distance=5)[0] - 1]
            if len(peaks) and np.isfinite(gap[i]) and abs(peaks).min() <= NEAR and abs(peaks - gap[i]).min() <= NEAR:
                sheets[i] = abs(peaks - gap[i]).argmin() - abs(peaks).argmin()
    return row, column, sheets * (np.sign(np.nansum(gap)) or 1), area[row, column]


def distance(first, second):
    """Median distance along the normal of the first surface, and the share closer than three voxels. Only where the second one lies opposite."""
    area, normal = surface.normals_and_areas(first)
    there, target = area > 0, second[surface.exists(second)]
    far, nearest = cKDTree(target).query(first[there], distance_upper_bound=60)
    found = np.isfinite(far)
    along = np.abs(((target[nearest[found]] - first[there][found]) * normal[there][found]).sum(1))
    opposite = far[found] ** 2 - along ** 2 < 36
    along, weight = along[opposite], area[there][found][opposite]
    if not len(along):
        return np.nan, np.nan
    order = np.argsort(along)
    return along[order][np.searchsorted(weight[order].cumsum(), weight.sum() / 2)], weight[along < 3].sum() / weight.sum()


def short(folder):
    """The winding number if the name has one, else the name."""
    name = os.path.basename(folder.rstrip('/'))
    number = re.search(r'(?:^|[-_])w(\d+)', name)
    return str(int(number[1])) if number else name[:9]


def draw(rows, shapes, names, path):
    from PIL import Image, ImageDraw, ImageFont
    font, width, left = ImageFont.load_default(24), 300, 0
    tiles = []
    for (row, column, sheets, area), shape in zip(rows, shapes):
        size = (shape[0] // STEP + 1, shape[1] // STEP + 1)
        value, tile = np.full(size, np.nan), np.full(size + (3,), 255, np.uint8)
        value[row // STEP, column // STEP], tile[row // STEP, column // STEP] = sheets, UNKNOWN
        tile[np.isfinite(value)] = OTHER
        for number, colour in COLOURS.items():
            tile[value == number] = colour
        tiles.append(Image.fromarray(tile).resize((width, round(width * size[0] / size[1])), Image.NEAREST))
    out = Image.new('RGB', (max(1100, len(tiles) * (width + 16)), max(t.height for t in tiles) + 90), 'white')
    pen = ImageDraw.Draw(out)
    for colour, text in ((COLOURS[1], 'next sheet'), (COLOURS[0], 'same sheet'), (COLOURS[2], 'a sheet is left out'), (OTHER, 'other'), (UNKNOWN, 'not counted')):
        pen.rectangle([left, 8, left + 24, 32], fill=colour)
        pen.text((left + 32, 4), text, 'black', font)
        left += 72 + int(pen.textlength(text, font))
    for i, (tile, name) in enumerate(zip(tiles, names)):
        pen.text((i * (width + 16), 50), name, 'black', font)
        out.paste(tile, (i * (width + 16), 86))
    out.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('windings', nargs='+')
    parser.add_argument('--prediction', required=True)
    parser.add_argument('--level', type=int, default=0, help='level of the scan the prediction was made at (default 0). The prediction itself is always read at its own full size')
    parser.add_argument('--picture')
    args = parser.parse_args()
    if len(args.windings) < 2:
        parser.error('at least two windings are needed')
    volume, rows, shapes, names = Volume(args.prediction, 1300), [], [], []

    def load(folder):
        points, spacing, _ = surface.load(folder, 2 ** args.level)
        return surface.resample(points, spacing)

    second = load(args.windings[0])
    print('winding -> next: next sheet, same sheet, one left out, other (shares of the area that could be counted)')
    for a, b in zip(args.windings, args.windings[1:]):
        first, second = second, load(b)
        found = count(volume, first, second)
        sheets, area = found[2], found[3]
        known = np.isfinite(sheets)
        total = max(area[known].sum(), 1e-9)
        share = [area[known & (sheets == n)].sum() / total for n in (1, 0, 2)]
        name = ' -> '.join(os.path.basename(x.rstrip('/')) for x in (a, b))
        print(f'{name}: {share[0]:.2f}, {share[1]:.2f}, {share[2]:.2f}, {max(0, 1 - sum(share)):.2f} (counted {total / area.sum():.2f}); '
              'median distance {:.1f} voxels, closer than 3: {:.2f}'.format(*distance(first, second)), flush=True)
        rows.append(found); shapes.append(first.shape); names.append(f'{short(a)} to {short(b)}: {100 * share[0]:.0f}%')
    if args.picture:
        draw(rows, shapes, names, args.picture)


if __name__ == '__main__':
    main()
