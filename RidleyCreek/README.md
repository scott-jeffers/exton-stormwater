# Ridley Creek flood model (draft)

Live page: https://flood-atlas.com/RidleyCreek/

Highest water depths for Ridley Creek above West Chester Pike (13.9 sq mi), from an OpenSWMM 6 2D rain-on-grid model of 187,556 cells. Not calibrated.

- `data/storms.json`: one entry per storm, with rain, flow at West Chester Pike and the depth file. Add an entry and its PNG to add a storm.
- `data/depth-*.png`: highest depth on a 10 ft grid. Depth in feet = (red + 256 x green) x 0.05. Blue is 255 inside the model.
- `data/map.json`: roads, street names, building outlines and the model edge, in grid cells from the top left.
- `data/ground.jpg`: shaded lidar ground on the same grid.
