# Maintainer notes: geoviews

Verified on current main (geoviews, shinywidgets) unless noted.

- The "attach streams to the DynamicMap, not the callback's return value" gotcha bit the showcase
  gallery app (`gallery/showcase_quake_explorer.py`) during development: a stream created inside
  the `DynamicMap` callback never wires up, with no error.
- A mismatched cartopy install raises `KeyError: 'lon_0'` from `project_extents` on a
  cartopy-projected map.
- `examples/02_choropleth.py` downloads Natural Earth's 110m country polygons (~200KB) on first
  run.
- `examples/07_inplace_filter.py` and the Ring of Fire showcase both use 6,000 synthetic
  earthquakes.
- `examples/05_boundsxy_table.py` (as captured): 46 of 249 stations inside the drawn box.
- `examples/06_rangexy_viewport.py` (as captured): 249 stations world-scale, 177 after a
  scroll-zoom.
