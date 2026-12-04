# Maintainer notes: Where are America's "super zips"?

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

The national view should render the heatmap (48 basemap tiles, one overlay canvas) and
all four density plots. Pan/zoom to the Kansas City metro: the heatmap should swap to 99
markers and the green "in bounds" curves should shift off the black "overall" curves.
Click a marker: an overlay should open, e.g. `"Blue Springs, MO 64015 · Score 73.0 ·
28.7% college educated · $82k median income"`, with dashed lines at its values on every
density plot; "Clear selection" removes both. The Data explorer tab should count the
in-view zips, filter the grid, and drop a marker on its locator map when a row is
clicked. `website/_tools/smoke.py` is the baseline check (no page errors or server-log
errors).

## Findings

Zooming to a spot with a single zip leaves the density plots empty instead of erroring --
a KDE needs at least two points.
