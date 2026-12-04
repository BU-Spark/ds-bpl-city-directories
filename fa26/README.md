# Fall 2026 · Boston directory workflow

Read the stages in order:

1. **[IA source acquisition](data_acquisition/README.md).** Katherine's original API notebook records downloading IA text and the scan archive. The production source module retrieves individual pages from the same official items using checked-in manifests.
2. **[Model comparison and evaluation](model_comparison/README.md).** Five OCR engines were run on printed pages 161–167. Katherine's notebook compares their text and the Internet Archive baseline against [manual GT](data/ground_truth/ground_truth_161_167.csv). The team selected Tesseract for production.
3. **[Production OCR](ocr/README.md).** One runner uses separate manifests and batch plans for Volume 1 (1,371 selected physical pages, 14 batches) and Volume 2 (566 pages, six batches). It writes native captures, accepted rows and quarantined rows.
4. **[Normalization](normalization/README.md).** Apply the same script separately to each main and quarantine batch CSV, keeping audit columns.
5. **[Published results](results/README.md).** Both volumes use the same 20-column schema and batch naming.
6. **[Volume 1 geocoding](geocoding_vol1/README.md).** An optional Census/SAM workflow generates present-day address-match candidates and map outputs; candidates are not historically verified.

The comparison CSV has six columns and contains multiple OCR engines. Production
batch `lines.csv` files have 23 columns and one selected engine. Published
normalized CSVs have 20 columns. These are different stages and are not
interchangeable inputs.

The [root README](../README.md#historical-validation-and-exploratory-work) links
the validation and exploratory material kept on the original branches.

For more detailed documentation, please refer to this document: [Detailed Documentation](https://docs.google.com/document/d/1t6ciTxijsKGlA6t8NdoK4BJqlOQYpFw3hU8ZGy0KoRM/edit?tab=t.0)

Project Summary: This project converts scanned general-directory pages from the two 1916 Boston City Directory volumes into structured, normalized tabular data (CSVs) with full source-line provenance. While the broader goal supports historical mapping and geocoding, this release focuses on text extraction, normalization, and auditability (it does not include coordinates or GeoJSON).

**What the Team Did**
- Model Benchmarking & Selection: Evaluated five OCR models—Tesseract, dots.mocr, EasyOCR, PaddleOCR, and Qwen3-VL-2B—plus the original Internet Archive (IA) text baseline on a test sample (printed pages 161–167; 1,573 shared detected lines) against 1,369 hand-transcribed ground-truth rows using CER/WER, error diagnostics, and bootstrap comparisons. Selected Tesseract for full-page production capture.

- Production OCR Capture: Processed 1,937 selected physical scans across 20 production batches (14 batches for Volume 1, 6 batches for Volume 2), preserving native TXT/TSV/HOCR outputs, 23-column native OCR line tables, image URLs, and checksums. Capture-time integrity/layout checks were run to isolate unresolved pages.

- Normalization & Field Parsing: Processed accepted and quarantined native line tables separately into a standardized 20-column schema (UTF-8 with BOM). Applied contextual surname expansion, candidate continuation/ditto joins, abbreviation expansion, symbol handling, and field parsing (e.g., Surname, Given name, Occupation, Employer / affiliation, Work address, Home address, Residence marker).

- Provenance & Audit Preservation: Retained source-line IDs (source_lines), raw OCR text (raw_lines), transformation logs (operations), review_flags, and review_fragment columns in the published CSVs so every normalized row traces back to its native OCR capture.

## Datasets Used & Where to Find Them
**1. Source Scans (Internet Archive)**
- Volume 1 (A–O): IA item bostonmassachuse1916112samp — 1,371 selected scans (1,370 primary scans plus supplementary printed p. 160; excludes ad leaves 781/782; records printed-label gap 775–778).

- Volume 2 (O–Z): IA item bostonmassachuse19162112samp — 566 selected scans (leaves 7–572, printed labels 1535–2144; leaf 571 is a single scan labeled 2099–2143; retains supplementary notices at the bottom of p. 2144; excludes the separate Boston Business Directory starting at leaf 573 / p. 2145).

- Note on Identifiers: Physical leaf (leaf_num), bookreader_index, and printed_page are distinct; use (volume_id, leaf_num) to uniquely identify scans across volumes and treat composite page labels as strings.

**2. Published Deliverables (Tracked in Git)**
40 Normalized Batch CSVs (20 main + 20 quarantine):

- Volume 1: 289,150 main rows; 4,690 quarantine rows (14 batch pairs).

- Volume 2: 117,754 main rows; 2,348 quarantine rows (6 batch pairs).

- Notes: Row counts exclude headers; header-only quarantine files are explicitly kept. Rows represent normalized record candidates, not verified individuals or census counts.

Evaluation & Reference Data (Tracked in Git):

- Five-model comparison sample (printed pp. 161–167; 1,573 shared lines, 6-column schema) and 1,369-row hand-transcribed ground-truth CSV.

- abbrevs.csv (reference abbreviation list; note that the normalizer embeds its own mapping).

**3. Runtime & Raw Capture Data (Outside Git)**
- Full production scan images, native TXT/TSV/HOCR outputs, 23-column native OCR line tables, model weights/checkpoints, and detailed logs remain outside Git due to size.

- Listed by the team under a Project Drive shared folder, though the exact completed raw-capture delivery location is not yet documented in the repository and must be recorded during handoff.

**Navigating the Repository (BU-Spark/ds-bpl-city-directories)**
- Root README & LICENSE: Links to historical quality, recovery, and bounded validation materials on their original branches, plus repository licensing.

- Checked-in Manifests & Plans: Define the exact 1,937-scan scope, batch splits, image URLs, and checksums.

- OCR & Normalization Code / Configs: Production OCR core, pinned environment configurations, and the normalization script (which carries forward the 40 published CSVs unchanged from their original Volume-1 and Volume-2 commits).

- Published CSV Directories: The 40 20-column UTF-8 (with BOM) batch files (main and quarantine).

- ground_truth/source/: Original team workbooks for the ground-truth evaluation sample (note: similar filenames do not imply duplicate content).


**Information Required to Reproduce Results**
To reproduce the production OCR capture and normalization pipeline:

1. Pinned Tesseract Production Profile:

- Engine & Version: Tesseract 5.3.4 with English tessdata_best

- Parameters: OEM 1, PSM 3, single CPU worker (1 worker)

- Image Preprocessing: Grayscale conversion, 2× Lanczos upscaling, 10 px white border

2. Input Manifests & Source Layer:

- Use the checked-in manifests/plans and source layer metadata (containing exact IA image URLs, checksums, and configured cache/fallback handling) to retrieve the exact 1,937 physical scans across bostonmassachuse1916112samp and bostonmassachuse19162112samp.

3. Pipeline Execution & Schema Separation:

- Run capture-time layout/integrity checks to split native 23-column line tables into accepted and quarantine sets before normalization.

- Run the normalizer separately on accepted and quarantine tables to generate the 20-column CSVs (volume_id, page_id, leaf_num, bookreader_index, printed_page, Year, Page, Surname, Given name, Occupation, Employer / affiliation, Work address, Home address, Residence marker, Transcription, source_lines, raw_lines, operations, review_flags, review_fragment).

4. Provenance & Version Tracking:

- Reference the original Volume-1 and Volume-2 source commits recorded in the provenance metadata to verify exact byte-for-byte parity with the 40 published CSVs.

- Any future updates to the schema or normalizer must log code/input versions and preserve source_lines IDs and quarantine outputs so rows remain traceable to the original run directories.
