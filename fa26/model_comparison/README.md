# OCR comparison and model selection

This directory joins the five-model OCR evidence with Katherine's accuracy
measurement. The active production workflow is the [Tesseract runner](../ocr/README.md).

**Decision:** use Tesseract for the next production OCR stage. This is a project
decision informed by the comparison and team evaluation, not a claim that it
won every accuracy metric. Ground-truth scoring belongs to the team's separate
evaluation work.

## Evidence to read

| File | Purpose |
| --- | --- |
| [results/lines.csv](results/lines.csv) | All five models on the same 1,573 detected lines, with page links |
| [results/models.json](results/models.json) | Versions, prompts, weights, settings and imported-result context |
| [results/status.json](results/status.json) | Completed, empty and truncated output counts; not accuracy |
| [ANALYSIS.zh-CN.md](ANALYSIS.zh-CN.md) | Detailed visual checks and representative errors, in Chinese |
| [source/index.json](source/index.json) and `source/p161.jpg`–`p167.jpg` | Original scans, hashes, shared coordinates and source URLs |
| `results/raw/` | Exact model responses and native Tesseract TXT/TSV/runtime records |
| [method/ocr_pipeline.py](method/ocr_pipeline.py) | Historical comparison implementation; retained for method provenance |
| [checksums.json](checksums.json) | SHA-256 inventory of the retained historical evidence |

## Katherine's ground-truth evaluation

[`accuracy_measure_pipeline.ipynb`](accuracy_measure_pipeline.ipynb) compares all
five models and an Internet Archive baseline against
[`ground_truth_161_167.csv`](../data/ground_truth/ground_truth_161_167.csv).
It contains the saved CER/WER results, normalization sensitivity, token-class
recall, page diagnostics and paired bootstrap comparisons.

From the repository root, use a notebook environment with Jupyter available:

```sh
python -m pip install -r fa26/model_comparison/requirements.txt
cd fa26/model_comparison
jupyter lab accuracy_measure_pipeline.ipynb
```

Run with this directory as the working directory. The notebook loads 1,369 GT
rows, all 1,573 comparison rows, and the first 5,476 rows of
`baseline/A-O_raw_lines.csv`. No new OCR is needed to evaluate these saved
outputs. NumPy and pandas are required; RapidFuzz is optional with a NumPy
fallback. Exact historical evaluation package versions were not recorded.

The notebook's saved `standard` headline results are:

| Source | CER % | WER % |
| --- | ---: | ---: |
| Tesseract | 7.01 | 14.20 |
| dots.mocr (`MOCR`) | 9.55 | 15.69 |
| EasyOCR | 8.56 | 20.40 |
| PaddleOCR | 7.50 | 15.09 |
| Qwen3-VL-2B | 33.77 | 40.01 |
| Internet Archive | 31.44 | 39.27 |

These are sample results, not full-volume accuracy estimates. The paired
bootstrap Tesseract–PaddleOCR interval includes zero; the choice of Tesseract
does not claim superiority on every measure.

The evidence came from
[`yanlun` commit `856ac86`](https://github.com/BU-Spark/ds-bpl-city-directories/tree/856ac86c21cc5cedf0ad7e1b670bac8da5ab92f7/fa26/archive/model_comparison).
The evaluator and IA baseline came from `dev` at `db30d52`. The old
`fa26/data/ocr/lines.csv` is byte-identical to `results/lines.csv`; this directory
keeps the single canonical copy. `checksums.json` retains its original evidence
inventory; the evaluator and IA baseline are additional inputs outside that
historical inventory.

Katherine's original API download/trim notebook is retained in
[`data_acquisition/`](../data_acquisition/README.md), which explains the IA text
baseline and the scan images used by both comparison and production.

## Scope and limitations

The sample covers printed pages 161–167 of
[Vol. 1](https://archive.org/details/bostonmassachuse1916112samp). Page 161 uses
only the lower directory body. A detected line is not a person or a verified
physical line. Shared detection errors affect all five columns.

| Engine | Completed | Empty | Truncated |
| --- | ---: | ---: | ---: |
| Tesseract | 1,573 | 0 | 0 |
| dots.mocr | 1,555 | 7 | 11 |
| EasyOCR | 1,567 | 6 | 0 |
| PaddleOCR | 1,567 | 6 | 0 |
| Qwen3-VL-2B | 1,520 | 0 | 53 |

These are output statuses, not correctness scores. Historical Tesseract outputs
used **full-page PSM 3**; the other engines used shared line crops. The retained
comparison adapter also supports new Tesseract **PSM 7** line-crop inference;
it did not generate the imported PSM 3 results. This difference must remain
visible when interpreting the comparison.

Tesseract baseline: version 5.3.4, English `tessdata_best`, OEM 1, PSM 3,
grayscale, 2× Lanczos resizing, 10 px white border. No extra thresholding or
denoising. English weights SHA-256:
`8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba`.

The detailed analysis documents both recoverable difficult text and errors:
shared overlapping crops, name/address mistakes, missing fractions, repetition,
and Qwen text absent from the scans. These examples do not establish an overall
accuracy ranking. Historical full-page Tesseract engine time was 130.287 s
across seven pages; complete comparable five-model runtime and peak-memory
measurements were not collected.

## Cleanup on 2026-11-18

The duplicate two-engine `data/ocr/` package was removed after checking that its
26 unchanged files and Tesseract/mOCR CSV columns were retained here. The former
`bpl_ocrs/` package was moved here without changing its evidence files. Obsolete
Colab notebooks and the unused resource-measurement workflow were retired;
their prior versions remain in Git history and in a local recovery archive
outside the team repository. Teammate source exploration and original IA text
files were preserved.

Historical paths in the detailed analysis and method source refer to the old
layout. All `bpl_ocrs/source/` and `bpl_ocrs/results/` references resolve to this
directory's `source/` and `results/`. The historical method is not an active CLI
or a dependency of the new workflow.
