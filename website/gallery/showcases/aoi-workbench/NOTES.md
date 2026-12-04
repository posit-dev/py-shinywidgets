# Maintainer notes: AOI workbench

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

Draw a rectangle or polygon on the map with the leaflet-draw toolbar. The "Zonal stats
per drawn AOI" table should populate (e.g. `aoi=1, mean=471.7, min=290.1, max=734.3,
pixels=11880`) and the bar chart below it should update. `website/_tools/smoke.py` is the
baseline check.
