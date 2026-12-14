# Normalize captured OCR rows

`build_normalization.py` converts production batch line CSVs into normalized
record candidates. It joins candidate continuations, expands abbreviations and
ditto surnames, parses entry fields, and preserves source-line audit information.

The script is unchanged from `dev` commit `db30d52` (PR #17); only its repository
location changed. It needs Python 3.9+ and the standard library. The abbreviation
dictionary and model coefficients are embedded in the script; `abbrevs.csv` is
reference material, not a runtime file dependency.

## Inputs and outputs

Use production `lines.csv` and `quarantined_lines.csv`, not the six-column
multi-model comparison table. The default capture layout is:

```text
fa26/ocr/results/<assignment>/batches/<batch>/lines.csv
fa26/ocr/results/<assignment>/batches/<batch>/quarantined_lines.csv
```

`--data-dir` can put inputs elsewhere. Keep original capture directories intact.
Each invocation takes one input CSV and a different output path; it does not
run OCR.

| Volume | Assignment | Batch IDs |
| --- | --- | --- |
| Volume 1 | `worker-1` | `vol1-001`–`vol1-005` |
| Volume 1 | `worker-2` | `vol1-006`–`vol1-010` |
| Volume 1 | `worker-3` | `vol1-011`–`vol1-014` |
| Volume 2 | `worker-vol2` | `vol2-001`–`vol2-006` |

For a new export, choose output paths outside the committed release first:

```sh
python3 fa26/normalization/build_normalization.py /path/to/batch/lines.csv /path/to/export/vol1-001.csv --audit
python3 fa26/normalization/build_normalization.py /path/to/batch/quarantined_lines.csv /path/to/quarantine-export/vol1-001.csv --audit
```

Repeat for the required batches, keeping accepted and quarantine outputs
separate. Parent output directories must exist. `--audit` produces the published
20-column layout, written as UTF-8 with BOM. Without it, only 15 main fields are
written. `--keep-nonrecords` is an optional diagnostic mode; the default filters
configured non-record categories.

## Interpret the result

[Published results](../results/README.md) already include both volumes. This
cleanup moved code and copied published files; it did not regenerate results.

Normalization is automated. `Transcription` is expanded text, and parsed
name/address fields can be wrong. Inspect `raw_lines`, `source_lines`,
`operations` and `review_flags` when reviewing records. Keep quarantine files
separate. Header-only files represent zero retained records and preserve the
explicit main/quarantine pair for each batch.
