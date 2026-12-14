# Fall 2026 dataset documentation

## Project information

- **Project:** Boston Public Library · 1916 Boston City Directory: OCR, normalization and geocoding.
- **Repository:** [BU-Spark/ds-bpl-city-directories](https://github.com/BU-Spark/ds-bpl-city-directories), shared integration branch `dev`.
- **Clients:** Boston Public Library and Leventhal Map & Education Center.
- **Client contacts:** Eben English and Garrett Dash Nelson.
- **Class:** DS701, Fall 2026.
- **Project Drive listed by the team:** [shared folder](https://drive.google.com/drive/folders/1lupe8jc-6P4AzP2e0z5tHROopPPMQVj9). A completed raw-capture delivery location is not yet documented in this repository.

The deliverable has two parts, both covering selected general-directory pages
in the two 1916 volumes:

- Normalized CSV records.
- [Geocoded candidate locations](#geocoded-outputs) for their home and work
  addresses, as CSV, GeoJSON and maps.

The geocodes are matches against present-day address data and have not been
historically verified.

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
for these 20-column published files. The 20-column schema has no coordinate or
probability/confidence column. Geocoding results are published as separate
files, described next.

## Geocoded outputs

Each volume's final geocoding output is in its own folder:
[`fa26/geocoding_output/vol1_sam/`](../fa26/geocoding_output/vol1_sam/) and
[`fa26/geocoding_output/vol2_sam/`](../fa26/geocoding_output/vol2_sam/). The
scripts are in [`fa26/geocoding_vol1/`](../fa26/geocoding_vol1/README.md) and
[`fa26/geocoding/`](../fa26/geocoding/README.md) (Volume 2).

| File | Contents |
| --- | --- |
| `vol1_geocoded_final.csv` / `vol2_geocoded_final.csv` | Every main normalized record: the 20 published columns plus geocoding columns for each pass. The Volume 1 file is stored with Git LFS. |
| `addresses_final.geojson` | One Point per geocoded home or work address, with properties `record_id`, `address_type`, `occupation`, `source`, `confidence` and `historical_verification` |
| `unresolved.csv` | Addresses that were not geocoded: `record_id`, `address_type`, `address`, `status` |
| `summary.csv` | Counts by address type, status and source |
| `maps/` | Interactive heatmap and static maps of residential and workplace density, occupation distribution, geocoding coverage and sources |

**Method.** Each home and work address is sent to the US Census Geocoder batch
service (benchmark `Public_AR_Current`) with city `Boston` and state `MA`. A
second pass with improved address cleanup follows. The two passes are then
reconciled conservatively. Remaining addresses are matched against Boston's
Street Address Management (SAM) data where there is a unique modern address.

**Final columns.** Use the `Home_delivery_*` and `Work_delivery_*` columns. The
earlier pass columns (`Home_*`, `Home_v2_*`, `Home_final_*` and the `Work_`
equivalents) are kept for audit.

| Column suffix | Meaning |
| --- | --- |
| `_delivery_status` | `candidate_match`, or the reason there is no point: `missing`, `complex_address`, `insufficient_address`, `review_candidate`, `review_mismatch`, `review_coordinate_conflict`, `Tie`, `No_Match` |
| `_delivery_source` | Which step produced the match: `pass1`, `pass2` or `Boston_SAM` |
| `_delivery_confidence` | A category describing how the match was made, for example `agreement_candidate`, `inferred_suffix_candidate`, `explicit_suffix_candidate`, `rechecked_pass1_candidate` or `sam_unique_modern_address`. It is a label, not a probability. |
| `_delivery_longitude`, `_delivery_latitude` | Point coordinates in decimal degrees |
| `_delivery_matched_address` | The modern address that was matched |
| `_delivery_historical_verification` | `not_verified` for every row |

| | Volume 1 | Volume 2 |
| --- | ---: | ---: |
| Geocoded address entries (home / work) | 160,732 (98,419 / 62,313) | 64,022 (37,214 / 26,808) |
| Of which from Boston SAM | 19,838 | 7,970 |
| Share of non-empty address fields geocoded | 49.23% | 47.53% |

**Limitations.** Matches use present-day address data, so streets that were
renamed or demolished after 1916 are likely to match less often or to the
wrong place. Every query assumes Boston, so addresses in other towns
(Cambridge, Brookline, …) are not placed in their real town. The Volume 2
workflow spot-checked four locations in Atlascope and Google Maps. Otherwise
the points have not been historically verified.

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
branches, linked from the [root README](../README.md#historical-and-exploratory-work).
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
occupations and addresses. The geocoded outputs support mapping and
neighborhood-level analysis. Potential later work includes human correction,
field-level validation, historical verification of geocodes and integration
with the Leventhal Center's map tools.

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

Published normalized CSVs, geocoded outputs (the four full Volume 1 geocoding
CSVs through Git LFS), the comparison sample and necessary code/configuration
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
