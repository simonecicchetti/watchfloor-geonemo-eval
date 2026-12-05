#!/usr/bin/env -S uv run --script
# SPDX-FileCopyrightText: Copyright (c) 2026 Notamy Ltd
# SPDX-License-Identifier: MIT

# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Turn per-pass radar water counts over a flood area into one finding with one of three statuses.

    detected        at least one pass in the window counted water (the window ends on the latest day given)
    none_detected   at least one pass could look, and none counted water
    indeterminate   no pass in the window, or no pass could look at 1% of the area

"No pass" is never "no water". Offline, standard library only: reads one JSON object on stdin,
writes one JSON object on stdout. Exit 0 on a result, 2 on invalid input.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
from typing import Any

MAX_INPUT_BYTES = 1024 * 1024
MAX_DAYS = 366
MINIMUM_OBSERVABLE_SHARE = 0.01
SCHEMA = "flood_water_status.v1"


class InputError(ValueError):
    pass


def strict_keys(value: dict[str, Any], allowed: set[str], required: set[str], label: str) -> None:
    unknown, missing = set(value) - allowed, required - set(value)
    if unknown:
        raise InputError(f"{label} has unknown fields: {sorted(unknown)}")
    if missing:
        raise InputError(f"{label} is missing fields: {sorted(missing)}")


def number(value: Any, label: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{label} must be a finite number")
    if not low <= value <= high:
        raise InputError(f"{label} must be between {low} and {high}")
    return float(value)


def read_input(raw: bytes) -> dict[str, Any]:
    if len(raw) > MAX_INPUT_BYTES:
        raise InputError("input exceeds the 1 MiB safety limit")
    try:
        payload = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InputError("stdin must contain one JSON object") from exc
    if not isinstance(payload, dict):
        raise InputError("input must be a JSON object")
    strict_keys(payload, {"area_km2", "resolution_m", "window_days", "source", "days"},
                {"area_km2", "source", "days"}, "input")
    source = payload["source"]
    if not isinstance(source, str) or not source.strip() or len(source) > 256:
        raise InputError("source must name the product the counts come from")
    days_in = payload["days"]
    if not isinstance(days_in, list) or not days_in or len(days_in) > MAX_DAYS:
        raise InputError(f"days must be a list of 1 to {MAX_DAYS} entries")
    area = number(payload["area_km2"], "area_km2", 1e-6, 1e9)
    days, seen = [], set()
    for index, row in enumerate(days_in):
        label = f"days[{index}]"
        if not isinstance(row, dict):
            raise InputError(f"{label} must be an object")
        strict_keys(row, {"day", "pass", "water_km2", "excluded_share"}, {"day", "pass"}, label)
        try:
            day = datetime.date.fromisoformat(row["day"]).isoformat()
        except (TypeError, ValueError) as exc:
            raise InputError(f"{label}.day must be an ISO date") from exc
        if day in seen:
            raise InputError(f"{label}.day is repeated")
        seen.add(day)
        if not isinstance(row["pass"], bool):
            raise InputError(f"{label}.pass must be true or false")
        if row["pass"]:
            strict_keys(row, {"day", "pass", "water_km2", "excluded_share"},
                        {"day", "pass", "water_km2", "excluded_share"}, label)
            water = number(row["water_km2"], f"{label}.water_km2", 0, area)
            excluded = number(row["excluded_share"], f"{label}.excluded_share", 0, 1)
        elif "water_km2" in row or "excluded_share" in row:
            raise InputError(f"{label}: a day with no pass carries no water figure")
        else:
            water = excluded = None
        days.append({"day": day, "pass": row["pass"], "water_km2": water, "excluded_share": excluded})
    days.sort(key=lambda row: row["day"])
    window = payload.get("window_days", 7)
    if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= MAX_DAYS:
        raise InputError(f"window_days must be an integer between 1 and {MAX_DAYS}")
    result = {"area_km2": area, "source": source.strip(), "days": days, "window_days": window}
    if "resolution_m" in payload:
        result["resolution_m"] = number(payload["resolution_m"], "resolution_m", 0.1, 100_000)
    return result


def assess(payload: dict[str, Any]) -> dict[str, Any]:
    last = datetime.date.fromisoformat(payload["days"][-1]["day"])
    first = last - datetime.timedelta(days=payload["window_days"] - 1)
    window = [row for row in payload["days"] if row["day"] >= first.isoformat()]
    passes = [row for row in window if row["pass"]]
    could_look = [row for row in passes if 1 - row["excluded_share"] >= MINIMUM_OBSERVABLE_SHARE]
    wet = [row for row in passes if row["water_km2"] > 0]   # water that was counted was seen
    measures: dict[str, Any] = {
        "area_km2": {"value": payload["area_km2"], "unit": "km2", "method": "the area the water is counted in"},
        "passes": {"value": len(passes), "unit": "passes",
                   "method": f"days with a radar pass in the last {payload['window_days']} days: a lower bound"},
        "passes_that_could_look": {"value": len(could_look), "unit": "passes",
                                   "method": "passes with at least 1% of the area outside the exclusion mask"},
    }
    if "resolution_m" in payload:
        measures["resolution_m"] = {"value": payload["resolution_m"], "unit": "m", "method": "the pixel the water is counted on"}
    limitations = [
        "Radar sees water on open ground only: towns, dense vegetation and radar shadow are excluded.",
        "The passes are a lower bound: a day without a recorded pass is not a day without water.",
    ]
    if wet:
        status = "detected"
        top = max(wet, key=lambda row: (row["water_km2"], row["day"]))
        latest = wet[-1]
        measures["water_max_km2"] = {"value": top["water_km2"], "unit": "km2", "day": top["day"],
                                     "method": "largest single pass in the window, with that pass's own day"}
        measures["water_latest_km2"] = {"value": latest["water_km2"], "unit": "km2", "day": latest["day"],
                                        "method": "latest pass in the window that counted water"}
        measures["excluded_share_at_max"] = {"value": top["excluded_share"], "unit": "share",
                                             "method": "exclusion mask inside the area on the largest pass"}
        summary = f"{top['water_km2']:g} km2 of water on {top['day']}, the largest of {len(passes)} pass(es)"
        limitations.append("The window's figure is its largest single pass, not a sum of passes.")
    elif could_look:
        status = "none_detected"
        summary = f"No water on {len(could_look)} radar pass(es), the last on {could_look[-1]['day']}"
        widest = max(row["excluded_share"] for row in could_look)
        measures["excluded_share_max"] = {"value": widest, "unit": "share", "method": "widest exclusion mask among the passes"}
    else:
        status = "indeterminate"
        summary = (f"No radar pass over the area in {payload['window_days']} days: nothing is said of the water"
                   if not passes else
                   f"{len(passes)} radar pass(es), none able to look at 1% of the area: nothing is said of the water")
        limitations.append("This is not a finding of no water.")
    return {
        "schema_version": SCHEMA, "kind": "observation", "status": status, "summary": summary,
        "source": {"name": payload["source"], "method": "flood pixels inside the area, counted per radar pass"},
        "valid_time": {"from": first.isoformat(), "to": last.isoformat()},
        "measures": measures, "limitations": limitations, "confidence": None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_subparsers(dest="command", required=True).add_parser("assess")
    parser.parse_args(argv)
    try:
        result = assess(read_input(sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)))
    except InputError as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
