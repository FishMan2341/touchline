# Follow-up, after the sealed test

**Exploratory. None of this was pre-registered**, and it uses all 20 matches, including the six already opened. Numbers: `results/followup.json`. Everything is main-camera airtime and picture area, not the value of a whole broadcast.

## Which metres swing most between matches
Scale: 1 = the average metre. SD is between matches.

| Zone | Average | SD of one metre | SD as a share of the average |
|---|---|---|---|
| Halfway | 1.91 | 0.22 | 11% |
| Wing | 1.67 | 0.18 | 11% |
| Corner | 1.31 | 0.20 | 15% |
| Behind goal, far side | 0.68 | 0.15 | 22% |
| Behind goal, middle | 0.67 | 0.19 | 30% |
| Behind goal, camera side | 0.18 | 0.09 | 55% |

- In absolute terms the far side 3 to 15 m right of halfway moves most, from about 1.4 to 2.4.
- For its size, a behind-goal board is the gamble: low on average and unpredictable per match.
- The steadiest metres are 17 to 21 m left of halfway. With 20 matches, left against right is probably chance.

## Does it matter which end the stronger team attacks?
Yes, on average, with wide spread. Share of behind-goal exposure at the end the stronger team attacks (50% = no effect):

| | Share | 95% interval | Matches above 50% |
|---|---|---|---|
| All 20 matches | 58.5% | 53.7 to 63.4 | 14 of 20 |
| 10 or more points apart | 59.9% | 53.6 to 66.1 | 10 of 13 |
| Home side instead of stronger side | 52.9% | 46.7 to 59.1 | |

- Single halves run from 37% to 84%.
- Stronger means more regular-season points at the end of 2024/25 ([table](https://en.wikipedia.org/wiki/2024%E2%80%9325_A-League_Men)). A buyer would not have known that in advance. A real forecast needs pre-match odds.
- Teams swap ends at half-time, so a painted board gains little. The effect is only usable on LED boards that can change by half.

## What it does to a budget
An illustrative 100,000 is spread over every camera-facing metre: 105 m on the far side, 134 m behind the goals.

| Priced by | Far side | Behind goals | Amount the exposure map would move |
|---|---|---|---|
| Exposure map | 71,300 | 28,700 | |
| Rochdale AFC price list, TV arc read as the far side up to the corners | 35,400 | 64,600 | 35,900 (33,700 to 38,300) |
| Rochdale AFC, TV arc read as halfway only | 32,600 | 67,400 | 38,700 (36,500 to 41,100) |
| Nielsen zone estimates, midpoints | 60,800 | 39,300 | 13,900 (13,200 to 14,700) |
| Same price for every metre | 43,900 | 56,100 | 27,400 (25,100 to 29,800) |

Within the behind-goal money, the map gives 19,500 to the half far from the camera and 9,200 to the camera side. The price lists do not separate them.

Sources:
- [Rochdale AFC](https://rochdaleafc.co.uk/perimeter-advertising-boards/), per 20 ft board per season plus VAT: behind goal 2,000, TV arc 1,500, corner 1,200, perimeter 1,000. Undated. The page mentions Channel 5's Football League show, which ended in 2018, so the prices may be old. It gives the goal board as "202ft", probably a typo.
- [Nielsen, reported by SportsPro](https://www.sportspro.com/news/premier-league-sponsorship-value-stadium-wraps-behind-closed-doors/), 2020, per match: halfway 200,000 to 600,000, corners 100,000 to 300,000, behind goal 70,000 to 200,000. Zone lengths are not given; equal lengths were assumed, and the corner figure was used for the wings.
- [Warrington Town](https://warringtontownfc.co.uk/posts/sponsorship-available-for-202526-season/1832), 2025/26, also charges more per foot behind the goals: 750 for 8 ft against 1,000 for 16 ft on the main stand. Not used in the table.

**Limits of the table**
- The intervals cover match-to-match variation only, not the prices or the unmeasured cameras.
- A club may price a behind-goal board for the crowd, for replays or for scarcity. None of that is measured here, so this does not show that any club's price is wrong.
- A published manual count covering all cameras at one stadium (PLOS ONE 2019, doi 10.1371/journal.pone.0223662) found a smaller gap between sideline and goal boards, 1.5 against our 2.8. A full-broadcast re-split would probably move less money.

## Files for a later page (`web/`)
Positions only; no names or ids. Credit SkillCorner wherever they are shown.
- `geometry.json`: pitch, board segments, zones, projection formula
- `cameras.json`: recovered seats for all 20 matches, by stadium
- `exposure.json`: exposure, spread and seconds per metre, tested forecast and tariff, budget split
- `segment.json`: 90 seconds at 5 frames a second from match 2006363, second half: camera pose, ball, 22 dots
