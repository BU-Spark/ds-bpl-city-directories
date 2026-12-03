# Volume 1 Geocoding

This adapts Ashna's Volume 2 Census/SAM workflow to the 14 published Volume 1
normalized CSV batches. Geocoding uses current address data; returned points are
candidate locations and are not historically verified.

## Results

- 289,150 directory records processed across 14 Volume 1 batches
- 160,732 candidate geocoded address entries
- 98,419 home address entries
- 62,313 work address entries
- 19,838 additional matches from Boston SAM
- 49.23% coverage of nonempty address fields

These are modern address-match candidates, not historically verified locations.

## How to Run

Run the following commands from the repository root:

    pip install -r fa26/geocoding_vol1/requirements.txt
    python fa26/geocoding_vol1/geocode_1916.py --volume vol1
    python fa26/geocoding_vol1/improve_geocoding.py
    python fa26/geocoding_vol1/reconcile_geocoding.py
    python fa26/geocoding_vol1/sam_fallback.py
    python fa26/geocoding_vol1/create_final_maps.py

The Census stage reads `fa26/results/normalized/vol1-*.csv` and writes its
first-pass files under `fa26/geocoding_output/vol1/`. Later intermediate stages
use `vol1_improved/` and `vol1_reconciled/`. The final SAM-delivery files and
visualizations are written under `fa26/geocoding_output/vol1_sam/`.

## Outputs

- Final geocoded CSV: `vol1_geocoded_final.csv`
- GeoJSON: `addresses_final.geojson`
- Unresolved addresses: `unresolved.csv`
- Summary statistics: `summary.csv`
- Interactive heatmap: `maps/interactive_map.html`
- Residential and workplace density maps
- Occupation distribution
- Geocoding coverage and source visualizations

Results are generated in `fa26/geocoding_output/vol1_sam/`. The Census and SAM
services use present-day data; matches require historical verification before
being treated as historical locations. Batch request and SAM-page caches are
retained to support resuming.

## Large Files and Access

The four full-record CSVs are stored with Git Large File Storage (Git LFS)
rather than as regular Git blobs:

- `fa26/geocoding_output/vol1/vol1_geocoded.csv` — first-pass Census results
  for each record, including initial address queries and match details.
- `fa26/geocoding_output/vol1_improved/vol1_geocoded_improved.csv` — results
  from the improved address-normalization and second Census geocoding pass.
- `fa26/geocoding_output/vol1_reconciled/vol1_geocoded_reconciled.csv` —
  reconciled first- and second-pass candidates, with final-stage review statuses.
- `fa26/geocoding_output/vol1_sam/vol1_geocoded_final.csv` — final delivery
  dataset, including eligible Boston SAM fallback matches and delivery statuses.

Install Git LFS before cloning, or from an existing repository run:

    git lfs install
    git lfs pull

With Git LFS enabled, these paths are downloaded as regular CSV files when
checking out the branch. Without LFS, Git checks out small pointer files in
their place; run `git lfs pull` after setting up LFS to download the data.

## Interactive Map

Run:

    python -m http.server 8000 --bind 127.0.0.1 --directory fa26/geocoding_output/vol1_sam/maps

Open http://localhost:8000/interactive_map.html in your browser.
