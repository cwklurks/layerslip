"""Rebuild the paired six-voxel comparisons from results.csv. Needs only NumPy."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
METHODS = ("trace", "v7", "repair")
DRAWS = 50000
SEEDS = {"own": 2026122306, "official": 2026122306, "atlas": 2026122333, "later": 2026122339}
SIZES = {"own": (24, 5), "official": (96, 4), "atlas": (116, 21), "later": (62, 16)}


def contributions(row):
    """Numerator and denominator for the within-scan ratio, in method order."""
    ref = float(row["reference_cm2"])
    short = row["group"] in ("atlas", "later")
    if not np.isfinite(ref) or ref <= 0 or row["metric"] != ("coverage" if short else "F1"):
        raise ValueError("invalid reference area or metric")
    scores = []
    for name in METHODS:
        covered = float(row[name + "_covered_cm2"])
        if not 0 <= covered <= ref:
            raise ValueError("invalid covered area")
        recall = covered / ref
        if short:
            value = recall
        else:
            area = float(row[name + "_area_cm2"])
            good = float(row[name + "_matched_cm2"])
            if not np.isfinite(area) or not 0 <= good <= area:
                raise ValueError("invalid matched area")
            p = good / area if area else 0.0
            value = 2 * p * recall / (p + recall) if p + recall else 0.0
        if not abs(float(row[name + "_score"]) - value) < 1e-12:
            raise ValueError(f"score disagrees with areas for {row['case']} {name}")
        scores.append(covered if short else value)
    return np.array([*scores, ref if short else 1.0])


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len({r["case"] for r in rows}) or {r["group"] for r in rows} != set(SIZES):
        raise ValueError("duplicate case or wrong collection")
    for group, size in SIZES.items():
        items = [r for r in rows if r["group"] == group]
        if (len(items), len({r["scan"] for r in items})) != size:
            raise ValueError(f"{group} has an unexpected number of cases or scans")
    # Keep the original multinomial draw order if the CSV has been sorted elsewhere.
    rows.sort(key=lambda r: int(r["sequence"]))
    if [int(r["sequence"]) for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError("invalid sequence numbers")
    return rows


def estimate(rows):
    """Pair the methods in every draw. Keep all repeats for an official start together."""
    group = rows[0]["group"]
    places = {}
    changes = []
    for row in rows:
        values = contributions(row)
        changes.append((values[2] - values[0]) / values[3])
        key = row["scan"], row["place"]
        places.setdefault(key, []).append(values)
    scans = {}
    for (scan, _), data in places.items():
        if len(data) != (12 if group == "official" else 1):
            raise ValueError("unexpected number of repeats for a place")
        scans.setdefault(scan, []).append(np.mean(data, axis=0))

    # Each appearance of a scan gets a separate sample of its places.
    n = len(scans)
    rng = np.random.default_rng(SEEDS[group])
    ids = rng.integers(n, size=(DRAWS, n))
    draws = np.zeros((DRAWS, len(METHODS)))
    by_scan = {}
    for i, scan in enumerate(sorted(scans)):
        x = np.array(scans[scan])
        sums = x.sum(axis=0)
        by_scan[scan] = sums[:-1] / sums[-1]
        pos = np.nonzero(ids == i)[0]
        counts = rng.multinomial(len(x), np.full(len(x), 1.0 / len(x)), size=len(pos))
        sample = counts @ x
        np.add.at(draws, pos, sample[:, :-1] / sample[:, -1:] / n)
    mean = np.mean(list(by_scan.values()), axis=0)
    deltas = {}
    for i, name in enumerate(METHODS[:-1]):
        interval = np.percentile(draws[:, 2] - draws[:, i], [2.5, 97.5]) if n > 1 else None
        deltas[name] = dict(change=float(mean[2] - mean[i]),
                            interval=interval.tolist() if interval is not None else None)
    y = np.array(changes)
    return dict(metric=rows[0]["metric"], surfaces=len(rows), scans=n, places=len(places),
                better=int(sum(y > 1e-12)), worse=int(sum(y < -1e-12)),
                tied=int(sum(np.abs(y) <= 1e-12)), small=int(sum(np.abs(y) < 0.005)),
                means=dict(zip(METHODS, mean.tolist())), differences=deltas)


def calculate(path):
    rows = read_rows(path)
    groups = {k: [r for r in rows if r["group"] == k] for k in SIZES}
    for k in ("own", "official"):
        groups[k + " without 0358"] = [r for r in groups[k] if r["scan"] != "0358"]
        groups[k + " 0358 only"] = [r for r in groups[k] if r["scan"] == "0358"]
    for wave in ("10", "11"):
        groups["official p" + wave] = [r for r in groups["official"] if r["wave"] == wave]
    table = {k: estimate(v) for k, v in groups.items()}
    total = {k: sum(table[g][k] for g in SIZES) for k in ("surfaces", "better", "worse", "tied")}
    total["scans"] = len({r["scan"] for r in rows})
    return dict(rows=table, totals=total)


def display(data):
    print("Group                   n  scans    score      trace       v7   repair    gain [paired 95%]         + / - / =")
    for name, q in data["rows"].items():
        if name == "own without 0358":
            print()
        scores = " ".join(f"{q['means'][k]:8.5f}" for k in METHODS)
        before = q["differences"]["trace"]
        change = f"{before['change']:+.5f}"
        if before["interval"] is not None:
            lo, hi = before["interval"]
            change += f" [{lo:+.5f}, {hi:+.5f}]"
        print(f"{name:21} {q['surfaces']:3}   {q['scans']:3}  {q['metric']:>8}  {scores}  {change:29}"
              f" {q['better']:3}/{q['worse']:2}/{q['tied']:2}")
    total = data["totals"]
    print(f"\nFour main rows, {total['surfaces']} surfaces in {total['scans']} scans. "
          f"{total['better']} better, {total['worse']} worse, {total['tied']} tied.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path, default=HERE / "results.csv")
    parser.add_argument("--json", action="store_true", help="include both comparisons at full precision")
    args = parser.parse_args()
    try:
        result = calculate(args.csv)
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        display(result)


if __name__ == "__main__":
    main()
