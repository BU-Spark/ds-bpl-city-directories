# Volume 2 Geocoding - Boston City Directory (1916)

This project maps home and work addresses from the 1916 Boston City Directory to explore historical residential and workplace patterns.

## Approach

I used the US Census Geocoder for initial address matching, improved address normalization, and compared the results across both passes. Boston's Street Address Management (SAM) dataset was then used to recover additional matches.

Four locations were spot-checked using historical maps in Atlascope and Google Maps. Original historical occupation labels were preserved.

## Results

- 117,754 directory records processed
- 64,022 candidate geocoded address entries
- 37,214 home address entries
- 26,808 work address entries
- 7,970 additional matches from Boston SAM
- 47.53% coverage of nonempty address fields

## How to Run

Run the following commands from the repository root:

    pip install -r fa26/geocoding/requirements.txt
    python fa26/geocoding/geocode_1916.py --volume vol2
    python fa26/geocoding/improve_geocoding.py
    python fa26/geocoding/reconcile_geocoding.py
    python fa26/geocoding/sam_fallback.py
    python fa26/geocoding/create_final_maps.py

## Outputs

- Final geocoded CSV
- GeoJSON
- Unresolved addresses
- Summary statistics
- Interactive heatmap
- Residential and workplace density maps
- Occupation distribution
- Geocoding coverage and source visualizations

Results are generated in fa26/geocoding_output/vol2_sam/.
Large datasets will be shared separately.

## Interactive Map

Run:

    python -m http.server 8000 --bind 127.0.0.1 --directory fa26/geocoding_output/vol2_sam/maps

Open http://localhost:8000/interactive_map.html in your browser.
