# Published normalized OCR results

Both 1916 general-directory volumes use the same 20-column schema, UTF-8 with
BOM, and one main/quarantine pair per production batch.

| Volume | Planned physical scans | Batches | Main rows | Quarantine rows |
| --- | ---: | ---: | ---: | ---: |
| Volume 1 (A–O) | 1,371 | 14 | 289,150 | 4,690 |
| Volume 2 (O–Z) | 566 | 6 | 117,754 | 2,348 |

Counts exclude CSV headers. Rows are normalized record candidates, not verified
people. Normalization can join source lines and omit non-record lines, so row
counts and represented pages are not a capture-coverage report.

## Files

- `normalized/vol1-001.csv`–`vol1-014.csv`: Volume-1 main output.
- `normalized/vol2-001.csv`–`vol2-006.csv`: Volume-2 main output.
- `normalized_quarantined/`: the same 20 batch filenames, kept separately for review. Header-only files explicitly represent zero retained records.

Preserve audit columns, batch names, composite printed-page labels, and the
`(volume_id, leaf_num)` page key. `Page` is a printed label, not a scan index.

## Provenance

The source images come from the two official Internet Archive items. The
[acquisition explanation](../data_acquisition/README.md) links Katherine's
original API notebook, the page manifests and the production image downloader.
These published records are normalized from the team's new Tesseract captures;
IA's existing OCR text is retained separately as an evaluation baseline.

This cleanup preserves every published CSV byte-for-byte:

- Volume 1: [dev commit `db30d52`, PR #17](https://github.com/BU-Spark/ds-bpl-city-directories/commit/db30d52216fae934e236f6cdc94cf8ab923fd31c).
- Volume 2: [`1916-ocr-dev` commit `f0c88a1`](https://github.com/BU-Spark/ds-bpl-city-directories/commit/f0c88a12d5dae8dd30096bb0274d137c5de5de83).
- [Normalization script](../normalization/build_normalization.py): originally `fa26/scripts/build_normalization.py` in `db30d52`.

Source-line audit fields connect records to native batch tables. Full native
TXT/TSV/HOCR, images, attempts, checkpoints and logs are not committed. Retain
complete original capture directories with their checksums and record their
team-accessible storage location in the handoff; a shared data delivery location
has not yet been documented in this repository. Existing checkpoints pin their
original work directory and cannot be relocated by simply renaming folders.

See [normalization usage](../normalization/README.md) for input paths and
commands, and the [data dictionary](../../dataset-documentation/DATASETDOC-fa26.md)
for all 20 fields. Volume-2 p2144 includes supplementary notices captured with
the page. Parsed fields, inferred joins/surnames and unresolved layout problems
need review.

Geocoded versions of the main records are separate files in
[`../geocoding_output/`](../geocoding_output/): one CSV, GeoJSON and set of maps
per volume. They are described in the
[dataset documentation](../../dataset-documentation/DATASETDOC-fa26.md#geocoded-outputs).
The `*.png` figures in this folder are produced by the
[EDA notebook](../visualizations/eda_visualizations.ipynb).
