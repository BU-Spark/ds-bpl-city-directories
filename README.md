# Boston Public Library · 1916 city directory OCR

The Fall 2026 BU Spark! workflow covers the selected 1916 Boston general-directory
volumes. The shared integration branch is `dev`.

**IA source acquisition → five-model OCR comparison → Katherine's GT evaluation
→ selected Tesseract batch OCR → normalization → published CSVs.**

| Stage | Entry point | Output |
| --- | --- | --- |
| Acquire source material | [IA sources and Katherine's original API notebook](fa26/data_acquisition/README.md) | Original IA text baseline and scan provenance; production page retrieval is integrated in the OCR runner |
| Compare and select OCR | [Model comparison](fa26/model_comparison/README.md), including `accuracy_measure_pipeline.ipynb` | Five OCR outputs, IA baseline and saved CER/WER evaluation |
| Capture both volumes | [Tesseract runner](fa26/ocr/README.md), `fa26/ocr/run_ocr.py` | Native captures and accepted/quarantined batch line tables |
| Normalize records | [Normalization](fa26/normalization/README.md), `fa26/normalization/build_normalization.py` | Transcription, parsed fields and source-line audit columns |
| Read published results | [Results](fa26/results/README.md) | 20 main CSVs and 20 corresponding quarantine CSVs |
| Geocode Volume 1 candidates | [Volume 1 geocoding workflow](fa26/geocoding_vol1/README.md) | Census/SAM candidate locations, unresolved addresses, summary and maps |

## Published results

- [Normalized CSVs](fa26/results/normalized/): `vol1-001.csv`–`vol1-014.csv` and `vol2-001.csv`–`vol2-006.csv`.
- [Quarantined CSVs](fa26/results/normalized_quarantined/): the same batch names, kept separately for review.
- [Dataset documentation and the 20-column dictionary](dataset-documentation/DATASETDOC-fa26.md).

These are automated normalized record candidates. They can include businesses,
continuations, notices and OCR artifacts; rows are not verified people. The
optional [Volume 1 geocoding workflow](fa26/geocoding_vol1/README.md) generates
modern address-match candidates; these are not historically verified locations
or part of the normalized CSV deliverable.

## Repository layout

```text
fa26/
  data_acquisition/   Original IA API notebook and source/provenance explanation
  model_comparison/   Historical five-model outputs, method and GT evaluation
  data/ground_truth/ Evaluation GT, abbreviation reference and original workbooks
  ocr/               Production runner, pinned environment, manifests and plans
  normalization/     Record normalization script and usage
  geocoding_vol1/    Volume-1 Census/SAM candidate-geocoding workflow
  results/           Published Volume-1 and Volume-2 CSVs
```

OCR scans, model weights, native TXT/TSV/HOCR, checkpoints and full logs are
runtime data, excluded from Git. Retain complete original capture directories
for provenance and record their team-accessible location when handing them off.
The published CSVs and small historical comparison evidence are tracked.

## Historical validation and exploratory work

Independent validation scripts, tests, reports and early experiments remain at
fixed commits on their original branches:

- [Volume-1 cross-page and batch/recovery validation](https://github.com/BU-Spark/ds-bpl-city-directories/tree/856ac86c21cc5cedf0ad7e1b670bac8da5ab92f7/fa26/quality) (`yanlun`).
- [Volume-2 four-page validation entry point](https://github.com/BU-Spark/ds-bpl-city-directories/blob/f0c88a12d5dae8dd30096bb0274d137c5de5de83/fa26/ocr/validate_vol2.py), [plan](https://github.com/BU-Spark/ds-bpl-city-directories/blob/f0c88a12d5dae8dd30096bb0274d137c5de5de83/fa26/ocr/plans/1916/validation/vol2-preflight.json) and [offline tests](https://github.com/BU-Spark/ds-bpl-city-directories/tree/f0c88a12d5dae8dd30096bb0274d137c5de5de83/fa26/tests) (`1916-ocr-dev`). Generated validation captures were not uploaded there.
- [Ground-truth-only visualizations](https://github.com/BU-Spark/ds-bpl-city-directories/blob/6f084aa2fb8c3465d2e0ed025070686740cc5073/fa26/scripts/eda_visualizations.ipynb) (`katherine_sprint1`).
- [Early A-sample extraction pilot](https://github.com/BU-Spark/ds-bpl-city-directories/tree/db30d52216fae934e236f6cdc94cf8ab923fd31c/fa26/data/a_sample) (before this cleanup).

The production runner retains environment/integrity checks, recovery and
quarantine handling because they are part of normal capture execution.

See [LICENSE](LICENSE) for the repository license.
