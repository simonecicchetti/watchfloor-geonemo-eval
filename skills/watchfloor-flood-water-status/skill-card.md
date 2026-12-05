<!--
SPDX-FileCopyrightText: Copyright (c) 2026 Notamy Ltd
SPDX-License-Identifier: MIT
-->

# Flood water status skill card

- **Owner:** Watchfloor (Notamy Ltd). Not an NVIDIA skill; it follows the GeoNeMo skill layout.
- **Version / license:** 0.1.0 / MIT
- **Purpose:** Say whether radar saw flood water inside an area, keeping "saw none" apart from "could not look".
- **Dependencies:** Python 3.12, standard library only. Host-provided per-pass water counts.
- **Network / credentials:** None. The bundled script is offline and reads no secrets.
- **Outputs:** `flood_water_status.v1`: status, summary, measures with unit, method and day, limitations, valid time.
- **Risks:** A pass that covered only part of the area read as a look at all of it; A missing pass read as dry ground; a week's largest pass paired with another pass's date; water under the exclusion mask (towns, dense vegetation, radar shadow) read as absent.
- **Mitigations:** Three statuses that are never merged; a day without a pass cannot carry a water figure; each figure carries its own day; the exclusion share is reported; limitations are always returned.
- **Trust tier:** Script tests and scenario contracts only; validated with GeoNeMo's scenario checker at commit `d7d7f93`. No NVIDIA verification is claimed.

Human review is required before operational use.
