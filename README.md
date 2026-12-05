# Boston City Directories, 1916: from scanned pages to structured data

A BU Spark! (DS 701, Fall 2026) project for the **Boston Public Library (BPL)** and
the **Leventhal Map & Education Center**.

Boston's city directories were published every year. They list residents and
businesses with names, occupations, and work and home addresses, much like an
annual city census. The 1916 volumes are digitized on the Internet Archive, but
only as unstructured OCR text. They can be searched, but they cannot be analyzed
as data.

This project turns the general (residential) listings of both 1916 volumes into
structured, traceable records, then geocodes the addresses and explores the
occupational and residential patterns of 1916 Boston.

**Project goals**

1. Extract entries from the scanned directory and parse them into fields: name,
   occupation, employer, work address, home address and residence type.
2. Resolve directory conventions such as ditto marks, continuation lines and
   abbreviations (`h` = house, `bds` = boards, `Dor` = Dorchester).
3. Measure OCR accuracy against a hand-transcribed ground-truth sample.
4. Geocode addresses and map them.
5. Use the data to answer four base questions:
   1. Which occupations were most common, and how were they distributed across neighborhoods?
   2. Do particular trades or professions cluster spatially, and where?
   3. What share of people kept a house versus boarded, and does that vary by neighborhood or occupation?
   4. How many listed people lived outside Boston proper, and where?

**Learn more**

- [Detailed project documentation](https://docs.google.com/document/d/1t6ciTxijsKGlA6t8NdoK4BJqlOQYpFw3hU8ZGy0KoRM/edit?tab=t.0) (Google Doc)
- [Dataset documentation and the 20-column data dictionary](dataset-documentation/DATASETDOC-fa26.md)
- [Stage-by-stage workflow notes](fa26/README.md)
- [Applying the pipeline to another directory year](#applying-the-pipeline-to-another-directory-year)
- Source volumes on the Internet Archive: [Vol. 1 (A–O)](https://archive.org/details/bostonmassachuse1916112samp) and [Vol. 2 (O–Z)](https://archive.org/details/bostonmassachuse19162112samp)
- [Atlascope](https://atlascope.leventhalmap.org/), the Leventhal Center's historical atlas viewer, which this data is meant to complement

> **All Fall 2026 work is in the [`fa26/`](fa26/) folder.** `dev` is the
> integration branch.

## Results at a glance

| | Volume 1 (A–O) | Volume 2 (O–Z) | Total |
| --- | ---: | ---: | ---: |
| Physical scans processed | 1,371 | 566 | 1,937 |
| Normalized records (main) | 289,150 | 117,754 | 406,904 |
| Records from quarantined pages | 4,690 | 2,348 | 7,038 |
| Geocoded address entries (home + work) | 160,732 | 64,022 | 224,754 |
| Share of non-empty address fields geocoded | 49.23% | 47.53% | |

- **OCR engine selection:** we compared five OCR engines on printed pages 161–167
  against 1,369 hand-transcribed lines. Tesseract had a 7.01% character error rate
  (CER), versus 31.44% for the Internet Archive's existing OCR text. Tesseract was
  chosen for production. Its lead over PaddleOCR (7.50%) is not statistically
  significant. See [model comparison](fa26/model_comparison/README.md).
- **Traceability:** every published record keeps the IDs and raw text of the OCR
  lines it came from, so any row can be checked against the original scan.
- **Caveat:** records are automated candidates, not verified people. They can
  include businesses, notices and OCR errors. Geocodes are matches against
  present-day address data and only search within Boston. See [Limitations](#limitations).

## How the pipeline works

```text
Internet Archive scans
  → OCR model comparison (pick an engine)
  → Tesseract OCR on every selected page            fa26/ocr/
  → normalization into structured records           fa26/normalization/
  → published CSVs                                  fa26/results/normalized/
      ├→ exploratory analysis and figures           fa26/visualizations/
      └→ geocoding and maps                         fa26/geocoding*/
```

| Stage | Read this first | Main code | Output |
| --- | --- | --- | --- |
| 1. Get source material | [data_acquisition/README](fa26/data_acquisition/README.md) | `api_data_extraction_pipeline.ipynb` (historical) | IA text baseline. Production scans are downloaded by the OCR runner. |
| 2. Compare OCR engines | [model_comparison/README](fa26/model_comparison/README.md) | `accuracy_measure_pipeline.ipynb` | CER/WER of five engines + IA baseline vs. ground truth |
| 3. Run production OCR | [ocr/README](fa26/ocr/README.md) | `fa26/ocr/run_ocr.py` | Native OCR files and per-batch line tables (outside Git) |
| 4. Normalize records | [normalization/README](fa26/normalization/README.md) | `build_normalization.py` | 20-column record CSVs |
| 5. Published records | [results/README](fa26/results/README.md) | — | 20 main + 20 quarantine CSVs |
| 6. Explore the data | [EDA notebook](fa26/visualizations/eda_visualizations.ipynb) | `eda_visualizations.ipynb` | Figures in [`fa26/results/`](fa26/results/) |
| 7a. Geocode Volume 1 | [geocoding_vol1/README](fa26/geocoding_vol1/README.md) | `fa26/geocoding_vol1/*.py` | [`geocoding_output/vol1_sam/`](fa26/geocoding_output/vol1_sam/) |
| 7b. Geocode Volume 2 | [geocoding/README](fa26/geocoding/README.md) | `fa26/geocoding/*.py` | [`geocoding_output/vol2_sam/`](fa26/geocoding_output/vol2_sam/) |

## Where to find the insights

**Exploratory data analysis:**
[`fa26/visualizations/eda_visualizations.ipynb`](fa26/visualizations/eda_visualizations.ipynb).
It reads all published main CSVs (both volumes), maps raw occupation text into
categories using [`occupations_taxonomy.json`](fa26/visualizations/occupations_taxonomy.json),
and is organized by base question. Neighborhoods in this notebook come from
the address text (for example `Dor`, `Rox`), not from geocoding. Figures are saved to
[`fa26/results/`](fa26/results/):

| Base question | Notebook section | Figures |
| --- | --- | --- |
| 1. Common occupations by neighborhood | Question 1 | [Top 30 raw occupations](<fa26/results/Occupation Category Frequency Unfiltered.png>), [Occupation categories](<fa26/results/Occupation Category Frequency_GT_ONLY.png>)\*, [Occupation Frequency by Neighborhood](<fa26/results/Occupation Frequency by Neighborhood.png>) |
| 2. Spatial clustering of trades | Question 2 | [Spatial Concentration of Occupations](<fa26/results/Spatial Concentration of Occupations.png>) |
| 3. House vs. boarding | Question 3 | [Housing Types](<fa26/results/Housing Types.png>), [by Neighborhood](<fa26/results/Housing Type Frequency by Neighborhood.png>), [by Occupation](<fa26/results/Housing Type Frequency by Occupation.png>) |
| 4. Living outside Boston proper | Question 4 | [Live Inside Boston Proper](<fa26/results/Live Inside Boston Proper.png>), [Neighborhood Concentration Outside of Boston](<fa26/results/Neighborhood Concentraction Outside of Boston.png>) |

\* Despite its `_GT_ONLY` file name, the current notebook builds the
occupation-category chart from all published records.
`Spatial Concentration of Occupations_GT_ONLY.png` is not produced by the
current notebook.

**Maps:** each volume has an interactive heatmap and static maps of residential density,
workplace density, occupation distribution and geocoding coverage:

- Volume 1: [`fa26/geocoding_output/vol1_sam/maps/`](fa26/geocoding_output/vol1_sam/maps/)
- Volume 2: [`fa26/geocoding_output/vol2_sam/maps/`](fa26/geocoding_output/vol2_sam/maps/)

GitHub does not render `interactive_map.html`. To view it, serve it locally:

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory fa26/geocoding_output/vol2_sam/maps
# then open http://localhost:8000/interactive_map.html
```

**OCR accuracy:** [`fa26/model_comparison/accuracy_measure_pipeline.ipynb`](fa26/model_comparison/accuracy_measure_pipeline.ipynb)
has the saved CER/WER results, error analysis and bootstrap comparisons.

## Repository layout

```text
.
├── README.md                    This file
├── requirements.txt             Pinned packages for the analysis environment
├── dataset-documentation/
│   └── DATASETDOC-fa26.md       Dataset card and 20-column data dictionary
└── fa26/                        All Fall 2026 work
    ├── README.md                Workflow notes, stage by stage
    ├── data_acquisition/        Internet Archive sources; original API notebook
    ├── data/ground_truth/       Hand-transcribed evaluation sample, abbreviation list, source workbooks
    ├── model_comparison/        Five-engine OCR comparison (7 pages) and accuracy notebook
    ├── ocr/                     Production Tesseract runner: code, pinned environment, manifests, batch plans
    ├── normalization/           build_normalization.py: OCR lines → structured records
    ├── results/
    │   ├── normalized/              Published records, vol1-001…014 and vol2-001…006
    │   ├── normalized_quarantined/  Records from pages flagged for layout problems
    │   └── *.png                    EDA figures
    ├── visualizations/          EDA notebook and occupation taxonomy/mapping tables
    ├── geocoding/               Volume 2 geocoding scripts (US Census geocoder + Boston SAM)
    ├── geocoding_vol1/          Volume 1 geocoding scripts (adapted from Volume 2)
    └── geocoding_output/
        ├── vol1/, vol1_improved/, vol1_reconciled/   Volume 1 intermediate passes and caches
        ├── vol1_sam/            Volume 1 final CSV, GeoJSON, unresolved list, maps
        └── vol2_sam/            Volume 2 final CSV, GeoJSON, unresolved list, maps
```

There are three different table formats at three stages:

- The 6-column OCR comparison table (`model_comparison/results/lines.csv`).
- The 23-column per-batch OCR line tables produced by the runner (not in Git).
- The 20-column published records (`results/normalized/`).

They are not interchangeable.

## Environment setup

Clone the repository with **Git LFS** installed. The four full Volume 1 geocoded
CSVs are stored in LFS. Without it, those files check out as small pointer files.

```sh
git lfs install
git clone -b dev https://github.com/BU-Spark/ds-bpl-city-directories.git
cd ds-bpl-city-directories
git lfs pull
```

The checkout is about 0.6 GB before the LFS files, mostly geocoding outputs.
Run all commands below from the repository root.

The project uses two environments for different jobs. You only need the one for
the part you want to reproduce.

| Environment | Used for | Defined in |
| --- | --- | --- |
| **A. Analysis** (pip, Python 3.11 recommended) | Normalization, EDA notebook, accuracy notebook, geocoding | [`requirements.txt`](requirements.txt) |
| **B. OCR capture** (conda, pinned) | Re-running Tesseract on the scans | [`fa26/ocr/environment.yml`](fa26/ocr/environment.yml), [`fa26/ocr/pyproject.toml`](fa26/ocr/pyproject.toml) |

The original five-engine comparison (EasyOCR, PaddleOCR, dots.mocr, Qwen3-VL)
was run on GPU/Colab. Its saved outputs are in the repo, and you do not need to
re-run it. Its method is kept in `fa26/model_comparison/method/ocr_pipeline.py`
for reference only.

### A. Analysis environment

```sh
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

[`requirements.txt`](requirements.txt) pins `pandas`, `numpy`, `matplotlib`,
`seaborn`, `rapidfuzz`, `folium`, `requests` and Jupyter. These are the versions
used to re-run the notebooks and map script in a new environment. The
normalization script needs only the Python standard library. The shorter,
unpinned `requirements.txt` files in `fa26/geocoding/`, `fa26/geocoding_vol1/`
and `fa26/model_comparison/` each cover one stage. Geocoding calls two online services (the US Census Geocoder
and Boston's SAM address API), so it needs internet access. Neither service
needs an API key.

### B. OCR capture environment

```sh
conda env create --prefix .runtime/ocr --file fa26/ocr/environment.yml
conda run --prefix .runtime/ocr python -m pip install -e ./fa26/ocr
```

This installs Python 3.11, **Tesseract 5.3.4** from conda-forge, and the pinned
Pillow 11.3.0 and psutil 7.0.0. The English `tessdata_best` model is downloaded
and checksum-verified by the `--check` command; you do not download it by hand.

**Recommendations** (from the team's full Volume 2 run):

- **Use conda or mamba** ([Miniforge](https://github.com/conda-forge/miniforge)
  is a good default), not a Homebrew or apt Tesseract. The runner refuses any
  Tesseract other than 5.3.4.
- **Platforms:** tested on macOS (Apple silicon). Linux and WSL2 should work after
  `--check` passes. Native Windows is not supported. **No GPU is needed.**
- **Per worker:** one CPU core and about 0.5 GB of memory (537 MiB peak measured).
  Allow about 1.7 MB of disk per page and a stable connection to archive.org.
- **Time:** budget about 20 s per page. The full Volume 2 run (566 pages) took
  about 3.1 hours on one worker. Volume 1 (1,371 pages) is estimated at 7–8 hours.

## Reproducing the work

### Path 1: start from the published records (no OCR needed)

Most analysis can be reproduced from the CSVs already in `fa26/results/`.

```sh
source .venv/bin/activate
jupyter lab
```

Then open `fa26/visualizations/eda_visualizations.ipynb` (exploratory analysis) or
`fa26/model_comparison/accuracy_measure_pipeline.ipynb` (OCR accuracy). Both use
paths relative to their own folder, which is Jupyter's default working directory
for a notebook. To run the EDA notebook without opening a browser:

```sh
jupyter nbconvert --to notebook --execute --inplace fa26/visualizations/eda_visualizations.ipynb
```

The EDA notebook rewrites the figures in `fa26/results/`.

Geocoding (Volume 2 shown; the Volume 1 commands are the same with `fa26/geocoding_vol1/`
and `--volume vol1`):

```sh
python fa26/geocoding/geocode_1916.py --volume vol2   # US Census batch geocoder
python fa26/geocoding/improve_geocoding.py            # second pass with improved address cleanup
python fa26/geocoding/reconcile_geocoding.py          # reconcile both passes (offline)
python fa26/geocoding/sam_fallback.py                 # Boston SAM fallback for unmatched addresses
python fa26/geocoding/create_final_maps.py            # maps and charts (offline)
```

Geocoding writes into `fa26/geocoding_output/`, which is tracked in Git, so a
re-run overwrites the published outputs. Use `git status` to review changes or
`git checkout -- fa26/geocoding_output` to restore them. Volume 1's request caches
are committed, so a Volume 1 re-run can reuse them.

### Path 2: full re-run from the scans

1. **OCR** (environment B). The runner downloads the page images from the
   Internet Archive itself. The URLs and checksums are pinned in
   `fa26/ocr/manifests/`. Nothing needs to be downloaded by hand.

   ```sh
   # Preview the plan (standard library only, no OCR, no files written)
   python3 fa26/ocr/run_ocr.py --volume vol2 --assignment worker-vol2 --dry-run

   # Check the engine and download/verify the model, without running OCR
   conda run --no-capture-output --prefix .runtime/ocr python fa26/ocr/run_ocr.py --volume vol2 --assignment worker-vol2 --check

   # Full run (re-run the same command to resume), and progress check
   conda run --no-capture-output --prefix .runtime/ocr python fa26/ocr/run_ocr.py --volume vol2 --assignment worker-vol2
   conda run --no-capture-output --prefix .runtime/ocr python fa26/ocr/run_ocr.py --volume vol2 --assignment worker-vol2 --status
   ```

   For Volume 1, omit `--volume` and run `--assignment worker-1`, `worker-2` and
   `worker-3`. Output goes to `fa26/ocr/results/<assignment>/` (Git-ignored).
   See the [OCR README](fa26/ocr/README.md) for exit codes and recovery.

2. **Normalization** (environment A). Run once per batch, keeping main and
   quarantined pages separate. Write to a new folder so the published CSVs
   are not overwritten:

   ```sh
   mkdir -p .runtime/export/normalized .runtime/export/normalized_quarantined
   for b in vol2-001 vol2-002 vol2-003 vol2-004 vol2-005 vol2-006; do
     python fa26/normalization/build_normalization.py \
       fa26/ocr/results/worker-vol2/batches/$b/lines.csv .runtime/export/normalized/$b.csv --audit
     python fa26/normalization/build_normalization.py \
       fa26/ocr/results/worker-vol2/batches/$b/quarantined_lines.csv .runtime/export/normalized_quarantined/$b.csv --audit
   done
   ```

   Volume 1 batches are split across `worker-1`, `worker-2` and `worker-3`.
   See the [normalization README](fa26/normalization/README.md).

3. Continue with Path 1 for analysis and geocoding.

## Applying the pipeline to another directory year

The same OCR stage can run on any Boston directory scanned as a standard
Internet Archive book item. You add a configuration, a page manifest and batch
plans for that volume, and nothing in the 1916 files changes. The later stages
were written for 1916 and need adapting, as described in steps 6–8.

**What we tested**

| IA item | Year | Result |
| --- | --- | --- |
| `bostonmassachuse1916112samp`, `bostonmassachuse19162112samp` | 1916 | Full production run (this repository) |
| [`bostondirectoryi60bost`](https://archive.org/details/bostondirectoryi60bost) (Vol. 1, A–K) | 1960 | Two-page pilot (leaves 600–601). Manifest, plans, OCR and normalization ran with no code changes in about 40 s. The OCR text was usable, but normalization missed 1960 conventions (see step 6). |
| [`bd-1895`](https://archive.org/details/bd-1895) (Boston Athenaeum `bd-YYYY` series) | 1895 | Stopped at step 3 with `Page-number metadata belongs to a different volume`: this item's `_page_numbers.json` records a different identifier. Using this series needs a small code change in `fa26/ocr/src/bpl_ocr/manifest.py`. |

Run steps 1–5 in environment B, from the `fa26/ocr/` folder. The example uses
the 1960 item; replace the names with your own.

1. **Check the IA item.** Open `https://archive.org/download/<identifier>`
   and confirm it has `<prefix>_scandata.xml`, `<prefix>_page_numbers.json` and
   a page-image archive `<prefix>_jp2.zip`. The prefix is usually the identifier.

2. **Write a configuration.** Copy `config/vol2.json` to a new file, for example
   `config/boston-1960-vol1.json`, and edit:
   - `volume_id`: a new ID that **contains the four-digit year**, for example
     `boston-1960-vol1-ak`. Normalization reads the `Year` column from it.
   - `ia_identifier`, `scandata_file`, `page_numbers_file`, `image_archive`, `image_prefix`.
   - `scope.general_directory_leaf_range`: the first and last scanned leaf of
     the residential listings. To find them, use a small placeholder range
     first, build the manifest (step 3), then read `manifests/<name>/pages.csv`.
     It lists every leaf with its printed page number and image URL, so you can
     check the boundaries and rebuild. Clear the 1916-specific lists
     (`excluded_advertisement_leaves`, `supplementary_leaves`, `label_overrides`)
     and update the notes.
   - Leave the `ocr` block unchanged. The runner rejects any other OCR settings.

3. **Build the page manifest and batch plans.** This downloads only small
   metadata files, not images:

   ```sh
   cd fa26/ocr
   conda run --no-capture-output --prefix ../../.runtime/ocr python -c "
   from bpl_ocr.manifest import prepare_manifest
   from bpl_ocr.project import partition
   r = prepare_manifest('config/boston-1960-vol1.json', 'manifests/boston-1960-vol1')
   print(r['ocr_roles'], r['primary_printed_page_range'])
   partition([('team', 'manifests/boston-1960-vol1/manifest.json')], 'plans/boston-1960')
   "
   ```

   Batches hold up to 100 pages. The assignment ID is
   `<owner>-<manifest folder>`, here `team-boston-1960-vol1`. The plans folder
   must be new; after changing the configuration, use a new plans folder.

4. **Run a small pilot first.** Set a range of 2–5 listing pages, run steps 3–5,
   and look at the output before running the whole volume. `run_ocr.py` only
   knows the two 1916 volumes, so call the runner module directly:

   ```sh
   export OMP_THREAD_LIMIT=1
   conda run --no-capture-output --prefix ../../.runtime/ocr python -m bpl_ocr doctor \
     --config config/boston-1960-vol1.json --work-dir results/team-boston-1960-vol1/work
   conda run --no-capture-output --prefix ../../.runtime/ocr python -m bpl_ocr run-assignment \
     --project plans/boston-1960/project.json --assignment team-boston-1960-vol1 --data-dir results
   ```

5. **Check progress and output.** Re-running `run-assignment` resumes. Read
   progress without OCR with:

   ```sh
   conda run --no-capture-output --prefix ../../.runtime/ocr python -m bpl_ocr assignment-status \
     --project plans/boston-1960/project.json --assignment team-boston-1960-vol1 --data-dir results
   ```

   Line tables are written to `results/<assignment>/batches/<batch>/lines.csv`
   and `quarantined_lines.csv` (Git-ignored). The layout checks expect two text
   columns, as in 1916. The 1960 pages have three columns and still passed, so a
   passing check does not prove the reading order is right. Look at a few pages.
   Keep the new `config/`, `manifests/` and `plans/` files with your results.
   They record exactly which pages and settings were used.

6. **Adapt normalization.** `fa26/normalization/build_normalization.py` runs on
   any year's line tables, but its rules follow the 1916 directory. In the 1960
   pilot it did not recognize `--` as a ditto mark or `r` as a residence marker,
   so surnames were not carried down and home addresses stayed empty. Copy the
   script for the new year (keep the 1916 version unchanged) and update the rule
   tables near the top:
   - `DITTO`: the ditto mark.
   - `MARKER` and `MARKER_NAME`: residence markers.
   - `ABBREVIATIONS` and `PLACES`: transcribe these from the volume's own
     abbreviation key.

   Then hand-check a pilot page. The continuation and place-name coefficients
   in `MODEL` were fitted on 1916 text.

7. **Adapt geocoding.** Copy `fa26/geocoding/` to a new folder, as
   `fa26/geocoding_vol1/` did for Volume 1. Change the `--volume` choices in
   `geocode_1916.py`, which reads `fa26/results/normalized/<volume>-*.csv`, and
   the `vol2_*` folder names in the other four scripts. Geocoding matches
   against present-day Boston addresses, so older years with more renamed
   streets are likely to match less often.

8. **Keep each year separate in the analysis.** The EDA notebook reads every
   CSV in `fa26/results/normalized/`. Write other years to their own folder, or
   filter on the `Year` column.

Plan the full run with the resource figures in
[Environment setup](#b-ocr-capture-environment): about 20 s and 1.7 MB per page.

## Data availability

| Data | Where | Notes |
| --- | --- | --- |
| Source scans | Internet Archive (public) | Downloaded automatically by the OCR runner |
| Ground-truth sample | [`fa26/data/ground_truth/`](fa26/data/ground_truth/) | 1,369 hand-transcribed lines, printed pp. 161–167 |
| Published records | [`fa26/results/`](fa26/results/) | 40 CSVs, UTF-8 with BOM |
| Geocoded records, GeoJSON, maps | [`fa26/geocoding_output/`](fa26/geocoding_output/) | Volume 1 final CSVs use Git LFS |
| Native OCR captures (images, TXT/TSV/hOCR, line tables, logs) | Not in Git (about 1 GB per 566 pages) | Regenerate with Path 2, or ask the BU Spark! team for the team copy. The project Drive is listed in the [dataset documentation](dataset-documentation/DATASETDOC-fa26.md). |

## Limitations

- **OCR and layout errors.** Some pages mix text from the two columns. Pages
  with this problem were automatically quarantined (for example, 14 pages in
  Volume 2), and their records are kept separately in `normalized_quarantined/`.
  Character errors remain in names and addresses.
- **Automated parsing.** Surnames carried by ditto marks, joined continuation lines and
  parsed fields are inferred. Check the `operations` and `review_flags` columns before relying on a field.
- **Records are not people.** Rows include businesses, notices and headers. Row
  counts are not census counts.
- **Geocoding uses present-day addresses and searches only within Boston.**
  Every address is sent to the geocoder as "Boston, MA", so addresses in other
  towns (Cambridge, Brookline, …) are not placed in their real town. Streets
  that were later renamed or demolished (for example in the West End) are likely
  to match less often. About half of the non-empty addresses were geocoded.
- **Accuracy was measured on a 7-page sample** at the text level. Field-level
  accuracy has not been measured.
- **Missing from the client's original wish list:** confidence scores for each field.

## Historical and exploratory work

Earlier validation, tests and experiments are kept at fixed commits on their
original branches:

- [Volume 1 cross-page and batch/recovery validation](https://github.com/BU-Spark/ds-bpl-city-directories/tree/856ac86c21cc5cedf0ad7e1b670bac8da5ab92f7/fa26/quality) (`yanlun`)
- [Volume 2 four-page validation script](https://github.com/BU-Spark/ds-bpl-city-directories/blob/f0c88a12d5dae8dd30096bb0274d137c5de5de83/fa26/ocr/validate_vol2.py), [plan](https://github.com/BU-Spark/ds-bpl-city-directories/blob/f0c88a12d5dae8dd30096bb0274d137c5de5de83/fa26/ocr/plans/1916/validation/vol2-preflight.json) and [offline tests](https://github.com/BU-Spark/ds-bpl-city-directories/tree/f0c88a12d5dae8dd30096bb0274d137c5de5de83/fa26/tests) (`1916-ocr-dev`)
- [Ground-truth-only visualizations](https://github.com/BU-Spark/ds-bpl-city-directories/blob/6f084aa2fb8c3465d2e0ed025070686740cc5073/fa26/scripts/eda_visualizations.ipynb) (`katherine_sprint1`)
- [Early A-sample extraction pilot](https://github.com/BU-Spark/ds-bpl-city-directories/tree/db30d52216fae934e236f6cdc94cf8ab923fd31c/fa26/data/a_sample)

## License

[GNU General Public License v3.0](LICENSE).
