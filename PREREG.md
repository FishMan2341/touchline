# Pre-registration

Written and pushed before any of the six sealed matches was downloaded. Tag: `test-freeze`.

**What was already known about them:** match id, date, team names and stadium.

**Dry run:** the scoring command was run on three exploration matches to check that it works; that output was discarded.

## Frozen
- Code in `touchline/`, forecasts in `models/frozen.npz`, split in `models/split.json`. All forecasts are fitted on the 14 exploration matches.
- Boards: 0.9 m tall, 4 m behind the far touchline and both goal lines, cut into 239 one-metre pieces. Camera-side boards face away and are ignored.
- Exposure of a metre: its share of the picture area, summed over main-camera time, both halves together.
- Error: percent of a budget, spread by the forecast, that sits on the wrong metres.

| Forecast | Meaning |
|---|---|
| `zone6` | One price each for halfway (within 17.5 m), wing (to 35 m), corner, and behind goal in three parts: camera side, middle, far side |
| `learned_map` | Average exposure map, left and right averaged |
| `stadium` | Exploration camera behaviour replayed from the target stadium's camera seat, times a correction |

The stadium model needs the camera seat. For a stadium seen in exploration it uses the exploration seat. For a new one it uses the seat recovered from the sealed match itself, as a stand-in for a survey. That uses the match's camera position, not where it pointed on average.

## Pass marks
All intervals are 95% Student t over matches (n = 6).

1. **Primary.** `zone6` error minus `learned_map` error: lower bound above 0.
2. `zone6` error minus `stadium` error: lower bound above 0.
3. Far half over camera-side half behind goal, airtime ratio (geometric mean): lower bound above 3.
4. Camera recovery, every match: median misfit at most 0.25 m, 95th percentile at most 1.0 m, and the two halves' seats within 1.0 m horizontally.

`flat`, `zone4` and `bell` are reported without a mark.

## What to expect
| | Exploration, one stadium held out at a time |
|---|---|
| Learned map gain over `zone6` | 0.89 points (0.64 to 1.15), 14 of 14 matches |
| Stadium model gain over `zone6` | 1.81 points (0.24 to 3.39), 11 of 14 |
| Far/near ratio | 5.5 (4.7 to 6.5) |

Resampling six exploration matches at a time, mark 1 passes 99.9% of the time and mark 2 14%. Mark 2 will probably fail through small numbers alone; it is kept because the claim would need it.

## Stadiums
Checked from the stadium field of each match's info file before freezing. Those files also hold line-ups and scores; only stadium and pitch size were printed.
- **Seen in exploration (3 matches, 3 stadiums):** 1996436 Mount Smart; 2013725 Ironbark Fields; 2017461 Melbourne Rectangular Stadium, the same ground as AAMI Park.
- **New (3 matches, 2 stadiums):** 1874553 and 1925299 Kayo Stadium, 2011166 Sky Stadium.

Both groups are reported separately, plus an interval over the five stadiums. Those carry no pass mark. Seen stadiums are an easier test than new ones.

## Rules
One run of `python -m touchline sealed`; the program refuses a second. Whatever comes out is committed under the tag `test-result`. A real bug would be fixed, disclosed, and both numbers reported.
