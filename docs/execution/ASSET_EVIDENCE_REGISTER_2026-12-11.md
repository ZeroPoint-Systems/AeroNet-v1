# Asset and evidence register

**Date:** 11 December 2026
**Scope:** Research artefacts under `outputs/` and `experiments/`, excluding Python bytecode caches
**Status:** Register generated; source and run claims remain subject to their recorded verification level.

`ASSET_EVIDENCE_REGISTER.csv` indexes each in-scope file with its byte length,
SHA-256, working-tree status, latest available source commit and branch,
run identifier, nearest manifest, recorded run revision, evidence level,
configuration reference and sidecar-checksum status. It deliberately records
uncommitted files as such. A file hash establishes byte identity only; it does
not validate the experiment, simulation fidelity or scientific claim.

Regenerate from the repository root with:

```sh
python3 scripts/build_asset_evidence_register.py
```

## Inspection findings

- The current register indexes 1,266 files (Python bytecode caches are excluded). It includes raw outputs,
  run logs, configurations, manifests, models, figures and videos. The current
  generated CSV is the authoritative row level catalogue.
- The RMIT Bundoora scene source is an OpenStreetMap extract. Its world manifest
  records EPSG:4326 to EPSG:7855, 37 extruded footprints, 934 road/path visual
  segments, 24 assumed building heights, a flat plane and no DEM. No satellite
  raster, orthophoto, DEM or DSM was present under the indexed outputs.
- Existing camera recordings, extracted frames and analysis figures are
  preserved as recorded simulation outputs. They are not screenshots of every
  engineering step, and the fixed camera in the documented run is not a
  geographic overview of the full campus.
- Historical run manifests identify a mix of source revisions and external
  source snapshots. Empty or absent source-revision fields remain empty in the
  catalogue; the register does not infer a run's source from a similarly named
  file elsewhere in the tree.

## Geospatial imagery source assessment

The Victorian Government describes Vicmap Aerial as a statewide mosaic of
satellite and aerial imagery and supports WMS/WMTS integration. Its current
licensing page states a subscription is required and offers a one-month
evaluation licence on request. No licence or evaluation grant is recorded in
this repository, so no Vicmap imagery has been copied into the project.
Copernicus Sentinel-2 is a legitimate open satellite source; its four visible
and near-infrared bands have 10 m sampling, which can provide campus-scale
context but cannot resolve individual campus buildings in a convincing close
view. Both sources require a dated acquisition record, product identifier,
coverage, CRS, processing steps and attribution before use in a rendered
environment.

## Execution limits for this record

At the time of this inspection, `cmake`, `colcon`, `gz`, `ros2`, and local
screenshot capture utilities were unavailable on `PATH`; NumPy, SciPy,
Matplotlib, pytest and Pillow were also unavailable to the active Python 3.14
environment. This record therefore adds no new build, simulation, figure or
screen-capture claims. Stored run evidence is catalogued without regeneration.

ASJ
