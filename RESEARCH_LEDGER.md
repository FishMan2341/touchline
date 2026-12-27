# Research ledger

Everything tried in this lane, in order. Exploration used 14 matches; six were sealed by a random draw (seed 6) before any camera data was opened. The first match, 1886347, was downloaded before the draw and so was never eligible to be sealed.

| # | Idea | Outcome |
|---|---|---|
| 1 | Recover the camera from the four picture corners | Works. Median misfit 0.04-0.19 m. Same-stadium seats agree within about 2 m horizontally; height is looser. No published camera position found to check against. |
| 2 | Exposure per board metre | Halfway is best (relative area 1.9), corners 1.3, behind goal 0.7 far from the camera and 0.25 near it. |
| 3 | "Halfway is not really the best spot" | Wrong. It is. |
| 4 | Near versus far half behind goal | Far half gets 5.5x the airtime (per match 3.4 to 9.3). Holds for board offsets of 3, 4, 6 and 8 m. |
| 5 | Forecasting unseen stadiums | Misplaced budget: flat 27.8%, 4 zones 11.2%, bell curve 10.9%, 6 zones 8.2%, learned map 7.3%, stadium model 6.4%. The unsymmetrised map scored 7.5% and was dropped. |
| 6 | Another match at the same stadium as the forecast | 7.5%, no better than the average map (7.5% on those matches). Dropped. |
| 7 | Stadium model without the correction factor | 6.5%, against 6.4% with it. The corrected version was kept after seeing both. |
| 8 | "Dull football shows more boards" | No support. Attacking phases show slightly more board area per second than build-up. |
| 9 | Home side's attacking end gets more airtime | Tracks home possession (r = 0.70 over 28 halves), noisy: 17% to 84%. |
| 10 | Camera movement forecasts the ball | Failed. First version scored worse than ball motion alone. A simpler stacked version cut squared error 0.9-1.9%, and at most 0.23% once player positions were known. The camera trails the ball by 0.3-0.6 s. |
| 11 | Locate the ball from the camera alone | Median error 10.8 m, against 13.2 m for the picture centre. Dropped. |
| 12 | Compare with a published manual count (PLOS ONE 2019, doi 10.1371/journal.pone.0223662, 15 boards, one stadium, all cameras) | Mixed. Correlation 0.57; 0.91 after averaging left and right. Their far/near gap is about 2.0 against 4.1 for ours on that layout, and sideline/goal 1.5 against 2.8. Board lengths and numbering direction were assumed. Other cameras flatten the pattern. |

## StatsBomb Open Data: looked at, then excluded

StatsBomb 360 footprints were explored early on. Their terms bar commercial use and ask users to register, so the source was dropped. No StatsBomb code, data, figure or claim is in this project. No model, zone boundary or parameter was chosen with it: each was fixed on SkillCorner matches first. One thing cannot be undone: the author had seen that source before writing the pass marks. The marks were set from the SkillCorner exploration figures alone.

## Differences between the exploration scripts and this package

The package is a rewrite. It takes evenly spaced frames where the scripts sampled at random, and reproduces the exploration scores to within 0.1 points.

## After the freeze

| # | Step | Outcome |
|---|---|---|
| 13 | Sealed test, one run | Map and near/far gap pass, camera recovery passes barely, stadium model fails. See `RESULT.md`. |
| 14 | Follow-up on all 20 matches | Exploratory. Swings, stronger team's end, budget re-split. See `FOLLOWUP.md`. The 10-point gap used for the "clear favourite" row was picked by hand and only one cut was tried. |
| 15 | Price lists | Three found with prices by position. A FNB Stadium rate card refused automated access and was not used. An Accrington Stanley page loaded empty. |
| 16 | Check before release | The frozen far/near code left out the middle nine metres. Full halves give 3.79, not 4.85. The misfit had halved the weight of the far corners. See the end of `RESULT.md`. |
