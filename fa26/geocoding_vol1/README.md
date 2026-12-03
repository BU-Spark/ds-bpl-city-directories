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

## Interactive Map

Run:

    python -m http.server 8000 --bind 127.0.0.1 --directory fa26/geocoding_output/vol1_sam/maps

Open http://localhost:8000/interactive_map.html in your browser.
