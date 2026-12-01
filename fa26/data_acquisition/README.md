# Internet Archive sources and acquisition

All scanned pages and the original IA OCR baseline come from these two items:

| Volume | IA item | Production scan scope |
| --- | --- | --- |
| Volume 1 (A–O) | [bostonmassachuse1916112samp](https://archive.org/details/bostonmassachuse1916112samp) | 1,371 selected leaves, defined by the manifest |
| Volume 2 (O–Z) | [bostonmassachuse19162112samp](https://archive.org/details/bostonmassachuse19162112samp) | Leaves 7–572, 566 physical scans |

## Katherine's original API notebook

[`api_data_extraction_pipeline.ipynb`](api_data_extraction_pipeline.ipynb) is
retained byte-for-byte from `dev` commit `db30d52`, where it lived in
`fa26/scripts/`. It records the early Volume-1 acquisition workflow:

1. Read `https://archive.org/metadata/{identifier}` to list attached files.
2. Download IA's existing `{identifier}_djvu.txt` through `/download/`.
3. Trim the text using a recorded line offset and remove blank/whitespace lines
   to form the early `raw_line` table.
4. Download `{identifier}_jp2.zip`, the scanned page archive.

It uses `requests` and pandas. The notebook preserves its original paths,
hard-coded trim offset, comments and saved outputs; inspect those before
re-running it in a new layout. Its output path spelling differs from the later
tracked baseline filename. The retained
[`A-O_raw_lines.csv`](../model_comparison/baseline/A-O_raw_lines.csv) is the
exact committed IA baseline from `db30d52`, not a regenerated notebook output.
The evaluator reads its first 5,476 rows. This baseline remains separate from
the five OCR engines' outputs and the production release.

The earlier `api_look.ipynb` version remains available in
[`yanlun` history](https://github.com/BU-Spark/ds-bpl-city-directories/blob/856ac86c21cc5cedf0ad7e1b670bac8da5ab92f7/fa26/scripts/api_look.ipynb).
Its trim offset and paths differ; this directory retains the later shared
`dev` notebook rather than combining the two historical versions.

## Five-model comparison images

The seven JPEGs in [`model_comparison/source/`](../model_comparison/source/)
cover Volume-1 printed pages 161–167. `index.json` records their original IA
page links, exact IIIF image URLs, leaf numbers, dimensions, hashes and shared
line geometry. The five engines recognize these images; Katherine's
[evaluation notebook](../model_comparison/accuracy_measure_pipeline.ipynb)
compares their text and IA's existing text against hand-transcribed GT.

## Production acquisition for both volumes

Production starts from the checked-in
[`ocr/manifests/`](../ocr/manifests/) and [`ocr/config/`](../ocr/config/), not the
trimmed IA text. Each manifest records the metadata/scandata/page-number source
URLs and hashes, selected physical leaves, exact JP2 members and image URLs.

[`ocr/src/bpl_ocr/source.py`](../ocr/src/bpl_ocr/source.py) downloads full-page
JPEG renderings of those JP2 scans through IA IIIF. The configured fallback
uses IA BookReader with the exact archive member. The downloader validates
dimensions and cached-image checksums, and writes per-page acquisition receipts
with the actual retrieval method, URLs and SHA-256. Source metadata audits and
snapshots remain in the historical
[`yanlun` manifests](https://github.com/BU-Spark/ds-bpl-city-directories/tree/856ac86c21cc5cedf0ad7e1b670bac8da5ab92f7/fa26/manifests).

The [production runner](../ocr/README.md) applies the selected Tesseract profile
to those images, writes native TXT/TSV/HOCR and batch line CSVs, then
[normalization](../normalization/README.md) produces the
[published two-volume CSVs](../results/README.md). Full scans, native runs and
receipts remain runtime data outside Git. The small seven-page comparison
sample is tracked for method provenance.

## Human-supplied data

[`data/ground_truth/`](../data/ground_truth/) contains team transcriptions and
reference material, with original workbooks in `source/`. Those are evaluation
inputs created by the team from scans, separate from both IA OCR and automated
Tesseract results.
