"""Draw what fix_surface.py did, on the scan itself.

    python show.py SURFACE OUT PICTURE.png --scan URL

SURFACE   the surface that was given to fix_surface.py
OUT       the folder it wrote
scan      the scan (OME-Zarr, uint8), a url or a folder

Top left: how far the given surface is from the sheet it started on. White is right, red and blue are off to one side or the
other, grey is unknown. Beside it: the scan as seen along the given surface and along the repaired one.
Below: the scan along the black line, cut open along the normal, so that the papyrus layers run from left to right.
The given surface is the straight orange line. The repaired surface is the green line. Without --line, the stretch with the
largest repair next to a part that stayed is drawn; give --line row 120 or --line column 80 to choose another line."""
import argparse
import os

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

from layerslip import surface
from layerslip.volume import Volume

HALF = 60                # voxels shown on either side of the given surface
VIEW, FINE = 330, 3      # nodes along each side of the views from above, and points drawn per node
GAP, BAR, TEXT = 28, 62, 40       # pixels between the pictures and around them, above each for its title, and the size of the title
ORANGE, GREEN = (255, 140, 0), (40, 210, 165)


def slip_colours(slip, full=15):
    """White where the surface is right, red and blue from `full` voxels up or down, grey where nothing is known."""
    x = np.clip(np.nan_to_num(slip) / full, -1, 1)[..., None]
    colour = np.where(x > 0, (1 - x) * 255 + x * np.array([200, 30, 40]), (1 + x) * 255 - x * np.array([40, 70, 200]))
    return np.where(np.isnan(slip)[..., None], 90, colour).astype(np.uint8)


def stretch(line, bridge=4):
    """First and last node of the longest stretch of a line, gaps of a few nodes included."""
    there = np.flatnonzero(line)
    if not len(there):
        return 0, 0
    parts = np.split(there, np.flatnonzero(np.diff(there) > bridge + 1) + 1)
    longest = max(parts, key=len)
    return longest[0], longest[-1] + 1


def window(move, there, nodes):
    """Start of the stretch of this many nodes with the largest repair that also holds some surface that stayed, and its repair."""
    if len(move) <= nodes:
        return 0, float(np.abs(move[there]).sum())
    total = np.cumsum(np.r_[0, np.abs(move) * there])
    stayed = np.cumsum(np.r_[0, (np.abs(move) < 2) & there])
    size, still = (v[nodes:] - v[:-nodes] for v in (total, stayed))
    size = np.where(still >= nodes / 5, size, 0)
    return int(size.argmax()), float(size.max())


def telling_line(mask, along, nodes):
    """The row or column whose best window shows the largest repair."""
    best = (-1.0, False, 0)
    for across in (False, True):
        m, d = (mask.T, along.T) if across else (mask, along)
        for number in range(0, len(m), 2):
            first, last = stretch(m[number])
            if last - first >= nodes / 2:
                best = max(best, (window(d[number, first:last], m[number, first:last], nodes)[1], across, number))
    return best[1], best[2]


def grey(values):
    """Picture of scan values. Points without a surface, or outside the scan, stay black."""
    low, high = np.percentile(values[values > 0], [1, 99.5]) if (values > 0).any() else (0, 1)
    return Image.fromarray((np.clip((values - low) / max(high - low, 1), 0, 1) * 255).astype(np.uint8)).convert('RGB')


def flat(points, scan):
    """The scan along a surface, seen from above."""
    present = surface.exists(points)
    rows, columns = (np.arange((n - 1) * FINE + 1) / FINE for n in present.shape)
    r, c = (np.minimum(v.astype(int), n - 2) for v, n in zip((rows, columns), present.shape))
    fr, fc = (rows - r)[:, None], (columns - c)[None]
    corners = [((1 - fr) * (1 - fc), r, c), (fr * (1 - fc), r + 1, c), ((1 - fr) * fc, r, c + 1), (fr * fc, r + 1, c + 1)]
    there = np.all([present[np.ix_(i, j)] for _, i, j in corners], axis=0)
    dense = sum(w[..., None] * points[np.ix_(i, j)] for w, i, j in corners)
    values = np.zeros(there.shape, np.float32)
    values[there] = scan.sample(dense[there].astype(np.float32))
    return grey(values)


def titled(picture, title):
    out = Image.new('RGB', (picture.width, picture.height + BAR), 'white')
    out.paste(picture, (0, BAR))
    ImageDraw.Draw(out).text((0, 6), title, (28, 28, 31), ImageFont.load_default(TEXT))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('surface')
    parser.add_argument('out')
    parser.add_argument('picture')
    parser.add_argument('--scan', required=True)
    parser.add_argument('--level', type=int, default=0, help='the same as for fix_surface.py')
    parser.add_argument('--line', nargs=2, metavar=('row|column', 'NUMBER'))
    parser.add_argument('--nodes', type=int, default=200, help='length of the cut, in nodes of six voxels')
    args = parser.parse_args()

    given, spacing, _ = surface.load(args.surface, 2 ** args.level)
    given = surface.resample(given, spacing)
    fixed, _, _ = surface.load(args.out, 2 ** args.level)
    slip = tifffile.imread(os.path.join(args.out, 'slip.tif'))
    area, normal = surface.normals_and_areas(given)
    mask = area > 0
    along = np.where(mask, ((fixed - given) * normal).sum(-1), 0)                       # movement along the normal
    if args.line:
        across, number = args.line[0] == 'column', int(args.line[1])
    else:
        across, number = telling_line(mask, along, args.nodes)
    pick = (slice(None), number) if across else (number, slice(None))
    first, last = stretch(mask[pick])
    first += window(along[pick][first:last], mask[pick][first:last], args.nodes)[0]
    last = min(last, first + args.nodes)
    there = np.flatnonzero(mask[pick][first:last])
    points, normals, move = (np.stack([np.interp(np.arange(last - first), there, v[pick][first:last][there][..., k]) for k in range(v[pick].shape[-1])], -1)
                             for v in (given, normal, along[..., None]))
    move = move[:, 0]

    width = (len(points) - 1) * surface.SPACING + 1
    at = np.arange(width) / surface.SPACING
    dense = [np.stack([np.interp(at, np.arange(len(points)), v[:, k]) for k in range(3)], -1) for v in (points, normals)]
    offsets = np.arange(HALF, -HALF - 1, -1, dtype=np.float32)
    scan = Volume(args.scan, level=args.level)
    cut = grey(scan.sample((dense[0][None] + offsets[:, None, None] * dense[1][None]).astype(np.float32)))
    zoom = 2
    cut = cut.resize((width * zoom, len(offsets) * zoom), Image.BICUBIC)
    lined = cut.copy()
    draw = ImageDraw.Draw(lined)
    draw.line([(0, HALF * zoom + 1), (width * zoom, HALF * zoom + 1)], ORANGE, 3)
    draw.line([(x * zoom, (HALF - m) * zoom + 1) for x, m in enumerate(np.interp(at, np.arange(len(move)), move))], GREEN, 4)

    # The three views from above show the same nodes, around the middle of the line.
    middle = ((first + last) // 2, number) if across else (number, (first + last) // 2)
    box = []
    for m, n in zip(middle, mask.shape):
        start = min(max(m - VIEW // 2, 0), max(n - VIEW, 0))
        box.append(slice(start, min(start + VIEW, n)))
    box = tuple(box)
    side = (max(cut.width, 1500) - 2 * GAP) / 3
    scale = side / max(v.stop - v.start for v in box)
    size = tuple(round(scale * (v.stop - v.start)) for v in box[::-1])
    above = [Image.fromarray(slip_colours(slip[box])).resize(size, Image.NEAREST)]
    above += [flat(v[box], scan).resize(size, Image.BICUBIC) for v in (given, fixed)]
    line = [((number, k) if across else (k, number)) for k in (first, last)]
    for view, colour in zip(above, ('black', ORANGE, GREEN)):
        ImageDraw.Draw(view).line([tuple((p - v.start) * scale for p, v in zip(q, box[::-1])) for q in line], colour, 6)
    above = [titled(v, t) for v, t in zip(above, ('Distance from the starting sheet', 'Scan along the given surface', 'Scan along the repaired surface'))]
    below = [titled(cut, 'Cut through the scan along the line'), titled(lined, 'The same cut with the given surface (orange) and the repaired one (green)')]

    top = above[0].height
    picture = Image.new('RGB', (max(3 * size[0] + 2 * GAP, cut.width) + 2 * GAP, top + 2 * below[0].height + 4 * GAP), 'white')
    for k, view in enumerate(above):
        picture.paste(view, (GAP + k * (size[0] + GAP), GAP))
    for k, view in enumerate(below):
        picture.paste(view, (GAP, top + 2 * GAP + k * (view.height + GAP)))
    picture.save(args.picture)
    print(f"{args.picture}: {'column' if across else 'row'} {number}, moved by up to {np.abs(move).max():.0f} voxels")


if __name__ == '__main__':
    main()
