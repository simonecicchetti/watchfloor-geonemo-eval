---
name: watchfloor-flood-water-status
description: State whether satellite radar saw flood water inside an area, as one of three statuses (detected, none_detected, indeterminate), from per-pass water counts the host already holds. Use when a user asks whether a flood area is under water, how much water was seen and on which day, or whether "no water" can be said. Do not use for optical change detection, for damage or people affected, for forecasting, or when no per-pass counts exist.
metadata:
  author: Watchfloor (Notamy Ltd)
---

<!--
SPDX-FileCopyrightText: Copyright (c) 2026 Notamy Ltd
SPDX-License-Identifier: MIT
-->

# Flood water status from radar passes

A flood map answers three different questions, and they must not be mixed:

| Status | Meaning |
|---|---|
| `detected` | A radar pass counted water inside the area. |
| `none_detected` | A pass could look at the area and counted none. |
| `indeterminate` | No pass in the window, or no pass could look. Nothing is said of the water. |

"No pass" is never "no water".

## Workflow

1. Confirm the request is about water seen inside a named area over a stated window. Route
   optical before/after comparison to `geonemo-change-analysis`.
2. Assemble the per-day reading from sources read exactly: for each day of the window, whether a
   radar pass covered the area, and for a pass the water counted (km²) and the share of the area
   under the product's exclusion mask. A day with no pass carries no water figure. Never fill a
   missing day with zero.
3. Run `scripts/assess_water.py assess` with the reading on stdin. Read the
   [input and output contract](references/contract.md) first.
4. Report the status with its summary, the largest pass **with that pass's own day**, the number
   of passes, and every limitation the script returns. Keep `indeterminate` as it is: do not
   reword it as "no flooding observed".
5. To preserve the result, pass it to the host's publishing capability as the basis of an
   `observation`. The host adds the subject and geometry and maps `valid_time` (a from/to range
   here) to its own form; this mapping has not been tested against a GeoNeMo server.

See the [worked example](references/examples.md): a real reading over a
November–December 2026 flood area in Sumatra, Indonesia.

## Safety boundary

The script is offline, reads one JSON object and writes one. It opens no file, takes no URL and
no credential. The host owns catalog access, the area geometry and any publication. The result
describes water a radar could see on open ground; it does not establish depth, damage, cause or
people affected. Human review is required before operational use.
