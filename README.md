# touchline

What is each metre of pitch-side advertising worth, judged only by where the main TV camera was pointing?

SkillCorner's open tracking data gives the four corners of the TV picture on the grass, ten times a second. From those, this package recovers where the camera sits in the stand and how it pans, tilts and zooms, then works out which metre of board was in the picture, for how long, and how large.

Status: research code. The sealed test has been run: two results held, one was marginal and one failed. See [RESULT.md](RESULT.md). The pass marks were fixed first, in [PREREG.md](PREREG.md). Everything tried, including failures, is in [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md).

```
pip install -e .[test]
pytest
python -m touchline fetch      # streams about 1.3 GB, keeps about 55 MB
python -m touchline explore
```

What was learned afterwards is in [FOLLOWUP.md](FOLLOWUP.md), clearly marked as exploratory.

All figures are **main-camera airtime**. Replays, close-ups and cutaways are not in the data, so this is not total TV exposure and not a media value.

Data: [SkillCorner Open Data](https://github.com/SkillCorner/opendata), MIT licence, copyright SkillCorner. Thanks to SkillCorner and PySport for publishing it. Code: MIT.
