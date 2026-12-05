#!/bin/bash
# run.sh <before.tif> <after.tif> <outdir>   — GeoNeMo's analyze_change.py as shipped (tested at d7d7f93), default payload
SCR="${GEONEMO:?set GEONEMO to your GeoNeMo checkout}/skills/skills/geonemo-change-analysis/scripts/analyze_change.py"
rm -rf $3; mkdir -p $3
printf '{"before":{"collection":"s2","record_id":"%s","asset_id":"fc","media_contract_version":"2.0","media_type":"image/tiff","media_role":"manifest","georeferencing_method":"affine_crs","file":"%s"},"after":{"collection":"s2","record_id":"%s","asset_id":"fc","media_contract_version":"2.0","media_type":"image/tiff","media_role":"manifest","georeferencing_method":"affine_crs","file":"%s"},"threshold":0.2,"minimum_region_pixels":9,"region_limit":50,"max_pixels":2000000}' $1 $1 $2 $2 \
 | uv run -q --python 3.12 --with numpy==2.3.2 --with pillow --with rasterio==1.4.3 --with affine python -I $SCR analyze --staging-dir $PWD --output-dir $3 > $3.json 2> $3.err; echo "exit $?"
