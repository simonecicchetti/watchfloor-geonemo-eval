# Worked example: Sumatra, Indonesia, December 2026

[`sumatra-reading.json`](sumatra-reading.json) is the reading Watchfloor held on 5 December 2026 for the
affected area GDACS drew for flood FL 1104253 in Indonesia (episode 3, over northern and western Sumatra, 137,522 km²): water counted per day on Copernicus Global Flood
Monitoring (Sentinel-1 radar) at about 24 m.

```
uv run scripts/assess_water.py assess < references/sumatra-reading.json
```

Result ([`sumatra-result.json`](sumatra-result.json)): `detected`, 25.9 km² on 30 November, the largest
of 3 passes in the 7 days to 5 December; latest water 5.2 km² on 1 December; 37% of the area under
the exclusion mask on the largest pass.

Three things the example shows:

- **The figure and its day belong to one pass.** The week's largest pass (25.9 km², 30 Nov) is not
  the latest one (5.2 km², 1 Dec). Pairing 25.9 with 1 Dec would be wrong.
- **A pass that saw nothing is information.** 29 November is a pass with 0 km² on the part of the area it covered; the four days
  after 1 December have no pass and say nothing.
- **Remove the three passes of the week and the status becomes `indeterminate`,** not
  `none_detected`: four days without a pass are not four dry days.
