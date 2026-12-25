# layerslip: find sheet switches in a traced surface and undo them

A traced surface can slide from its own papyrus sheet onto the next one. Everything unrolled beyond that point is then read from the wrong wrap. The [open problems page](https://scrollprize.org/2026_open_problems) lists these sheet switches, with "VC3D inspection and manual correction" as the present remedy.

`fix_surface.py` takes a surface in the tifxyz format and the published surface prediction of the same scan. It measures where the surface left the sheet it started on, and moves those parts back. It returns a normal tifxyz surface and maps of what it found. It needs no training, no ink, no second trace and no graphics card.

![Slice of the scan. As released, windings 45 and 46 lie on one sheet and the next sheet has no surface. Corrected, winding 46 follows that sheet.](pictures/sheet46_slice.jpg)

*PHerc0139, a slice of the scan 2.6 mm wide. In the 37 released windings, the sheet between 46 and 47 has no surface. The corrected winding 46 follows it. ([Others had found and traced this sheet before us](#the-sheet-between-46-and-47).)*

I built this because I'd seen discourse on Twitter about it, and I felt that through experimentation, I had a chance at preserving history.

**Contents:** [In short](#in-short) · [Try it](#try-it-in-a-minute) · [Results](#results) · [Ten corrected windings](#ten-corrected-windings) · [Where it does not help](#where-it-does-not-help) · [How it works](#how-it-works) · [Use](#use) · [Limits](#limits) · [Related tools](#related-tools)

## In short

| | before | after |
|---|---:|---:|
| **Ten released windings of PHerc0139.** Area where the next winding is on the next sheet, for the three worst pairs | 13%&nbsp;to&nbsp;19% | **83%&nbsp;to&nbsp;95%** |
| **A separate unrolling of the scroll.** Share of the ten windings that lies on its own sheet | 64% | **95%** |
| **The raw scan.** Suspicious stretches where the surface jumps to another layer | 40&nbsp;of&nbsp;43 | **4&nbsp;of&nbsp;43** |
| **The writing.** How well the lines match across 63 repaired edges | .31 | **.48** |
| **24 test traces.** Ink a public reader finds (average precision) | .402 | **.426** |

- **It reaches the sheet that the released windings leave out.** [Others had found and traced this sheet before us](#the-sheet-between-46-and-47). 26.8 cm² of the corrected winding 46 lie more than 56 µm from all 37 released windings. Without every cell that has even one corner with nothing bright within 56 µm in the scan, it is still 25.0 cm². Two separate scans show the same rows of letter-like marks there.
- **Tested on 298 traced surfaces from 26 scans,** with published reference surfaces as the answer. On average all four test sets get better. 236 of the surfaces get better, 52 worse, and 10 stay the same.
- **A test set for repair tools:** [20 real tracing errors](testset/README.md) with their answers and an offline scorer.
- **To use it:** one command, a normal computer, standard tifxyz files in and out. The [ten corrected windings](https://huggingface.co/datasets/connaaa/PHerc0139-windings-40-49-layerslip) can be downloaded, each with an ink page.

![Ink of winding 42 at a crack. As released, the lines on the left run between the lines on the right. Repaired, they meet.](pictures/winding42_ink.jpg)

*Winding 42 at a crack. The same public ink reader read both in the same scan, so only the surface differs. The tool moved the part left of the red edge. (The reader had seen the team's ink maps of the released windings 42 and 43 in training, but no repaired surface.)*

## Try it in a minute

The folder `example/` holds 3.3 cm² of the released winding 42, cut out at the crack.

**1. Build the container**

```
docker build -t layerslip .
```

**2. Repair the piece.** This takes about a minute and 2.4 GB of memory on one processor core.

```
docker run --user $(id -u):$(id -g) -v $PWD/example:/data layerslip /data/winding42_piece /data/out --prediction https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr
```

`out/report.json` should say that 37% of the piece had slipped (`share_slipped`) and that 1% could not be brought back.

**3. Draw what it did**

```
docker run --user $(id -u):$(id -g) --entrypoint python -v $PWD/example:/data layerslip show.py /data/winding42_piece /data/out /data/example.png --scan https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr
```

![The example: slip map, the scan along both surfaces, and a cut through the scan](pictures/example.jpg)

*Top left: white is on the starting sheet, red and blue have slipped to one side or the other, grey is unknown.*

## Results

| test surfaces | score | as traced | other tool | **this repair** | gain over the trace, 95% range |
|---|---|---:|---:|---:|---:|
| 24 traces of about 3.4 cm², our own tracer, 5 scans | F1 | .393 | .394 | **.437** | +.044 [.018, .072] |
| 96 traces from the official tracer, 8 places in 4 scans | F1 | .336 | .339 | **.374** | +.038 [.006, .067] |
| 116 small patches of ATLAS-15k, 21 scans | coverage | .737 | .741 | **.803** | +.065 [.037, .098] |
| 62 new patches of ATLAS-15k, 16 of those scans, scored last | coverage | .757 | .759 | **.835** | +.078 [.043, .112] |

"Other tool" is [tifxyz-mesh-correct-open](https://github.com/Kaymue-commits/tifxyz-mesh-correct-open) v7 at its default settings, with the same traces, scan and surface prediction. It came before ours and is made for local errors on mostly sound surfaces. At 3 voxels it does as well as ours on the 62 new patches. The settings, the scores and the list of surfaces were fixed before the final version was run on them, once.

![Every test surface as one dot, score as traced against score after the repair](pictures/every_test_surface.png)

- Both scores count how much lies within 6 voxels of the reference surface (52 to 56 µm, depending on the scan).
- **Writing comes back too.** The same public ink reader read 24 test places before and after the repair. Compared with the ink on the reference surface, 19 get better and 5 worse (average precision .402 → .426, 95% range of the gain .010 to .040).
- **Many changes are small, and some are for the worse.** 41 of the 96 official traces move by less than .005. The two worst patches fall from .69 to .37 and from .53 to .31.
- **Not all of this is independent.** The ATLAS patches were made with the same kind of surface prediction the tool reads. An earlier version had been scored at the places of the 24 traces, and half of the official traces are from places used while building the tool.

> [!TIP]
> **Try your own repair.** [testset/](testset/README.md) holds 20 of the 24 traces with real tracing errors, the published reference surfaces and our results, as plain grids (57 MB). `python testset/score.py` checks our scores or scores another method, and `python testset/table.py` rebuilds the table above. Neither needs scan data.

[RESULTS.md](RESULTS.md) has the definitions, the results without scan 0358, the ink test in full and everything that is not independent.

## Ten corrected windings

The Vesuvius Challenge has published 37 windings of PHerc0139. Winding 42 should lie on the sheet right after winding 41, and so on. `check_neighbours.py` counts the predicted sheets between each winding and the next one:

![Maps for eleven pairs of windings, as released and with windings 40 to 49 corrected. The three worst pairs go from 18, 13 and 19 percent to 83, 95 and 89 percent.](pictures/neighbours_0139.png)

<details>
<summary>The same as numbers, with the other tool</summary>

| | 39→40 | 40→41 | 41→42 | 42→43 | 43→44 | 44→45 | 45→46 | 46→47 | 47→48 | 48→49 | 49→50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| as released | .83 | .77 | .18 | .85 | .84 | .81 | .13 | .19 | .88 | .80 | .76 |
| after the other tool | .83 | .77 | .17 | .86 | .86 | .81 | .13 | .19 | .89 | .80 | .77 |
| with 40 to 49 corrected | .88 | .81 | .83 | .86 | .91 | .93 | .95 | .89 | .91 | .87 | .81 |

The other tool ran at its default settings on the same ten windings, without the help described below. It is made for local errors, so it leaves these large slips as they are.

</details>

**These three pairs had been reported before us.** nerln reported in August that 45 and 46 are nearly the same surface and that a sheet seems to be left out before 47 ([#1547](https://github.com/ScrollPrize/villa/issues/1547)). damsolanke added 41 and 42 there in October. EconLearn ([#3060](https://github.com/ScrollPrize/villa/issues/3060)) and mrluker ([#3076](https://github.com/ScrollPrize/villa/issues/3076)) measured it again in December, and ElaiWK, milkem223 and daskaersan found and checked places where 45 and 46 cross from one sheet to another.

Every winding was repaired on its own. Eight used the default start. For 41 and 46 we chose the start after seeing the count, because most of their released surface lies on the sheet of a neighbour.

![One place on winding 43 as released, after the other tool and after this repair, along the surface and in the slice of the scan](pictures/compare43.jpg)

*Top: the papyrus along each surface. Bottom: the slice of the scan at the dashed line (z 6048). As released, the surface crosses an empty gap to another sheet. The other tool, made for local errors, leaves it there. The crack itself is real, and on the right it still shows as holes.*

### Checked against a separate unrolling

On December 23, AndreasHad04 published [an unrolling of the whole scroll](https://github.com/AndreasHad04/pherc139-unrolled) with 108 numbered turns. It was made without the released windings and without this tool, and it starts from another model than ours. So its numbers can tell which sheet a winding is on:

![Ten windings coloured by sheet. As released, most cover parts of two or three sheets. Corrected, each lies on one sheet over 93 to 98 percent of the area.](pictures/sheets_0139.png)

*A winding's own sheet is the one that lets the count go up by one from each winding to the next.*

- **From each winding to the next sheet:** 59% of the area as released, 89% corrected (mean of the nine pairs from 40 to 49). For the three worst pairs it is 14% to 17% before and 82% to 92% after. The count above gives nearly the same.
- **All ten windings gain.** A little sharing is new: 40 and 41 lie on one sheet over 13% of the area, before 10%, and 46 and 47 over 5%, before 1%.
- **It is no ground truth.** Its author calls it a first pass with known jumps. We count only the 80% to 88% of the nodes where its number is clear. We do not know what its model was trained on.

`check_turns.py` repeats this in about a minute, after a 1.2 GB download. If you work on this scroll, use that unrolling too: it covers all of it, ours only ten windings.

### Checks that do not use the prediction

The count uses the same surface prediction as the repair, so it cannot prove the repair right. These checks do not use it:

| check | as released | corrected |
|---|---:|---:|
| Median distance between windings 45 and 46, in voxels (no scan needed) | .1 | **14.6** |
| Median distance between windings 41 and 42 | 1.9 | **13.0** |
| Raw scan: suspicious stretches with a jump to another layer | 40&nbsp;of&nbsp;43 | **4&nbsp;of&nbsp;43** |
| Writing: match of the lines across 63 repaired edges | .31 | **.48** |
| Layers counted in nine sections kept aside: an extra one beside the crack | 26&nbsp;of&nbsp;36 | **0&nbsp;of&nbsp;36** |

The stretches were picked because they looked wrong, so this is no error rate. Two of the 4 are new. Winding 43 gets slightly worse in the test of the writing.

<details>
<summary>Each check in more detail</summary>

- **The distance between windings.** This needs no scan at all, only the surfaces. As released, windings 45 and 46 are practically one surface: the median distance is .1 voxels. Between 41 and 42 it is 1.9. The other neighbours lie 11 to 16 voxels apart, except 46 and 47 with 25.5, where a sheet is left out. With the ten corrected, every pair lies 11 to 15 voxels apart. This shows that two windings no longer share a sheet, not which sheet is the right one.
- **The raw scan.** At 43 suspicious stretches along the crack, picked because they looked wrong, the released surface jumps to another layer in 40 and the repaired one in 4. Two of those 4 are new. The stretches overlap: counted as 13 separate places, 12 had a jump before and 3 have one now. In 42 of the stretches the other tool could be compared too: 39 jump as released, 39 after the other tool, 4 after this repair.
- **The writing.** Lines of writing have to continue across a repaired edge. At 63 such edges in seven windings, the lines on the two sides match better on the corrected surface (correlation .31 → .48, 90% range of the gain .06 to .31). Six windings improve, winding 43 gets slightly worse. The rule was fixed before the reading. Where nothing was marked, the lines match at about .53, before and after, except in the two windings with a chosen start.
- **Counting layers in the scan.** In nine sections kept aside, an extra layer beside the crack shows up in 26 of 36 cases as released and in none after the repair. In nine more sections outside the fixed height range, the repair changes little.

</details>

### The sheet between 46 and 47

This sheet is not our find. When we published this page, others had already traced it: andreaenea0 ([Scroll Layers](https://github.com/andreaenea0/scroll-layers)), PokeOasisMMO (Interleaf, in [#3076](https://github.com/ScrollPrize/villa/issues/3076)), samvsnvsn ([skipped-sheets](https://github.com/samvsnvsn/skipped-sheets)), who also read it in both scans, and AndreasHad04 ([the whole scroll](https://github.com/AndreasHad04/pherc139-unrolled)). We only learned of their work afterwards. What we add is that the repair moves the released winding 46 onto this sheet once it is given one start point there. AndreasHad04 places the sheet at the end of turn 43 and the start of turn 44. The corrected winding 46 lies on those two turns over 98% of the area we could count. We have not compared it with the other three.

The reader finds the same marks in the 9.4 µm and in the 2.4 µm scan (correlation .85, and never above .30 with one page shifted). They do not match the ink published for the windings on either side:

![The same place on the repaired winding 46 in two scans, and on windings 45 and 47](pictures/sheet46_between.jpg)

A second reader, trained on another scroll only, agrees weakly with the first, but better than at any of the 84 shifts we tried. **We do not claim any reading of the text.**

[PHERC0139.md](PHERC0139.md) has the count for every pair, the whole of winding 46, all ten ink pages, each check in full, and a picture of a place the repair made worse.

## Where it does not help

> [!IMPORTANT]
> **Repair a winding only when the count points at it, and count again afterwards.** Most released windings were fine, and there the repair does not help. Over the other 25 pairs, the share on the next sheet goes up for 10 and down for 9. The largest drop is from 75% to 61%.

- Between the corrected 40 and 41, the two windings still share a sheet over 16% of the area, by the count above. In some slices the corrected 41 crosses a gap from one sheet to the next.
- The corrected surfaces run through open space a little more often. Over the ten windings, 1.5% of the nodes have no bright voxel within 56 µm in the scan, before it was .7%. In winding 46 it is 4.4%, before .9%. The finer scan confirms this in a sample. 98% of the new ones are marked in `warning.tif`.
- It moves a surface. It does not close large tears and does not add area.

## How it works

1. At every node the surface prediction is read along the normal, 72 voxels to either side. The sheets show up as a row of peaks.
2. Between two neighbouring nodes on one sheet, the row of peaks stays where it is. Where the surface slips, the row moves past it. That movement is measured between all neighbours.
3. The best fitting sum of all movements, starting from the start point, tells how far each node is from the sheet it began on. The fit gives less weight to links that disagree with the others, so a local mistake does not spread over the whole surface.
4. The profiles are shifted by the result and measured again, five times in all. Each time the estimate ends on the middle of the nearest sheet.
5. The surface is moved by that amount. Compared with the given surface on the same grid, no triangle flips, and no new contact appears between triangles that share no corner. Both are checked on the saved surface, for both ways of cutting its cells into triangles. Where the move would break this, that spot is held back and the rest still moves. Triangles that already share a corner are not checked: on 42 test surfaces 2,106 such pairs crossed before the repair and 2,072 after it, 16 of them new.

The start point decides which sheet counts as the right one. By default that is the seed in `meta.json`. Many published surfaces have none. For those, the sheet that most of the surface lies on counts as the right one.

## Use

In the container as in the example above (with the folder that holds your surface after `-v`), or `pip install -r requirements.txt` and

```
python fix_surface.py SURFACE OUT --prediction URL [--start Z Y X] [--level 2] [--cut]
```

`SURFACE` is a tifxyz folder. Any node spacing will do, as long as rows and columns have the same. `URL` is the published surface prediction of the same scan (OME-Zarr, uint8), from the web or from disk. If it was made on a smaller copy of the scan (`-m7-L2-` in its name, a quarter of the size), add `--level 2`. Surfaces and `--start` are always in voxels of the full scan. Distances in the maps are in voxels of the prediction. A prediction looks like this:

```
https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0343/representations/predictions/surfaces/20250521140437-surface-20260413222639-surface-m7-L0-th0.2.zarr
```

Only the blocks around the surface are downloaded. A surface of 4 cm² takes about a minute, a whole winding of 40 cm² about 25 minutes.

`python check_neighbours.py WINDING_1 WINDING_2 WINDING_3 --prediction URL --picture OUT.png` counts the sheets between each winding and the next one, as in the maps above, and gives the distance between them. In the container: `docker run --entrypoint python -v $PWD:/data layerslip check_neighbours.py …`. Where windings share a sheet or leave one out, start the repair of the wrong one on the right sheet with `--start`.

`python check_turns.py UNROLLING WINDING_1 WINDING_2 …` is for PHerc0139 only. It compares windings with a clone of [AndreasHad04's unrolling](https://github.com/AndreasHad04/pherc139-unrolled).

In crushed areas the rules against folds and contacts can hold a part back. `--cut` leaves out what is known to be more than 6 voxels from its sheet. Places without a measurement stay in, so `--cut` is no proof that the rest is right.

`OUT` holds the repaired surface with one node every 6 voxels (24 with `--level 2`), and on the same grid the maps below. They describe the measurement. They are no second check of the result.

| file | what it holds |
|---|---|
| `slip.tif` | voxels along the normal from the given surface to the sheet it started on |
| `warning.tif` | the same for the given surface as a mask: 0 less than 6 voxels from that sheet, 1 at least 6, 255 unknown |
| `agreement.tif` | how alike neighbouring profiles are, 0 to 1 |
| `misfit.tif` | how badly a node fits its neighbours, in voxels |
| `moved.tif` | how far the repair moved the node, in voxels |
| `remaining.tif` | `slip` minus the movement: voxels that should still separate the repaired surface from that sheet |
| `report.json` | the settings and a summary |

`show.py SURFACE OUT PICTURE.png --scan URL` draws the slip map, the scan along the old and the new surface, and a cut through the scan with both.

## Limits

- The result is only as good as the surface prediction. Where the prediction misses a sheet or joins two, the measurement can be wrong too.
- The sheet at the start point is taken as the right one. A wrong start gives a consistent surface on the wrong sheet.
- It moves a surface. It does not add area. Resampling to 6 voxels can close a gap of a single node.
- Slips of more than 60 voxels are not followed.
- Surfaces with tears of more than 400 voxels, and very large ones, are refused with a message, because the check for contacts would need too much memory.
- The settings were chosen on scans with voxels of 8.6 to 9.4 µm. Other resolutions are untested.
- Every reference surface of scan 0358 that we could test on lies in the top part of that scan, which the 3D Ink Detection prize reserves for its own test. Scan 0358 was used while choosing the settings, and leaving it out gives the same choice. [RESULTS.md](RESULTS.md) gives the totals with and without it. Do not use this tool with these settings in an entry for that prize.
- No reading of text is claimed anywhere here.

## Related tools

- [tifxyz-mesh-correct-open](https://github.com/Kaymue-commits/tifxyz-mesh-correct-open) (Kaymue-commits) came first in moving a switched surface back. It has a mode that uses only the shape, and one that reads the scan and the prediction along the normals and picks a layer by graph cut. We compare with it above.
- [vesuvius-sheet-reseat](https://github.com/hayasheesh/vesuvius-sheet-reseat) (hayasheesh, published on 22 December 2026) also moves a patch back to the sheet it started on. It reads the winding offset from the trained winding-surface model v3 and needs a graphics card. On its own test, 318 patches from five scrolls, the share on the wrong sheet falls from 25% to 37% before to 2% to 5% after. That is a larger gain than ours, on a different test. We have not run the two side by side. If you have the model and a graphics card, try it first on short patches. This tool needs neither, and it has been used on whole released windings.
- [sheet-ridge-audit](https://github.com/landonking0808/sheet-ridge-audit) (landonking0808) finds suspected switches from the phase of the Lasagna field along the normal and ranks them for a person to check. The idea behind steps 1 to 3 is the same. We arrived at it separately. What we add is the movement back, and a test on real tracing errors.

Several more tools for this problem came out in the same days as ours. We have not run any of them against it:

- [skipped-sheets](https://github.com/samvsnvsn/skipped-sheets) (samvsnvsn, December 23) finds and traces a sheet that two neighbouring surfaces leave out. Ours only moves surfaces that exist.
- [FoldRepair](https://github.com/AAstroA/Vesuvius-Challenge) (AAstroA, December 24) follows one sheet through a crossing from one trusted point and writes a new patch.
- [tifxyz-retrace](https://github.com/iamwangxi/tifxyz-retrace) (iamwangxi, December 25) splits one mixed trace into two candidate surfaces.
- [SheetSnap](https://github.com/Ranashubham19/vesuvius-sheetsnap) (Ranashubham19, December 25) and [REFINA](https://github.com/abrahambohorquez/refina) (abrahambohorquez, December 19) move a surface onto the nearest sheet under a limit on how much neighbours may differ.
- [sheetlock](https://github.com/Lishishui/sheetlock) (Lishishui, December 25) fits several neighbouring sheets at once so that they cannot cross.
- [follow-the-layers](https://github.com/ChristopherBartak/follow-the-layers) (ChristopherBartak, December 25) traces from guide points that a person sets.

<details>
<summary>More tools that find switches, number windings or check the geometry</summary>

- `locate.py` in [AndreasHad04's unrolling](https://github.com/AndreasHad04/pherc139-unrolled) gives the turn number of every node of a PHerc0139 surface, so it shows where a surface changes sheet.
- [OneSheet](https://github.com/praysimanjuntak/onesheet) (praysimanjuntak) finds sheet switches in PHercParis4 and PHerc0139 traces and cuts the traces there. It does not move them.
- [labelscope](https://github.com/rodriguescarson/labelscope) (rodriguescarson) finds the dark seam between two wraps in 2.4 µm scans.
- [tf-kelly/scrolls](https://github.com/tf-kelly/scrolls) assigns winding numbers to whole patches and lists joins that disagree.
- tifxyz-doctor, tifxyz-surgeon and tifxyz-repair check or repair the geometry of a surface, without looking at the scan.

</details>

## Credits

- Surface prediction m7: Vesuvius Challenge, Apache-2.0 (`scrollprize/surface_m7_nnunet`). Predictions, scans and published segments: Vesuvius Challenge open data, CC BY-NC 4.0.
- Earlier reports on the windings of PHerc0139: nerln, damsolanke, EconLearn, mrluker, ElaiWK, milkem223 and daskaersan, in the [villa issues](https://github.com/ScrollPrize/villa/issues/3076).
- Turn numbers for the check of PHerc0139: [AndreasHad04's unrolling](https://github.com/AndreasHad04/pherc139-unrolled), meshes CC BY-NC 4.0, `locate.py` MIT.
- Reference surfaces: published segments of the Vesuvius Challenge, and for scroll 0343 [Erwin Nieuwlaar's spiral fit](https://github.com/Nieuwlaar/pherc343-first-letters).
- Reference patches: [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k), MIT.
- Official tracer used for the test surfaces: `ScrollPrize/villa`, MIT.
- Ink reader: [argus-v3-rot](https://huggingface.co/sgoutteb/argus-v3-rot) (sgoutteb), made from [argus-v3](https://huggingface.co/ruiconte/argus-v3) (ruiconte) and [reader-v3](https://huggingface.co/domenicor046/reader-v3) (domenicor046), all MIT.
- Second ink reader: [PHerc.1667-iteration-5](https://huggingface.co/scrollprize/PHerc.1667-iteration-5), MIT.
- Licence of this code: MIT. The data in `example/`, `testset/` and `pictures/` come from the open data and stay under CC BY-NC 4.0.
