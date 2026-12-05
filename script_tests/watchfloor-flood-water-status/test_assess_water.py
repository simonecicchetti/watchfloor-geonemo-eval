# SPDX-FileCopyrightText: Copyright (c) 2026 Notamy Ltd
# SPDX-License-Identifier: MIT
"""Synthetic inputs only. Run from the repository root: uv run --with pytest pytest -q script_tests"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/watchfloor-flood-water-status/scripts/assess_water.py"


def run(payload):
    raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    done = subprocess.run([sys.executable, str(SCRIPT), "assess"], input=raw, capture_output=True)
    return done.returncode, (json.loads(done.stdout) if done.returncode == 0 else None), done.stderr.decode()


def reading(days, **extra):
    return {"source": "test radar", "area_km2": 100, "days": days, **extra}


def wet(day, km2, excluded=0.1):
    return {"day": day, "pass": True, "water_km2": km2, "excluded_share": excluded}


def none(day):
    return {"day": day, "pass": False}


def test_the_largest_pass_carries_its_own_day_not_the_latest():
    code, out, _ = run(reading([wet("2026-12-01", 3), wet("2026-12-02", 9), wet("2026-12-03", 1), none("2026-12-04")]))
    assert code == 0 and out["status"] == "detected"
    assert (out["measures"]["water_max_km2"]["value"], out["measures"]["water_max_km2"]["day"]) == (9, "2026-12-02")
    assert (out["measures"]["water_latest_km2"]["value"], out["measures"]["water_latest_km2"]["day"]) == (1, "2026-12-03")


def test_a_pass_that_saw_nothing_is_none_detected():
    code, out, _ = run(reading([none("2026-12-01"), wet("2026-12-02", 0), none("2026-12-03")]))
    assert out["status"] == "none_detected" and out["measures"]["passes"]["value"] == 1
    assert "water_max_km2" not in out["measures"]


def test_no_pass_is_indeterminate_and_never_no_water():
    code, out, _ = run(reading([none("2026-12-01"), none("2026-12-02")]))
    assert out["status"] == "indeterminate" and out["measures"]["passes"]["value"] == 0
    assert "This is not a finding of no water." in out["limitations"]


def test_water_before_the_window_does_not_count():
    days = [wet("2026-11-01", 50)] + [none(f"2026-12-{d:02d}") for d in range(1, 8)]
    code, out, _ = run(reading(days))
    assert out["status"] == "indeterminate" and out["valid_time"]["from"] == "2026-12-01"


def test_a_pass_fully_under_the_exclusion_mask_could_not_look():
    code, out, _ = run(reading([wet("2026-12-01", 0, excluded=0.995)]))
    assert out["status"] == "indeterminate"
    assert out["measures"]["passes"]["value"] == 1 and out["measures"]["passes_that_could_look"]["value"] == 0


def test_every_status_states_limitations_and_no_confidence():
    for days in ([wet("2026-12-01", 2)], [wet("2026-12-01", 0)], [none("2026-12-01")]):
        _, out, _ = run(reading(days))
        assert out["limitations"] and out["confidence"] is None and out["schema_version"] == "flood_water_status.v1"


def test_days_in_any_order_give_the_same_result():
    days = [wet("2026-12-01", 3), wet("2026-12-02", 9), none("2026-12-03")]
    assert run(reading(days))[1] == run(reading(days[::-1]))[1]


def test_invalid_input_is_refused_with_exit_2():
    bad = [
        b"not json",
        reading([{"day": "2026-12-01", "pass": False, "water_km2": 0}]),      # no pass carries no figure
        reading([{"day": "2026-12-01", "pass": True, "water_km2": 1}]),       # a pass needs its exclusion share
        reading([wet("2026-12-01", 1), wet("2026-12-01", 2)]),                # repeated day
        reading([wet("2026-12-01", 101)]),                                    # more water than area
        reading([wet("2026-12-01", 1)], url="https://example.org"),           # unknown field
        reading([]),
        reading([wet("yesterday", 1)]),
    ]
    for payload in bad:
        code, out, err = run(payload)
        assert code == 2 and out is None and err.startswith("invalid input:")


def test_water_counted_is_seen_even_under_a_wide_exclusion_mask():
    code, out, _ = run(reading([wet("2026-12-01", 0.4, excluded=0.995), wet("2026-12-02", 0)]))
    assert out["status"] == "detected" and out["measures"]["water_max_km2"]["day"] == "2026-12-01"


def test_the_window_starts_where_it_starts_even_when_only_pass_days_are_listed():
    code, out, _ = run(reading([wet("2026-12-05", 2)]))
    assert out["valid_time"] == {"from": "2026-11-29", "to": "2026-12-05"}
