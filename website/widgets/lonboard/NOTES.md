# Maintainer notes: lonboard

Verified on current main (lonboard, shinywidgets) unless noted.

- GeoDataFrame input is converted via `geopandas_to_geoarrow` internally; not user-facing, so it's
  not named on the page.
- `GlobeView` bug: the browser's view-state sync message always includes `pitch`/`bearing` (the
  same payload shape used for the regular Mercator view), but `GlobeViewState` has no `pitch` or
  `bearing` fields. The first sync after a `GlobeView` map renders raises
  `TypeError: GlobeViewState.__init__() got an unexpected keyword argument 'pitch'` inside
  ipywidgets' message handler -- caught and logged, not fatal, but `view_state()` silently stops
  updating for globe maps from then on. Upstream lonboard bug.
- `rate_delay=0` on `view_state()`: lonboard's own bundled JS already debounces its browser-to-Python
  `view_state` sync at ~300 ms (`debounce(t => t.save_changes(), 300)` in the installed
  `lonboard/static/index.js`), upstream of anything shinywidgets can see. A pan/zoom gesture usually
  arrives in Python already collapsed to one message either way.
- Per-point color trait error: `get_fill_color=[(255, 0, 0), (0, 255, 0)]` raises
  `TraitError: ... expected 3 or 4 values if passed a tuple or list` (lonboard reads a plain list as
  *one* color). A float or int64 numpy array fails too, with `Color array must be uint8 type`.
- Large data & performance article numbers (as of this writing): lonboard vs. plotly/jscatter at
  10K/100K/1M points; lonboard is fastest of the three at 1M points.
- Viewport-to-chart example (`examples/11_viewport_to_chart.py`): 221 cities worldwide on load, 39
  once panned to North America.
- `examples/09_restyle_in_place.py` has 243 points (Natural Earth 110m populated places).
