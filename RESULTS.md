# Results on 298 test surfaces

[Back to the README](README.md)

**Contents:** [What is not independent here](#what-is-not-independent-here) · [Lies on the right sheet more often](#lies-on-the-right-sheet-more-often) · [The warning is worth following](#the-warning-is-worth-following) · [Brings writing back](#brings-writing-back)

The settings, the scores and the list of surfaces were fixed before the final version was run on them, once. "Other tool" is [tifxyz-mesh-correct-open](https://github.com/Kaymue-commits/tifxyz-mesh-correct-open) v7 (revision [fb81973](https://github.com/Kaymue-commits/tifxyz-mesh-correct-open/tree/fb81973cc88fa17a2c46670afef88499d3295027)) at its default settings, with the same traces, scan and surface prediction.

| test surfaces | score | as traced | other tool | **this repair** | gain over the trace, 95% range |
|---|---|---:|---:|---:|---:|
| 24 traces of about 3.4 cm², our own tracer, 5 scans | F1 | .393 | .394 | **.437** | +.044 [.018, .072] |
| 96 traces from the official tracer (`vc_grow_seg_from_seed`), 8 places in 4 scans | F1 | .336 | .339 | **.374** | +.038 [.006, .067] |
| 116 small patches of ATLAS-15k, 21 scans | coverage | .737 | .741 | **.803** | +.065 [.037, .098] |
| 62 new patches of ATLAS-15k, 16 of those scans, scored last | coverage | .757 | .759 | **.835** | +.078 [.043, .112] |

![Every test surface as one dot, score as traced against score after the repair](pictures/every_test_surface.png)

- **F1** joins two shares at 6 voxels (52 to 56 µm, depending on the scan): how much of the trace lies on the reference surface, and how much of that surface the trace covers. **Coverage** is the second share alone, away from the start point, because the patches are small.
- F1 is counted between 120 and 1450 voxels from the start point. Every scan counts the same, however many traces it has. The ranges come from drawing scans, and places within them, again and again.
- It is better on 23 of the 24 own traces, 83 of the 96 official ones, 81 of the 116 patches and 49 of the 62 new ones. It is worse on 1, 12, 29 and 10.
- Many changes are small: 41 of the 96 official traces move by less than .005. Losses of more than .05 happen on 2 of the 96, 9 of the 116 and 4 of the 62. The two worst patches are both from scan 0846B (.69 → .37 and .53 → .31).
- The other tool is made for local errors on mostly sound surfaces. At 3 voxels it does as well as ours on the 62 new patches.

## What is not independent here

- The 24 traces are new, but an earlier version had been scored at the same places. Half of the official traces are from places used while building the tool. On the other half alone the gain is +.040 [−.001, .081], and +.036 [−.006, .078] over the other tool.
- The reference surfaces are the published ones, from the Vesuvius Challenge and, for scroll 0343, from [Erwin Nieuwlaar's spiral fit](https://github.com/Nieuwlaar/pherc343-first-letters). They are not all traced by hand: going by its name, one of the two for scan 0841 was grown automatically.
- The ATLAS patches were made with the same kind of surface prediction the tool reads, so both can share an error.
- On the small patches an earlier, simpler version of this tool does as well (.815 on the 116, .827 on the 62).

Scan 0358 is a special case (see Limits in the README). Without it the first two rows read .371 → .411, +.041 [.010, .076], and .335 → .363, +.028 [−.002, .067]. The ATLAS rows never contained it.

## Lies on the right sheet more often

On the 24 traces, counted only where the reference surface itself runs along a predicted sheet (63% of the area): .72 → .78. The share on another sheet falls from .25 to .18.

## The warning is worth following

Counted on that same 63%, it marks 55% of the area that is on another sheet, and 86% of what it marks is on another sheet. An unmarked area is not proven right.

## Brings writing back

The same public ink reader ([argus-v3-rot](https://huggingface.co/sgoutteb/argus-v3-rot)) read all 24 places on the reference surface, on the trace and on the repaired trace. The ink on the reference surface serves as the answer. The rule was fixed before any result: the average gain has to stay above zero in a bootstrap over places.

| average precision | as traced | repaired | places better / worse | gain, 95% range |
|---|---:|---:|---:|---:|
| all 24 places | .402 | **.426** | 19 / 5 | +.024 [.010, .040] |
| without scan 0358 (20) | .383 | **.406** | 15 / 5 | +.023 [.007, .043] |
| only scan 0358 (4) | .498 | **.524** | 4 / 0 | +.027 |

At about half of the places the trace was already right where the writing is, and nothing visible changes. The picture shows the place with the largest gain and one from the middle.

![Ink at the place with the largest gain and at a middle one](pictures/ink_best_and_middle.jpg)

In scan 0841, where the reader finds little ink even on the reference surface, the eight places gain only .006 on average, and four of them get slightly worse.

A second, smaller check used the 48 official traces from the four places that played no part in building the tool, with the rule again fixed first. Averaged over the places, the average precision goes from .406 to .431, and 34 of the 48 traces get better. Almost all of this comes from one place: scan 0343 goes from .60 to .68, 0358 from .35 to .37 and 0211 from .218 to .223, while 1447 falls from .459 to .457. Scroll 0343 is in the training set the reader lists. The other scrolls in these two checks are not.
