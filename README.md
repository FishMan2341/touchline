# Touchline

**Same goal. Far-side ads got almost 4 times the airtime.**

![An empty soccer stadium with a row of blank ad boards behind the goal. The words under it say: Same goal. Far-side ads got almost 4 times the airtime.](site/share.png)

Ads stand all around a soccer field. The main TV camera sits on one side, so it sees more of the far side than the near side. In six matches from Australia's A-League, ads on the far side of the goal were on that camera 3.8 times as long as ads on the near side.

One club's price list, from Rochdale AFC in England, has a single price for both sides. We did not measure Rochdale's matches, and we did not count replays or close-ups, so this does not show that its price is wrong.

**[See the short version](https://fishman2341.github.io/touchline/)** or [all the details](https://fishman2341.github.io/touchline/details/).

## How it works

Open tracking data records where the four corners of the TV picture land on the grass. From those corners this code works out where the camera sat, where it pointed and how far it zoomed, and then how long each metre of board was in the picture. It never looks at video.

The 3.8 comes from six matches kept sealed for the test, with a 95% interval of 3.3 to 4.3. Rochdale's list and Nielsen's 2020 estimates each put a single figure on the whole area behind the goal.

The site is in [`site/`](site). To open it locally:

```
python -m http.server -d site
```

## Price a board

Python 3.11 or newer. No data download is needed.

```
pip install -e .
python -m touchline price --side right --at 20 --length 6
```

```
6 m board behind the right goal, 20 m from the goal's centre, far from the camera

  Main-camera airtime    12 min 54 s in an average match
  Share of exposure      1.76% of all camera-facing boards

  Its part of a 100,000 perimeter budget
    by exposure          1,763  (1,370 to 2,156, one SD between matches)
    Rochdale AFC list    2,894
    Nielsen estimates    1,757

Main camera only. Replays and close-ups are not measured.
```

Move it to the near side with `--at -20` and the exposure price falls to 511. `--side far --at 0` is the halfway line. `--budget` sets the total.

*Airtime* is seconds in the main camera's picture. *Exposure* also counts how much of the picture the board fills.

## Results

The pass marks were written and pushed before the six test matches were downloaded ([PREREG.md](PREREG.md), tag `test-freeze`). The test ran once ([RESULT.md](RESULT.md), tag `test-result`).

| Question | Result | Verdict |
|---|---|---|
| Does a map learned from 14 matches beat a six-zone price list? | 7.10% of a budget on the wrong metres against 7.96%. Gain 0.86 points (0.57 to 1.15), better in 6 of 6 | Pass |
| Does a model built for each stadium beat the list? | Gain 1.09 points (-1.10 to 3.28) | **Fail** |
| Is the far half behind the goal above 3 times the near half? | 3.8 times (3.3 to 4.3) for full halves. The frozen code left out the middle nine metres and gave 4.85 (4.08 to 5.77) | Pass either way |
| Is the camera recovered accurately? | Median misfit 0.07 to 0.25 m as scored, against a limit of 0.25 m. The score halved the weight of the two far corners; at full weight Sky Stadium is 0.33 m | Pass as scored, fail at full weight |

A check before release found the two mismatches in the last two rows. They are written up in [RESULT.md](RESULT.md#check-before-release), and `python -m touchline audit` recomputes them.

The map's gain is small. Most of the value comes from splitting the behind-goal boards into three prices, which cuts the misplaced money from 10.7% to 8.0%.

**In money (exploratory, done after the test).** Spread 100,000 pounds over the perimeter at [Rochdale AFC's published prices](https://rochdaleafc.co.uk/perimeter-advertising-boards/) and about 65,000 goes behind the goals. Split by main-camera exposure, it is about 29,000. The exposure is from A-League matches, not from Rochdale's. Against [Nielsen's 2020 zone estimates](https://www.sportspro.com/news/premier-league-sponsorship-value-stadium-wraps-behind-closed-doors/) about 14,000 would move. The Rochdale page is undated and mentions a Channel 5 show that ended in 2018, so its prices may be old. Details and assumptions are in [FOLLOWUP.md](FOLLOWUP.md).

## Limits

- **Main camera only.** Replays, close-ups and cutaways are 31% to 44% of frames and are not measured. A [published count of all cameras](https://doi.org/10.1371/journal.pone.0223662) at one stadium found a softer sideline-to-goal gap, 1.5 against 2.8 here, and a softer far-to-near gap, about 2.0 against 4.1.
- **One league.** 20 A-League Men matches at nine stadiums.
- **Board positions are assumed:** 4 m behind the lines, 0.9 m tall. No stadium was surveyed. The distance changes the size of the gap: counted straight from the picture corners, the far half gets 3.1 times the near half with boards on the goal line, 3.5 at 2 m, 3.9 at 4 m and 5.0 at 8 m.
- **Players standing in front of a board are ignored.**
- **This does not show that a club's price is wrong.** Clubs also price for the crowd, for replays and for scarcity.

Everything that was tried, including the failures, is in [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md).

## Reproduce

```
pip install -e .[test]
pytest
python -m touchline fetch            # streams about 1.3 GB, keeps about 55 MB
python -m touchline explore          # the 14 exploration matches
python -m touchline audit            # the check before release (needs the six test matches in data/)
python site/generator/build.py       # rebuild both pages from the result files
```

`python -m touchline sealed` refuses to run while `results/sealed.json` exists. Every number on the short page and the details page is filled in by the generator from `results/`, `web/` and the ledger.

## Who made it

AI agents did the research and wrote the code.

## Data and licences

Tracking data: [SkillCorner Open Data](https://github.com/SkillCorner/opendata), MIT licence, copyright SkillCorner ([licence text](SKILLCORNER_LICENSE.txt)). Thanks to SkillCorner and PySport for publishing it. The files in `web/` and `site/data.json` are derived from it and hold positions only, with no player names or ids.

Code: [MIT](LICENSE). Typeface on the site: Archivo, [SIL Open Font License](site/fonts/Archivo-OFL.txt).

Photo: Michal Jarmoluk, [CC0](https://creativecommons.org/publicdomain/zero/1.0/), with the ad names painted over. It shows a stadium in Poland that is not in the data ([source](site/img/SOURCE.md)).

This project is not affiliated with SkillCorner, Nielsen, any club or any broadcaster.
