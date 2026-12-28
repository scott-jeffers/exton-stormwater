# Brandywine Flood Watch: dashboard

A static web page with no build step. Open `index.html` directly, or host the folder on any static web host. GitHub Pages serves it from the `main` branch.

## What it shows
- **Conditions:** NWS alerts, rain that has fallen (USGS rain gauges) and the NWS rain forecast, counted from now, compared with NOAA Atlas 14, and live readings at the five NWS flood-stage gauges.
- **Flood maps:** HEC-RAS peak depths for the 10-year 6-hr, 10-year 24-hr and 100-year 24-hr storms and the Ida 2021 replay, with flooded roads, over-topped crossings and buildings with water alongside. "Follow the NWS rain forecast" picks the closest modeled storm. Exports for SARTopo / CalTopo and a road-closure CSV.
- **River gauges:** for Honey Brook, Coatesville, Modena, Downingtown and Chadds Ford, a map colored by the NWS stage at which each spot first gets wet (Action, Minor, Moderate, Major), a slider for any stage, NWS impact statements and the live and forecast readings.
- **Hurricane Ida:** USGS high-water marks with field photos and the USGS mapped extent (loaded from the Flood Atlas folder).
- **Map:** MapLibre GL with a 3D mode (tilt, terrain and OpenFreeMap 3D buildings; flagged buildings raised in color), radar and radar loop, forecast rain, FEMA flood zones, model areas.
- **Model downloads:** bottom-left of the map, linking the HEC-RAS projects in the v0.9 release.

## Flood-stage maps
`tools/flood_stage_maps.py` builds `data/gauges/*.png` and `gauges.json`. For each gauge it traces the river 2.5 to 6 miles around the gauge, takes the peak water-surface profile of each finished model run, and maps it onto 10-ft lidar (height above the river, connected to the channel). The gauge stage sets the level at the gauge, using the USGS datum and a small correction where the model's 10- and 100-year flows can be checked against the USGS rating. Between runs the profile is interpolated; below the smallest run the depth above the channel is scaled down; above the largest it is raised evenly. Each pixel stores the lowest stage that wets it. These are screening maps, not surveyed flood limits.

## Brandywine notes
- Five linked HEC-RAS 2D models (Upper East Branch, Buck/Doe Run, Downingtown, Coatesville, main stem). Scenarios merge the models that have finished each storm; `meta.models` in each scenario file lists them.
- FEMA zones are drawn live from FEMA's NFHL map service.
- Storm sewers are not modeled. Road flags come from a 30-ft depth grid on bare-earth lidar; runs that sit 8 ft+ below the road on both sides (bridge spans) are dropped.
- Storm files are built by `tools/floodwatch_export.py` (paths at the top point at the model workspace).

## Data
- `data/model_layers.js`: watershed, streams, crossings, pipes, outfalls, municipalities and Atlas 14 values.
- `data/fema_zones.js`: FEMA flood zones.
- `data/scenarios/`: one file per HEC-RAS run, plus the catalog in `index.js`.

## Updating
The scripts in `tools/` export a run and rebuild the catalog:

- `export_scenario.py <plan.hdf> <id> "<name>"`
- `build_index.py`

They were written for the Linux workspace used to build the model, so edit the folder paths at the top of each one before using them elsewhere.
