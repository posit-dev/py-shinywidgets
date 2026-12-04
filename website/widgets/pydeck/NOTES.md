# Maintainer notes: pydeck

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- The "Migration path C: static map" section's embedded-HTML size was measured on the guide's own
  2,520-row bike-racks dataset (`deck.to_html(as_string=True)`): about 0.48 MB. The same export at
  pydeck's own 140,000-point UK-accidents dataset (used elsewhere in the maplibre guide) was about
  15.6 MB. pydeck version not pinned at measurement time; re-check if `to_html()`'s output format
  changes upstream.
- `examples/03_view_state_clicked.py` (as captured): 2,213 of 2,520 racks in view unzoomed, 2,159
  after panning toward downtown.
- `examples/02_migrate_restyle.py` screenshots use radius scale 6 (before) and 20 (after); the map
  was panned slightly off-center before both.
