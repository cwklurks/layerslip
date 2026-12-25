"""Windings of PHerc0139, given in order, against an unrolling of the whole scroll that was made without them.

    git clone --depth 1 https://github.com/AndreasHad04/pherc139-unrolled
    python check_turns.py pherc139-unrolled WINDING_1 WINDING_2 WINDING_3 ... [--maps OUT.npz]

AndreasHad04's unrolling gives every sheet a turn number. This uses its own `locate.py` for the numbers.
A node counts when a turn lies within 45 um and the next one at least twice as far, which is the rule given there.
First table: the sheets from each winding to the next one (1 = the next sheet, 0 = the same sheet, 2 = one is left out).
Second table: the share of each winding that stays on one sheet, and the turns it lies on.
The unrolling is a first version and has slips of its own, so a difference does not say which of the two is wrong."""
import argparse, json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

NEAR, REACH, SPACING = 45, 28, 18                 # um; voxels searched around a node; voxels between two nodes used


def numbers(job):
    """Position, grid place, turn, winding number and whether it counts, for the nodes of one winding."""
    from locate import UM, load, near, winding
    unrolling, folder = job
    grid, there = load(folder)
    gap = np.linalg.norm(np.diff(grid, axis=1), axis=2)[there[:, 1:] & there[:, :-1]]
    every = max(1, round(SPACING / float(np.median(gap))))
    grid, there = grid[::every, ::every], there[::every, ::every]
    points, distance, turns = grid[there], [], []
    for turn in sorted((unrolling / 'turns').iterdir()):
        meta = json.loads((turn / 'meta.json').read_text())
        low, high = (np.array(corner[::-1]) for corner in meta['bbox'])
        if ((points >= low - 60) & (points <= high + 60)).all(1).any():
            distance.append(near(*load(turn), points, REACH)[0])
            turns.append(meta['turn'])
    distance, turns = np.array(distance) * UM, np.array(turns)
    order = np.argsort(distance, axis=0)[:2]
    first, second = np.take_along_axis(distance, order, 0)
    return dict(points=points, place=np.argwhere(there), turn=turns[order[0]], winding=winding(turns[order[0]], points),
                counts=(first <= NEAR) & (second >= 2 * first), shape=np.array(there.shape))


def steps(a, b):
    """Difference of the winding numbers between a node and the nearest node of the next winding."""
    distance, k = cKDTree(b['points'][b['counts']]).query(a['points'][a['counts']], distance_upper_bound=60)
    found = np.isfinite(distance)
    change = b['winding'][b['counts']][k[found]] - a['winding'][a['counts']][found]
    whole = np.round(change)
    return whole[abs(change - whole) <= .2]


def sheet(a, centre):
    """The winding number without the part that comes from going round: constant while a surface stays on one sheet."""
    z, y, x = a['points'].T
    angle = np.arctan2(y - np.interp(z, *centre[:, [0, 1]].T), x - np.interp(z, *centre[:, [0, 2]].T)) / (2 * np.pi)
    column = a['place'][:, 1]
    mean = np.zeros(column.max() + 1, complex)
    np.add.at(mean, column, np.exp(2j * np.pi * angle))
    used = np.unique(column)
    line = np.zeros(len(mean))
    line[used] = np.unwrap(np.angle(mean[used]) / (2 * np.pi), period=1)
    level = a['winding'] + angle + np.round(line[column] - angle)
    level = np.round(level - np.median(level[a['counts']])).astype(int)
    values, n = np.unique(level[a['counts']], return_counts=True)
    return level - values[n.argmax()]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('unrolling', type=Path)
    parser.add_argument('windings', type=Path, nargs='+')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--maps', help='also save everything per node')
    args = parser.parse_args()
    sys.path.append(str(args.unrolling))
    names = [(re.search(r'w\d{3}', folder.name) or [folder.name])[0] for folder in args.windings]
    with ProcessPoolExecutor(args.jobs) as pool:
        found = list(pool.map(numbers, [(args.unrolling, folder) for folder in args.windings]))
    print('winding   next   same sheet   next sheet   one left out   other   nodes counted')
    shares = []
    for i in range(len(found) - 1):
        s = steps(found[i], found[i + 1])
        shares.append((s == 1).mean())
        print(f'{names[i]:8s} {names[i + 1]:8s}' + ''.join(f'{v:9.1%}    ' for v in ((s == 0).mean(), shares[-1], (s == 2).mean(), 1 - np.isin(s, (0, 1, 2)).mean()))
              + f'{len(s) / len(found[i]["points"]):6.0%}')
    if shares:
        print(f'mean share on the next sheet {np.mean(shares):.1%}\n')
    print('winding   on one sheet   turns')
    centre, kept = np.loadtxt(args.unrolling / 'centre.csv', delimiter=',', skiprows=1), []
    for name, a in zip(names, found):
        a['sheet'] = sheet(a, centre)
        counted = a['counts']
        kept.append((a['sheet'][counted] == 0).mean())
        turns, n = np.unique(a['turn'][counted], return_counts=True)
        print(f'{name:8s} {kept[-1]:10.1%}      ' + ', '.join(f'{t} ({v:.0%})' for t, v in zip(turns, n / n.sum()) if v >= .03))
    print(f'mean {np.mean(kept):.1%}')
    if args.maps:
        np.savez_compressed(args.maps, **{f'{name}_{key}': value for name, a in zip(names, found) for key, value in a.items()})


if __name__ == '__main__':
    main()
