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
- `examples/07_inplace_filter.py` (as captured): scroll-zoom 10 notches with the cursor at roughly
  (1013, 348) in a 1280x800 viewport to land on Japan (x 112-180 E, y 30-54 N), wait for the tiles
  to finish loading, screenshot at magnitude 4, then drag the slider to 5.5 and screenshot again.
  The axis ranges must match in both images. This screenshot is also the page's lead image.
