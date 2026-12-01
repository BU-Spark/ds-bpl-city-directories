# Fall 2026 dataset documentation

## Project information

- **Project:** Boston Public Library · 1916 Boston City Directory OCR.
- **Repository:** [BU-Spark/ds-bpl-city-directories](https://github.com/BU-Spark/ds-bpl-city-directories), shared integration branch `dev`.
- **Clients:** Boston Public Library and Leventhal Map & Education Center.
- **Client contacts:** Eben English and Garrett Dash Nelson.
- **Class:** DS701, Fall 2026.
- **Project Drive listed by the team:** [shared folder](https://drive.google.com/drive/folders/1lupe8jc-6P4AzP2e0z5tHROopPPMQVj9). A completed raw-capture delivery location is not yet documented in this repository.

The current deliverable is normalized CSV data from selected general-directory
pages in the two 1916 volumes. Historical mapping and geocoding are broader
project goals; this release does not include coordinates or GeoJSON.

## Sources and scope

| Volume | Internet Archive item | Selected physical scans | Production batches |
| --- | --- | ---: | ---: |
| Volume 1 (A–O) | [bostonmassachuse1916112samp](https://archive.org/details/bostonmassachuse1916112samp) | 1,371 | 14 |
| Volume 2 (O–Z) | [bostonmassachuse19162112samp](https://archive.org/details/bostonmassachuse19162112samp) | 566 | 6 |

The [acquisition documentation](../fa26/data_acquisition/README.md) retains
Katherine's original API notebook and distinguishes the IA text baseline from
the scan images used for new Tesseract recognition.

The selected scope is 1,937 physical scans, defined by the checked-in
[manifests](../fa26/ocr/manifests/) and [plans](../fa26/ocr/plans/). It is not all
pages in either IA item. Volume 1 includes 1,370 primary scans and supplementary
printed p160; ad leaves 781/782 are excluded. Its printed-label gap 775–778 is
recorded in the source metadata. Volume 2 selects leaves 7–572, printed labels
1535–2144. Leaf 571 is one scan labelled 2099–2143. The separate Boston Business
Directory starts at leaf 573 / p2145 and is excluded. The bottom of p2144 contains
supplementary notices retained in the capture.

A physical leaf, BookReader index and printed page label are separate
identifiers. Use `(volume_id, leaf_num)` across volumes and preserve composite
labels as strings.

## Motivation and composition

The workflow makes historical directory text available as tabular data with
source-line provenance. The original material contains residents, firms,
occupations, addresses, cross-references and notices. Its shorthand, ditto marks,
layout and OCR errors make automated entry reconstruction uncertain.

The [published release](../fa26/results/README.md) has 40 CSV files: 20 main
batch outputs and 20 corresponding quarantine outputs. Volume 1 has 289,150
main rows and 4,690 quarantine rows; Volume 2 has 117,754 and 2,348 respectively.
Counts exclude headers. Header-only quarantine files are kept explicitly.
Rows are normalized record candidates, not verified individual people.
Normalization may merge lines and omit non-record categories; CSV page counts
therefore do not replace the original capture coverage/attempt records.

The [ground-truth CSV](../fa26/data/ground_truth/ground_truth_161_167.csv) is a
separate hand-transcribed evaluation sample, not the full dataset. Original
team workbooks are retained under
[`ground_truth/source/`](../fa26/data/ground_truth/source/). Similar filenames
are not treated as proof of duplicate content. `abbrevs.csv` is reference
material; the normalizer embeds its own abbreviation mapping.

## Published data dictionary

The exact 20 column names below apply to both main and quarantine CSVs. Files
are UTF-8 with BOM; CSV values are strings, with integer-like identifiers where
present. Empty fields may reflect missing print content or parser uncertainty.

| Column | Meaning |
| --- | --- |
| `volume_id` | Volume identifier, e.g. `boston-1916-vol2-oz` |
| `page_id` | Page identity carried from the native capture |
| `leaf_num` | Physical scan leaf number within the volume |
| `bookreader_index` | Source BookReader index, distinct from printed labels |
| `printed_page` | Printed page label, including composite labels |
| `Year` | Publication year inferred from the volume identifier |
| `Page` | Printed page label for downstream tabular use |
| `Surname` | Automatically parsed or contextually expanded surname/firm text |
| `Given name` | Automatically parsed given names or initials |
| `Occupation` | Parsed occupation text with abbreviation expansion |
| `Employer / affiliation` | Parsed employer or affiliation text |
| `Work address` | Parsed work address text |
| `Home address` | Parsed residence address text |
| `Residence marker` | Expanded housing marker, e.g. `house`, `boards`, `resides` |
| `Transcription` | Automatically normalized and expanded record text |
| `source_lines` | JSON array of contributing native line IDs |
| `raw_lines` | JSON array of corresponding raw OCR strings |
| `operations` | JSON array of normalization operations |
| `review_flags` | Pipe-delimited reasons for review |
| `review_fragment` | Detached or uncertain fragment retained for review |

The six-column five-model comparison table and 23-column native OCR line tables
are earlier pipeline stages with different schemas. They are not substitutes
for these 20-column published files. No geocoding or probability/confidence
column is included in the published schema.

## Collection and evaluation

The team compared Tesseract, dots.mocr, EasyOCR, PaddleOCR and Qwen3-VL-2B on
printed pages 161–167, retaining 1,573 shared detected lines and original model
responses. Katherine's [evaluation notebook](../fa26/model_comparison/accuracy_measure_pipeline.ipynb)
compares those five outputs plus an Internet Archive baseline against 1,369 GT
rows. It normalizes text streams and aligns GT to a prefix of each OCR stream,
reporting CER/WER, error diagnostics and bootstrap comparisons. Results describe
this sample and do not estimate whole-volume or field-extraction accuracy.

The team selected Tesseract for full-page production capture. The pinned profile
is Tesseract 5.3.4, English tessdata_best, OEM 1, PSM 3, grayscale, 2× Lanczos,
10 px white border and one CPU worker. The source layer records the actual
image URL and checksum, including configured cache/fallback handling. Historical
quality, recovery and bounded validation materials remain on their original
branches, linked from the [root README](../README.md#historical-validation-and-exploratory-work).
The 1916 material was processed during Fall 2026.

## Preprocessing and normalization

Production OCR preserves native TXT/TSV/HOCR and line tables. Capture-time checks
record integrity/layout diagnostics and isolate unresolved pages. These are
capture checks, not human transcription accuracy labels.

The [normalizer](../fa26/normalization/README.md) processes accepted and quarantine
line tables separately. It applies contextual surname expansion, candidate
continuation joins, abbreviation expansion, symbol handling and field parsing.
Audit columns preserve source text, line IDs, transformations and review flags.
The 40 published files were carried forward unchanged from their source
commits; repository cleanup does not re-run OCR or normalization.

## Uses and limitations

The CSVs support traceable OCR review and further work on historical entries,
occupations and addresses. Potential later work includes human correction,
field-level validation, historical geocoding and map integration.

The main known limitations are OCR character errors, fragments, merged columns,
uncertain ditto/continuation inference, incomplete field parsing and mixed
person/firm/notice content. Quarantined rows require separate review. A `house`
marker describes the directory's residence notation and does not establish
property ownership. The selected pages and evaluation sample do not establish
representativeness of all residents, directory sections, years or cities.

Source material may contain historical language and social categories requiring
contextual interpretation. Row counts should not be treated as census counts
or used to make claims about unlisted populations without additional evidence.

## Distribution, maintenance and provenance

Published normalized CSVs, the comparison sample and necessary code/configuration
are tracked in Git. Full production images, native outputs, weights, checkpoints
and detailed logs remain runtime data outside Git. Retain original complete run
directories for audit; source-line IDs connect published rows back to those
files. Their team delivery location must be recorded in the handoff when shared.

[Results provenance](../fa26/results/README.md#provenance) records the original
Volume-1 and Volume-2 commits. The production environment, OCR core, manifests,
plans, normalization algorithm and published CSV bytes are retained through
this cleanup. See [LICENSE](../LICENSE) for repository licensing and the linked
IA items for source metadata. Future changes to schema or normalization should
record their code/input versions and keep quarantine and source-line provenance.
