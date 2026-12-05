# Fall 2026 work: 1916 Boston City Directory

This folder holds all of the Fall 2026 BU Spark! work for the Boston Public
Library and the Leventhal Map & Education Center. It converts the general
(residential) listings of the two 1916 Boston City Directory volumes into
structured, traceable records, then explores and geocodes them.

- Project overview, environment setup and reproduction steps: [root README](../README.md).
- Dataset card and the 20-column data dictionary: [DATASETDOC-fa26.md](../dataset-documentation/DATASETDOC-fa26.md).
- Detailed write-up: [Detailed Documentation](https://docs.google.com/document/d/1t6ciTxijsKGlA6t8NdoK4BJqlOQYpFw3hU8ZGy0KoRM/edit?tab=t.0) (Google Doc).

## What the team did

- **Model benchmarking and selection.** Five OCR engines were compared:
  Tesseract, dots.mocr, EasyOCR, PaddleOCR and Qwen3-VL-2B. The Internet Archive
  (IA) text was used as a baseline. The test sample was printed pages 161–167
  (1,573 shared detected lines), scored against 1,369 hand-transcribed
  ground-truth rows with CER/WER, error diagnostics and bootstrap comparisons.
  Tesseract (CER 7.01%) was selected for production. IA's existing text scored
  31.44%.
- **Production OCR.** 1,937 selected physical scans were processed in 20
  batches: 14 for Volume 1 and 6 for Volume 2. Native TXT/TSV/hOCR output,
  per-batch line tables, image URLs and checksums were kept. Capture-time layout
  and integrity checks set aside pages where the two text columns ran together.
- **Normalization and field parsing.** Accepted and quarantined line tables were
  processed separately into a 20-column schema (UTF-8 with BOM). The steps carry
  surnames down from ditto marks, join continuation lines, expand abbreviations,
  clean symbols, and parse fields: surname, given name, occupation,
  employer/affiliation, work address, home address and residence marker.
- **Provenance.** Every published row keeps the IDs and raw text of its source
  OCR lines (`source_lines`, `raw_lines`), the operations applied (`operations`)
  and review flags (`review_flags`, `review_fragment`), so it can be traced back
  to the scan.
- **Exploratory analysis.** Raw occupations were mapped to categories with a
  taxonomy. The resulting figures answer the four base questions: occupations,
  spatial clustering, house vs. boarding, and living outside Boston.
- **Geocoding.** Home and work addresses were matched with the US Census batch
  geocoder (two passes), reconciled, and then supplemented with Boston's Street
  Address Management (SAM) data. The outputs are CSV, GeoJSON and maps.

## Stages, in order

| # | Stage | Folder | Main entry point | Key output |
| --- | --- | --- | --- | --- |
| 1 | IA source acquisition | [data_acquisition/](data_acquisition/README.md) | Katherine's `api_data_extraction_pipeline.ipynb` (historical) | IA text baseline and source provenance. The OCR runner downloads production scans itself. |
| 2 | Model comparison and evaluation | [model_comparison/](model_comparison/README.md) | Katherine's `accuracy_measure_pipeline.ipynb` | CER/WER of five engines plus the IA baseline against [manual GT](data/ground_truth/ground_truth_161_167.csv) |
| 3 | Production OCR | [ocr/](ocr/README.md) | `run_ocr.py` | Native captures and accepted/quarantined line tables (outside Git) |
| 4 | Normalization | [normalization/](normalization/README.md) | `build_normalization.py` | 20-column record CSVs, one per batch |
| 5 | Published results | [results/](results/README.md) | — | 20 main + 20 quarantine CSVs |
| 6 | Exploratory analysis | [visualizations/](visualizations/eda_visualizations.ipynb) | `eda_visualizations.ipynb` | Figures saved to `results/*.png` |
| 7 | Geocoding, Volume 1 | [geocoding_vol1/](geocoding_vol1/README.md) | five scripts, run in order | [`geocoding_output/vol1_sam/`](geocoding_output/vol1_sam/) |
| 8 | Geocoding, Volume 2 | [geocoding/](geocoding/README.md) | five scripts, run in order | [`geocoding_output/vol2_sam/`](geocoding_output/vol2_sam/) |

`geocoding/` covers Volume 2 only. `geocoding_vol1/` is the same workflow adapted
for Volume 1.

## Results

| | Volume 1 (A–O) | Volume 2 (O–Z) |
| --- | ---: | ---: |
| Selected physical scans / batches | 1,371 / 14 | 566 / 6 |
| Normalized main rows | 289,150 | 117,754 |
| Normalized quarantine rows | 4,690 | 2,348 |
| Geocoded address entries (home / work) | 160,732 (98,419 / 62,313) | 64,022 (37,214 / 26,808) |
| Of which recovered with Boston SAM | 19,838 | 7,970 |
| Share of non-empty address fields geocoded | 49.23% | 47.53% |

Row counts exclude headers. Header-only quarantine files are kept on purpose.
Rows are normalized record candidates, not verified people or census counts.
Geocodes are matches against present-day addresses and have not been
historically verified.

## Data formats at each stage

These tables come from different stages and cannot be swapped for one another:

| Table | Columns | Where |
| --- | ---: | --- |
| OCR comparison (five engines on the same lines) | 6 | `model_comparison/results/lines.csv` |
| Production OCR line tables (one engine, per batch) | 23 | `ocr/results/<assignment>/batches/<batch>/lines.csv`, outside Git |
| Published normalized records | 20 | `results/normalized/`, `results/normalized_quarantined/` |
| Geocoded records | 20 + geocoding columns | `geocoding_output/vol*_sam/vol*_geocoded_final.csv` |
| Geocoded points | GeoJSON | `geocoding_output/vol*_sam/addresses_final.geojson` |

## Sources and scope

- **Volume 1 (A–O):** IA item [`bostonmassachuse1916112samp`](https://archive.org/details/bostonmassachuse1916112samp).
  1,371 selected scans: 1,370 primary scans plus supplementary printed p. 160.
  Advertisement leaves 781/782 are excluded, and the printed-label gap 775–778
  is recorded.
- **Volume 2 (O–Z):** IA item [`bostonmassachuse19162112samp`](https://archive.org/details/bostonmassachuse19162112samp).
  566 selected scans, leaves 7–572 (printed pages 1535–2144). Leaf 571 is a
  single scan labelled 2099–2143. The supplementary notices at the bottom of
  p. 2144 are kept. The separate Boston Business Directory, starting at leaf
  573 / p. 2145, is excluded.
- **Identifiers:** `leaf_num` (physical scan), `bookreader_index` and
  `printed_page` are different numbers. Use `(volume_id, leaf_num)` to identify
  a scan, and keep composite page labels as strings.
- **Reference data:** [`data/ground_truth/`](data/ground_truth/) holds the
  hand-transcribed evaluation sample and the original team workbooks
  (`source/`). Similar file names there do not mean the contents are duplicates.
  `abbrevs.csv` is a reference list; the normalizer has its own embedded
  abbreviation mapping.

## OCR production profile

The pinned profile is Tesseract 5.3.4 with English `tessdata_best`, OEM 1,
PSM 3, grayscale, 2× Lanczos upscaling, a 10 px white border and one CPU worker.
The checked-in [manifests](ocr/manifests/) and [plans](ocr/plans/) fix the exact
1,937 scans, batch splits, image URLs and checksums. Setup, commands and
resource recommendations are in the
[root README](../README.md#environment-setup).

## What is not in Git

Full scan images, native TXT/TSV/hOCR output, the 23-column line tables, model
weights, checkpoints and logs are too large for Git. They can be regenerated
with the OCR runner, which downloads the public scans itself. See
[Data availability](../README.md#data-availability).

## Provenance

The 40 published CSVs are byte-for-byte the files produced at their original
commits: Volume 1 at `dev` commit
[`db30d52`](https://github.com/BU-Spark/ds-bpl-city-directories/commit/db30d52216fae934e236f6cdc94cf8ab923fd31c)
(PR #17) and Volume 2 at
[`f0c88a1`](https://github.com/BU-Spark/ds-bpl-city-directories/commit/f0c88a12d5dae8dd30096bb0274d137c5de5de83).
Future changes to the schema or the normalizer should record the code and input
versions, and keep `source_lines` and the quarantine outputs, so rows stay
traceable to the original runs.

Earlier validation and exploratory material is linked from the
[root README](../README.md#historical-and-exploratory-work).
