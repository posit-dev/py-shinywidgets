# Maintainer notes: pydeck

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- The "Migration path C: static map" section's embedded-HTML size was measured on the guide's own
  2,520-row bike-racks dataset (`deck.to_html(as_string=True)`): about 0.48 MB. The same export at
  pydeck's own 140,000-point UK-accidents dataset (used elsewhere in the maplibre guide) was about
  15.6 MB. pydeck version not pinned at measurement time; re-check if `to_html()`'s output format
  changes upstream.
