# Watchfloor on NVIDIA GeoNeMo: flood water under cloud

[Watchfloor](https://crisis.notamy.app) is a live monitor of floods, earthquakes and cyclones: one map and short dated assessments from satellite data and official sources. This repository holds what we built and measured on NVIDIA's [GeoNeMo](https://github.com/NVIDIA/GeoNeMo) toolkit in the week of its announcement, so that anyone can repeat it.

- **A flood water skill in GeoNeMo's format** (section 1): radar sees water through cloud, and the result always says which of three things happened.
- **A field evaluation of optical change analysis under cloud** (section 2), with a tested mitigation, reported upstream.

## 1. A hazard skill in GeoNeMo's format: flood water status

GeoNeMo ships no hazard skill yet. [`skills/watchfloor-flood-water-status`](skills/watchfloor-flood-water-status) is one, written to the toolkit's [skill layout](https://nvidia.github.io/GeoNeMo/): `SKILL.md`, `skill-card.md`, an offline script, scenario contracts and script tests.

It turns per-pass radar water counts over a flood area into one finding with one of three statuses that are never merged:

| Status | Meaning |
|---|---|
| `detected` | a radar pass counted water inside the area |
| `none_detected` | a pass could look and counted none |
| `indeterminate` | no pass in the window, or no pass could look: nothing is said of the water |

Run on the reading Watchfloor held on 5 Dec 2026 for GDACS flood FL 1104253 in Sumatra, Indonesia (Copernicus GFM, Sentinel-1, about 24 m): `detected`, 25.9 km² on 30 Nov, the largest of 3 passes in 7 days; latest water 5.2 km² on 1 Dec.

```
uv run skills/watchfloor-flood-water-status/scripts/assess_water.py assess \
  < skills/watchfloor-flood-water-status/references/sumatra-reading.json
uv run --with pytest pytest -q script_tests
```

Checked with the tools GeoNeMo runs on its own skills, at `d7d7f93`: the scenario checker (`skills/tests/skill_contracts.py`, `validate_document`) accepts the scenario file: 4 cases, each with hand-written reference traces and mutants, no agent run; `skills-ref validate` (valid), and SkillSpector `--no-llm` (SAFE; one low note on the licence text). It has not been loaded into a running GeoNeMo server. It is not an NVIDIA skill.

## 2. Change analysis on Sentinel-2 under cloud

![cloud counted as change](figure-cloud-as-change.png)

GeoNeMo `d7d7f93`, `skills/skills/geonemo-change-analysis/scripts/analyze_change.py`, default payload (threshold 0.2, minimum_region_pixels 9, region_limit 50, max_pixels 2000000). Scenes are public Sentinel-2 L2A COGs. Cloud and shadow come from each scene's own SCL band.

**Po plain, Italy — no event** (11.5–11.66 E, 44.7–44.9 N: the requested box runs past the east edge of tile 32TPQ; 303 km² grid). Before: `S2C_32TPQ_20261004_0_L2A` (clear).

| After | Cloud + shadow | Status | Changed km² | observable_fraction |
|---|---|---|---|---|
| `S2C_32TPQ_20261014_0_L2A` | 0% | detected | 13.7 | 0.93 |
| `S2B_32TPQ_20261009_0_L2A` | 77% | detected | 166.4 | 0.93 |
| `S2C_32TPQ_20261113_0_L2A` | 100% | detected | 166.6 | 0.93 |

`observable_fraction` is 0.93 rather than 1.0 only because the reprojected grid has empty corners; it is the same for every pair. A second clear pair as control (`S2A_32TPQ_20260926_0_L2A` → 4 Oct) gives 17.2 km².

On the 68.6 km² that SCL calls clear on 9 Oct, the run reports 41.4 km² changed; with both scenes clear (4 → 14 Oct) the same ground shows 2.9 km².

**Aceh, Indonesia — flood, November 2026.** Before: `S2C_47NLF_20261030_0_L2A`.

| After | Status | Changed km² | Changed pixels under cloud or shadow |
|---|---|---|---|
| `S2B_47NLF_20261114_0_L2A` | detected | 115.4 | 98% |
| `S2B_47NLF_20261124_0_L2A` | detected | 120.1 | 99% |

Box 97.4–97.6 E, 5.0–5.2 N. The tool coarsened the Aceh grid to honor `max_pixels` (the warning is in the JSON). Where both scenes are clear, the first pair shows 1.8 km² changed.

### What a cloud mask fixes, and what it does not

With cloud and shadow (SCL 3, 8, 9, 10) written as nodata in the staged raster and the script unchanged:

- the 100% cloud scene returns `indeterminate` (was `detected`, 166.6 km²);
- the 77% cloud scene drops from 166.4 to 42.7 km², but that is still 67% of the 63.8 km² left observable, against about 3 km² for the clear pair on the same ground.

Two checks on that remainder:

- **Normalizing both scenes over their common observable pixels** ([`patches/common-normalization.diff`](patches/common-normalization.diff)) does not help: 46.9 km².
- **Raw reflectance** on the pixels SCL calls clear on 9 Oct differs from 4 Oct by 35–45% per band (median absolute difference), against 5–10% for 14 Oct; their 98th percentile is about 7,300, against 2,300–4,500 on the clear days. All of that ground lies within 1 km of a flagged cloud. In this scattered-cumulus scene SCL leaves thin cloud and shadow unflagged.

So the mask is necessary and not sufficient: it needs a buffer or a stricter cloud product, and the result should say how much of the scene was masked.

Every output JSON is in [`results/`](results/). Reported upstream: [NVIDIA/GeoNeMo#3](https://github.com/NVIDIA/GeoNeMo/issues/3).

## Reproduce section 2

Needs `uv` and a checkout of GeoNeMo at the tested commit:

```
git clone https://github.com/NVIDIA/GeoNeMo && git -C GeoNeMo checkout d7d7f93
export GEONEMO=$PWD/GeoNeMo
PY="uv run --python 3.12 --with numpy==2.3.2 --with rasterio==1.4.3 --with pillow --with scipy python"   # run this block in bash (zsh does not split $PY)
BOX=11.5,44.7,11.7,44.9

$PY scripts/stac.py $BOX 2026-09-01 2026-12-04                       # list scenes
for d in 0926:S2A_32TPQ_20260926_0_L2A 1004:S2C_32TPQ_20261004_0_L2A 1009:S2B_32TPQ_20261009_0_L2A \
         1014:S2C_32TPQ_20261014_0_L2A 1113:S2C_32TPQ_20261113_0_L2A; do
  $PY scripts/stage.py ${d#*:} $BOX po_2026${d%%:*}.tif                # writes the tif and its _scl.npy
done

# GeoNeMo's script as shipped; run from the repository root (the tifs are staged there)
scripts/run.sh po_20261004.tif po_20261014.tif out_clear
scripts/run.sh po_20261004.tif po_20261009.tif out_cloud77
scripts/run.sh po_20261004.tif po_20261113.tif out_cloud100
$PY scripts/measure.py out_cloud100.json out_cloud100 po_20261004_scl.npy po_20261113_scl.npy

# cloud written as nodata, then the same script
$PY scripts/mask_cloud.py po_20261009.tif po_20261009_scl.npy po_20261009_masked.tif
scripts/run.sh po_20261004.tif po_20261009_masked.tif out_cloud77_masked
$PY scripts/mask_cloud.py po_20261113.tif po_20261113_scl.npy po_20261113_masked.tif
scripts/run.sh po_20261004.tif po_20261113_masked.tif out_cloud100_masked
scripts/run.sh po_20260926.tif po_20261004.tif out_control                 # the second clear pair
# the common-normalization patch: apply, rerun the out_cloud77_masked line, then undo
git -C $GEONEMO apply $PWD/patches/common-normalization.diff
scripts/run.sh po_20261004.tif po_20261009_masked.tif out_cloud77_masked_patched
git -C $GEONEMO checkout .

# the ground SCL calls clear on 9 Oct: change reported by each run, and its distance from cloud
$PY scripts/clear_ground.py po_20261009_scl.npy out_cloud77.json out_cloud77 out_cloud77_masked out_clear
$PY scripts/reflectance.py po_20261009_scl.npy po_20261004.tif po_20261009.tif po_20261014.tif
```

Aceh: box `97.4,5.0,97.6,5.2`, scenes `S2C_47NLF_20261030_0_L2A`, `S2B_47NLF_20261114_0_L2A`, `S2B_47NLF_20261124_0_L2A` (in `results/aceh_1030_1124.json` the two sources are recorded as `a` and `b`: 30 Oct and 24 Nov).

## Limits

Two sites, eight scenes. SCL misses thin cloud and shadow, as the reflectance check shows. The SCL mask is matched to the tool's grid by index scaling, not reprojection. In the Po box the tool's grid is rotated about 1.8° against the UTM tile, so the match is displaced by up to a few hundred metres toward the box edges and areas measured this way are about 7% too large (the 68.6 km² of clear ground is the 63.8 km² the masked run observes). The masked run and the reflectance check do not depend on this match. This is a measurement of one skill, not of the toolkit.

## What Watchfloor uses for floods

Radar. Sentinel-1 sees water through cloud, day and night, and each reading on Watchfloor says one of three things: water seen, looked and none seen, or no pass yet.
