"""Optional bridge between the NumPy benchmark and tifxyz. Requires tifffile."""
import argparse
import json
from pathlib import Path

import numpy as np
import tifffile

import score


def write_input(case, folder):
    info = score.catalog()
    rec = info["cases"][case]
    start = rec["seed_zyx"]
    points = score.arrays(case, inputs_only=True)["trace"]
    real = points[(points > 0).all(-1)]
    meta = dict(type="seg", format="tifxyz", uuid=folder.name,
                scale=[1 / info["spacing_vox"]] * 2, seed=start[::-1],
                bbox=[real.min(0)[::-1].tolist(), real.max(0)[::-1].tolist()])
    folder.mkdir(parents=True, exist_ok=False)
    for i, axis in enumerate("zyx"):
        tifffile.imwrite(folder / f"{axis}.tif", points[..., i])
    with (folder / "meta.json").open("x", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    print(info["scans"][rec["scan"]]["m7"])


def read_output(folder, path):
    if path.suffix != ".npy":
        raise ValueError("choose a new .npy file as the destination")
    planes = [tifffile.imread(folder / f"{axis}.tif") for axis in "zyx"]
    if any(a.ndim != 2 or a.dtype.kind not in "iuf" for a in planes):
        raise ValueError("expected three numeric 2-D tifxyz planes")
    points = np.stack(planes, -1)
    with path.open("xb") as f:
        np.save(f, points, allow_pickle=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    write = commands.add_parser("write", help="write an input grid and print its m7 prediction URL")
    write.add_argument("case", choices=list(score.catalog()["cases"]), metavar="ID")
    write.add_argument("folder", type=Path)
    read = commands.add_parser("read", help="convert a repaired tifxyz folder into one .npy array")
    read.add_argument("folder", type=Path)
    read.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.operation == "write":
            write_input(args.case, args.folder)
        else:
            read_output(args.folder, args.file)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
