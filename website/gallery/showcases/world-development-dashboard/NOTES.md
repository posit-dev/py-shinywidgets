# Maintainer notes: World development dashboard

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

The map and choropleth render over a live network fetch of the Natural Earth GeoJSON
from `raw.githubusercontent.com` -- confirm that host is reachable if the map fails to
load. Click a city dot: the **Selected city** card should update with the clicked city's
name and country via `selected()`.
