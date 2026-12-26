# Sealed test result

Run once, on the code and forecasts tagged `test-freeze`. No fixes, no rerun. Full numbers: `results/sealed.json`.

| Pre-registered mark | Result | Verdict |
|---|---|---|
| 1. **Primary.** Learned map beats the 6-zone tariff | Misplaced budget 7.10% against 7.96%. Gain 0.86 points (0.57 to 1.15), better in 6 of 6 matches | **Pass** |
| 2. Stadium model beats the 6-zone tariff | 6.88% against 7.96%. Gain 1.09 points (-1.10 to 3.28), better in 5 of 6 | **Fail** |
| 3. Far half over camera-side half behind goal, airtime ratio above 3 | 4.85 (4.08 to 5.77), per match 3.8 to 6.2 | **Pass** |
| 4. Camera recovery | Median misfit 0.07 to 0.25 m, worst 95th percentile 0.45 m, halves within 0.11 m | **Pass, barely** |

Intervals are 95% Student t, n = 6. Other forecasts: flat 27.3%, 4 zones 10.7%, bell curve 10.4%.

## Read this alongside the passes
- **The gain is real but small.** Moving from 6 zones to the full map rescues under 1% of a budget. Most of the value comes from splitting the behind-goal boards at all: 10.7% misplaced with one behind-goal price, 8.0% with three.
- **Mark 4 was close.** Sky Stadium's median misfit was 0.2498 m against a limit of 0.25 m.
- **The stadium model failed at the new stadium that mattered.** At Sky Stadium it misplaced 12.1% against 9.4% for the tariff. At the three seen stadiums it did well (4.8% against 7.1%).
- **The two Kayo Stadium matches gave different seats:** 72 m back and 21 m up, then 68 m back and 13 m up. Either the camera moved or the recovery is less certain there. The data cannot say which.

## Seen and new stadiums (no pass mark)
| | Seen (3 matches, 3 stadiums) | New (3 matches, 2 stadiums) |
|---|---|---|
| 6-zone tariff | 7.07% | 8.86% |
| Learned map | 6.24% | 7.97% |
| Stadium model | 4.76% | 8.99% |
| Map gain, points | 0.83 (0.22 to 1.45) | 0.89 (-0.01 to 1.78) |
| Far/near ratio | 4.7 (2.5 to 8.7) | 5.0 (4.4 to 5.8) |

Over the five stadiums, not the six matches, the map's gain is 0.82 points (0.47 to 1.16).

Everything here is main-camera airtime. The camera was recovered in 56% to 69% of frames; the rest (replays, close-ups, cutaways) is not measured.
