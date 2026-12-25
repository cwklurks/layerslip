# Released windings of PHerc0139

[Back to the README](README.md)

**Contents:** [Which windings are off](#which-windings-are-off) · [The sheet that the released windings leave out](#the-sheet-that-the-released-windings-leave-out) · [It carries letter-like marks](#it-carries-letter-like-marks) · [All ten corrected windings](#all-ten-corrected-windings) · [How far this can be trusted](#how-far-this-can-be-trusted) · [Where it does not help](#where-it-does-not-help)

## Which windings are off

The Vesuvius Challenge has published 37 windings of PHerc0139. Winding 42 should lie on the sheet right after winding 41, and so on. We counted the predicted sheets between each winding and the next one, at one point every 0.9 mm. Here are the pairs from 39 to 50, as released and with windings 40 to 49 corrected:

![For each winding: is the next one on the next sheet?](pictures/neighbours_0139.png)

- Windings 41 and 42 lie on the same sheet over 74% of the area we could count, windings 45 and 46 over 86%.
- Between windings 46 and 47 a sheet is left out over 70% of the area.
- Windings 41 to 44 change sheet at two long upright cracks.
- The newer versions of these windings (`-t2`, 16 November 2026) give the same shares to within about one point.

**This had been reported before us.** nerln reported in August that 45 and 46 are nearly the same surface and that a sheet seems to be left out before 47 ([#1547](https://github.com/ScrollPrize/villa/issues/1547)). damsolanke added 41 and 42 there in October. EconLearn ([#3060](https://github.com/ScrollPrize/villa/issues/3060)) and mrluker ([#3076](https://github.com/ScrollPrize/villa/issues/3076)) measured it again in December, and ElaiWK, milkem223 and daskaersan found and checked places where 45 and 46 cross from one sheet to another.

Every winding was then repaired separately. The tool never sees two of them at once. Ten of them, 40 to 49, are in the corrected set. The lower row of the picture is the count when the ten replace the released ones and their neighbours 39 and 50 stay as released.

<details>
<summary>The same as numbers, with the other tool</summary>

| next winding on the next sheet | 39→40 | 40→41 | 41→42 | 42→43 | 43→44 | 44→45 | 45→46 | 46→47 | 47→48 | 48→49 | 49→50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| as released | .83 | .77 | .18 | .85 | .84 | .81 | .13 | .19 | .88 | .80 | .76 |
| after the other tool, at its defaults | .83 | .77 | .17 | .86 | .86 | .81 | .13 | .19 | .89 | .80 | .77 |
| with the ten corrected | .88 | .81 | .83 | .86 | .91 | .93 | .95 | .89 | .91 | .87 | .81 |

</details>

- Eight of the ten used the default start. For windings 41 and 46 we chose it, after seeing the count: a point where the released winding itself lies on the sheet that is otherwise left out (`--start 3471.2 2273.3 3217.5` and `--start 5603.1 4512.8 2773.0`, as z, y, x). With the default, the tool keeps 41 on the sheet of 42 and 46 on the sheet of 45, because most of the released surface lies there. No tool can know which of the two was meant. The count shows that one sheet would then have two windings and the next one none.
- 40 and 49 were added after 41 to 48, because correcting only those eight made the joins to the released 40 and 49 worse (.77 → .73 and .80 → .75).
- At 40→41 the two windings still share a sheet over 16% of the area.

And this is the count for all 36 pairs, with the other windings repaired as well (pairs 39 and 49 as in the table):

![Share of the area where the next winding lies on the next sheet, for all pairs](pictures/all_pairs.png)

## The sheet that the released windings leave out

This sheet is not our find. Others had traced it before we published: andreaenea0, PokeOasisMMO, samvsnvsn and AndreasHad04. The [README](README.md#the-sheet-between-46-and-47) links to their work. AndreasHad04 places it at the end of turn 43 and the start of turn 44, and the corrected winding 46 [lies on those two turns](#a-separate-unrolling). We have not compared it with the other three.

26.8 cm² of the repaired winding 46 and 6.1 cm² of winding 41 lie more than 6 voxels (56 µm) from every surface the Vesuvius Challenge has released for this scan. This was measured to the faces of all 37 windings and the title piece, each in its standard, its `-t2` and its full-resolution version. It is a distance between surfaces, not proof of new text: where two of them come close, or at a fold, a released winding may partly show the same papyrus.

![A slice of the scan with the released windings 45, 46 and 47, and with the corrected 46](pictures/sheet46_slice.jpg)

*A slice of the scan (z 5270, 2.6 mm wide). As released, windings 45 and 46 lie on one sheet, and the sheet between them and winding 47 has none. The corrected winding 46 follows that sheet. It does not do so everywhere: at row 300, column 300 of the corrected winding, for example, it crosses an open gap beside a crack.*

## It carries letter-like marks

The same public reader read the repaired winding 46 twice: in the 9.4 µm scan it was traced in, and in the separate 2.4 µm scan, shrunk four times, through the published alignment between the two. In the uncovered area the two readings have a correlation of .85, or .82 without the smooth background along each row. With one page shifted by 2.7 mm or more, in any direction we tried, it never exceeds .30.

![The same place on the repaired winding 46 in two scans, and on windings 45 and 47](pictures/sheet46_between.jpg)

Across this area we find little overall match with the ink published for the windings next to it. This was tested with a separate method: the strokes in the reading, without the smooth background along each row, against the published ink at the nearest point of each winding (correlation, 1 = same strokes).

| repaired winding 46, 9.4 µm scan, against the published ink of | 45 | 46 | 47 |
|---|---:|---:|---:|
| where it lies within 3 voxels of that winding | .45 | .49 | .51 |
| where it lies more than 6 voxels from all released surfaces | .00 | .00 | .01 |

At 6 to 10 voxels it is still .05 to .07. In a few small patches the marks also resemble those read on winding 47. At two of the strongest ones the released winding 47 comes close to the layer being read, and at one of them the repaired surface sits in a gap. We cannot tell which sheet carries those marks.

The reader also does not need what lies at the released surfaces. At 84 places in the area it was given only a square of the scan in which every value it used lies more than 6 voxels from all of them. Its reading there still matches the one from the other scan, with a correlation of .77. A papyrus sheet can be thicker than that, so this does not rule out that some marks come through from a neighbour.

The whole sheet, read in the 2.4 µm scan. Blue lines surround the area that no released surface covers. Blank patches and vertical smears remain where the papyrus is damaged:

![The whole repaired winding 46](pictures/sheet46_whole.jpg)

Both readings come from one reader, so they are two scans but not two methods. This reader also knows the scroll: it was trained on the team's ink maps of 20 released windings, among them 45, but not 46 or 47. Those maps lie on the released surfaces, so none of them lies in this area, but the reader may have seen parts of it as surroundings.

So we ran a second reader once on a strip of the repaired winding 46: the [PHerc.1667 model](https://huggingface.co/scrollprize/PHerc.1667-iteration-5), which was trained on one segment of another scroll and never on this one. Its settings were chosen on the released winding 47, where it reaches a correlation of .36 with the published ink. The rule was fixed before the run: the two readers have to agree better at the same place than with one page shifted by 2.7 mm or more.

| second reader on winding 46, uncovered part of the strip, against | same place | highest of 84 shifted |
|---|---:|---:|
| first reader, 9.4 µm scan | **.29** | .21 |
| first reader, 2.4 µm scan | **.33** | .20 |
| published ink of winding 45 | .04 | .19 |
| published ink of winding 47 | .03 | .13 |

The rule is met, and the marks do not match either neighbour. But this is modest support. By eye the second reading is mostly grain, and no letter can be read from it alone. In the small part of the strip that a released surface does cover, the two readers do not agree (.02 and .08, below the shifted ones).

![The strip of winding 46 read three times](pictures/sheet46_second_reader.jpg)

> [!NOTE]
> We do not claim any reading of the text.

## All ten corrected windings

They were read by the same reader in the 2.4 µm scan. The full pages are in `ink/` of the corrected set. The reader had seen the team's ink maps of 42, 43, 45 and 48 in training, but not those of 40, 41, 44, 46, 47 and 49.

![Ink of the corrected windings 40 to 49](pictures/ten_pages.jpg)

## How far this can be trusted

The count uses the same surface prediction as the repair, so it cannot prove the repair right. These checks do not use it: a separate unrolling, the distance between windings, the writing, the slices of the scan, and the count of layers in the scan. The last two parts, on open space and on windings 40 and 41, show what is still wrong.

### A separate unrolling

[AndreasHad04's unrolling](https://github.com/AndreasHad04/pherc139-unrolled) gives every sheet of the scroll a turn number. It was made without the released windings, from the winding-surface model v3, while our repair reads the prediction m7. `check_turns.py` looks up the turn at every node, about 18 voxels apart. As its author advises, a node counts when a turn lies within 45 µm and the next one at least twice as far.

![Ten windings coloured by sheet, as released and corrected](pictures/sheets_0139.png)

Sheets from one winding to the next, by those numbers:

| | 39→40 | 40→41 | 41→42 | 42→43 | 43→44 | 44→45 | 45→46 | 46→47 | 47→48 | 48→49 | 49→50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| as released, next sheet | .82 | .66 | **.17** | .82 | .86 | .82 | **.14** | **.14** | .89 | .83 | .79 |
| with the ten corrected, next sheet | .87 | .83 | **.82** | .87 | .92 | .94 | **.92** | **.91** | .91 | .88 | .83 |
| as released, same sheet | .08 | .10 | .75 | .08 | .07 | .05 | .86 | .01 | .04 | .11 | .17 |
| with the ten corrected, same sheet | .09 | .13 | .10 | .10 | .05 | .04 | .04 | .05 | .03 | .10 | .16 |

And the turns each winding lies on. A winding starts at another angle than a turn, so two turns in a row are right:

| winding | as released | corrected |
|---|---|---|
| 40 | 37, 38, 39 | 37, 38 |
| 41 | 38, 39, 40 | 38, 39 |
| 42 | 38, 39, 40 | 39, 40 |
| 43 | 39, 40, 41 | 40, 41 |
| 44 | 40, 41, 42 | 41, 42 |
| 45 | 41, 42, 43 | 42, 43 |
| 46 | 41, 42, 43 | 43, 44 |
| 47 | 43, 44, 45 | 44, 45 |
| 48 | 45, 46 | 45, 46, 47 |
| 49 | 46, 47 | 46, 47 |

Turns with less than 3% of a winding are left out. The 3% of winding 48 on turn 47 are mostly the blue patch at its upper edge. Winding 49 has a smaller one at the same place. There either our surfaces or the turns change sheet. We have not looked at it in the scan.

The unrolling has slips of its own, and its author says so. 12% to 17% of the corrected nodes do not count, because no turn is near enough or two are about equally near. The training data of its model are not published. If the released windings were among them, that would favour the released surfaces, not ours.

### The distance between windings

This needs neither the prediction nor the scan. For every node of a winding we took the nearest node of the next winding and measured how far away it is along the normal, in voxels of 9.4 µm. Nodes count by the area they stand for. A node is left out if the other one is more than 60 voxels away or more than 6 voxels to the side. That covers most of the area for most pairs, but only 55% (released) and 78% (corrected) for 46→47, and 39% to 40% for 49→50. A second measurement, along the normal to the faces of the next winding instead of its nodes, gives somewhat larger distances and the same picture: 2.1 → 14.2 for 41→42, .1 → 15.5 for 45→46 and 30.3 → 15.6 for 46→47.

<details>
<summary>The distances for all eleven pairs</summary>

| | 39→40 | 40→41 | 41→42 | 42→43 | 43→44 | 44→45 | 45→46 | 46→47 | 47→48 | 48→49 | 49→50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| as released, median | 15.5 | 15.0 | **1.9** | 13.2 | 13.7 | 15.3 | **.1** | **25.5** | 13.6 | 12.7 | 11.3 |
| after the other tool, median | 15.4 | 15.2 | 0.4 | 13.5 | 14.1 | 15.5 | 0.1 | 26.1 | 14.5 | 13.2 | 12.2 |
| with the ten corrected, median | 15.1 | 12.2 | 13.0 | 12.3 | 14.4 | 14.7 | 14.6 | 13.8 | 14.2 | 13.2 | 11.3 |
| as released, closer than 3 | .07 | .07 | **.61** | .05 | .05 | .03 | **.85** | .01 | .02 | .07 | .12 |
| with the ten corrected, closer than 3 | .08 | .13 | .09 | .10 | .05 | .04 | .04 | .05 | .03 | .08 | .12 |

</details>

As released, 45 and 46 are practically the same surface. 40→41 and 42→43 get a little worse, from 7% to 13% and from 5% to 10% closer than 3 voxels. (The count with the prediction gives 8% and 16% for 40→41. It measures something else: both windings on one predicted sheet, also when they are more than 3 voxels apart.) The distance shows where two windings run together or leave a wide gap. It does not show papyrus, or which sheet is the right one. `check_neighbours.py` prints these numbers too.

### The writing

Lines of writing have to continue across a crack. The [picture at the top of the README](pictures/winding42_ink.jpg) shows this for winding 42. So we compared the lines on the two sides of every marked edge: once on the released surface, once on the corrected one, with the same reader in the 2.4 µm scan. The number is the correlation of the row profiles, 1 = the lines fall on the same rows. The places and the rule were fixed before the reading.

| winding | edges | as released | corrected |
|---|---:|---:|---:|
| 41 | 15 | .06 | **.30** |
| 42 | 12 | −.07 | **.55** |
| 43 | 11 | **.51** | .45 |
| 44 | 13 | .41 | **.48** |
| 45 | 6 | .51 | **.56** |
| 46 | 3 | .52 | **.65** |
| 47 | 3 | .24 | **.36** |
| mean of the seven | 63 | .31 | **.48** |

The gain is .17, with a 90% range of .06 to .31 from drawing windings again and again. Without 41 to 43, on which an earlier version of the test had been set up, it is .10 [.06, .13]. Windings 40, 48 and 49 have no usable edge.

In windings 40, 42 to 45 and 47 to 49 there are 234 places where nothing was marked. There the lines match as well as before (.53 and .53 on average). In 41 and 46 the start was chosen so that the whole winding moves to another sheet, so its unmarked places show other writing afterwards. There (4 and 34 places) the match falls from .79 to .53 and from .64 to .51.

<details>
<summary>An older, indirect version of this test</summary>

An earlier version of this test did not need the repaired surfaces at all. Wherever a marked part has a long upright edge, we compared the lines of published ink on its two sides (correlation of the row profiles, 1 = the lines fall on the same rows). The marked side was read once as released, and once from the released winding that lies where the repair puts it. The rule was fixed on windings 41 to 43:

| windings | as released | as repaired | gain, 90% range |
|---|---:|---:|---:|
| 41, 42, 43 (used to set the rule up) | .00 | **.48** | |
| 33, 44, 45, 47 | .12 | **.35** | +.23 [.13, .33] |

All seven go up. Where nothing is marked, the two sides of one winding reach .44 on average over 25 windings. The other windings have no such edge, or no released winding lies where the repair puts the marked part. This older test is indirect. It helps to tell which winding a marked part belongs to, not how exactly the surface lies on it.

</details>

### Slices of the scan

Along the crack we looked at 64 short stretches of windings 41 to 44 that an earlier look had flagged. In 43 of them, at seven heights, both ends of both surfaces could be found in the raw slice. The released surface jumps from one layer to another in 40 of the 43, the repaired one in 4. Two of those four are new, both at the same spot of winding 41. The stretches were picked because they looked wrong, and neighbouring ones overlap, so this is no error rate. Taken together they make 13 separate places on seven heights. 12 of them had at least one jump before, 3 have one now.

The [other tool](https://github.com/Kaymue-commits/tifxyz-mesh-correct-open) of the README was run on the same windings afterwards and judged by the same rule. In 42 of the 43 stretches all three surfaces could be found: 39 jump as released, 39 after the other tool, 4 after this repair. That tool is made for local errors, and the stretches had been picked on the released surfaces and ours, so this is no general ranking.

This is the place where ours is worse than the released surface:

![A place on winding 41 where the repair changes layer](pictures/worse_section.jpg)

### Counting layers in the scan

Density ridges were counted in the scan itself, without the prediction, the repaired surfaces or the ink. The counting rule, three regions and a height range were fixed on 18 cross sections. In nine other sections in that range, the median number of ridges between winding 39 and windings 41 to 44 is exactly one higher in the middle than on both sides in 7, 8, 6 and 5 sections. For windings 40 and 45 to 48 it is 4, 2, 1, 0 and 1. Whoever counted knew that windings 41 to 44 were suspected and had seen examples from 41 and 42.

The same nine sections were counted again on the repaired windings. The extra ridge in the middle was gone in all 26 cases where it had been, and it appeared in none of the ten others. The three regions now agree in 25 of 36 cases, before in 4. Nine more held-back sections lie outside the height range. There the extra ridge was rare (5 of 36 cases, now 1), but the regions agree in only 12 cases, no more than before, and winding 43 gets slightly worse. So this checks the repair in places. It cannot vouch for every point: ridges merge and split, and in several sections they cannot be followed across the crack.

The scan also shows that windings 45 and 46 are not the same everywhere. In part of the roll 46 generally lies further out, often by one ridge, so neither of them should be dropped. And at one spot we looked at closely (winding 46, row 895, column 182), both scans show one more bright layer between the corrected windings 46 and 47. It could be a fold, a split sheet, or a sheet still missed.

### Open space

Is there papyrus at all where the corrected surface runs? For all 12.1 million nodes of the ten windings we looked for a voxel of at least 70 grey levels within 6 voxels (56 µm). Before the repair .75% of them had none, after it 1.50%. Winding 46 is the worst, .9% before and 4.4% after. `--cut` leaves out about half of these places. Over the nodes that remain, the numbers are .60% before and .80% after.

- 98% of the newly dark nodes are marked in `warning.tif`.
- The numbers depend on the grey level chosen: at 60 they are .03% and .07%, at 84 .9% and 1.7%. So not every one of these nodes is in a gap. But the 2.4 µm scan mostly agrees: of 100 newly dark nodes that `--cut` leaves in, ten drawn per winding in 36 slabs of the scan, 97 are dark there too.
- Without every cell that touches a dark node, the area of winding 46 that no released surface follows shrinks from 26.8 to 25.0 cm², and that of winding 41 from 6.1 to 5.6 cm². The match between the two ink readings of winding 46 stays the same (.85).
- A surface on the wrong sheet can have papyrus everywhere, so this says nothing about the sheet.

### Between 40 and 41

There is not one cause for the 16% that these two still share. At z 4896 both the released and the corrected winding 40 jump to the sheet of 41 and back. At z 5792 and 7200 the corrected 41 crosses a dark gap. As far as we can follow the sheets, it goes from the one that 42 is on to the one that 40 is on. Moving one whole winding would not solve it.

## Where it does not help

- Most of the other windings were fine as released, and there the repair does not help: over the other 25 pairs the share on the next sheet goes up for 10 and down for 9, and falls by .4 points on average. The largest drop is from 75% to 61% (33 to 34). So repair a winding when the count points at it, and count again afterwards. `check_neighbours.py` does this.
- Windings 52 and 57 have places where neighbouring nodes lie 100 to 120 voxels apart. The repair does not close such tears.
- The count itself reaches only part of the area, 78% to 96% for most pairs, but only half of winding 34 and 40% of winding 49.
