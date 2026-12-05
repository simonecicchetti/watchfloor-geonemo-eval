# Input and output contract

## Input (stdin, one JSON object, at most 1 MiB)

| Field | Type | Notes |
|---|---|---|
| `source` | string | The product the counts come from. Required. |
| `area_km2` | number | The area the water is counted in. Required. |
| `days` | list | 1 to 366 entries, one per day, any order. Required. |
| `days[].day` | ISO date | Unique. |
| `days[].pass` | boolean | Whether a radar pass looked at the area, or part of it, that day. |
| `days[].water_km2` | number | Required when `pass` is true, forbidden otherwise. |
| `days[].excluded_share` | number 0–1 | Share of the area under the exclusion mask. Required when `pass` is true, forbidden otherwise. |
| `window_days` | integer | Default 7. The window ends on the latest day given, not on today: list every day up to the day of the reading, including days without a pass. |
| `resolution_m` | number | Optional; reported back. |

Unknown fields are rejected. Invalid input exits 2 with a message on stderr.

## Status rule

1. `detected`: a pass in the window counted water.
2. `none_detected`: no pass counted water, and at least one had 1% or more of the area outside the exclusion mask.
3. `indeterminate`: no pass in the window, or every pass had less than 1% of the area observable.

## What the counts do not say

A pass may cover only part of the area. The counts say nothing of the part outside the swath, and
passes on different days may have looked at different parts; this version has no coverage field.

## Output (stdout)

`schema_version` (`flood_water_status.v1`), `kind` (`observation`), `status`, `summary`, `source`,
`valid_time`, `measures`, `limitations`, `confidence` (always `null`: no accuracy has been measured
for this rule).

Measures: `area_km2`, `passes`, `passes_that_could_look`, `resolution_m` when given; when detected
`water_max_km2` and `water_latest_km2` (each with its `day`) and `excluded_share_at_max`; when
none detected `excluded_share_max`.
