# Maintainer notes: localtileserver guide

- `client.part(bbox)` CRS gotcha: still true as of localtileserver 1.0.0. `bounds_crs` defaults to the
  dataset's native CRS, and `part()` returns a degenerate ~1x1-pixel crop rather than raising. The docstring
  documents the default, so this may never change upstream; re-check on new releases.
- Why 1.0 is required: it's the first release where `get_leaflet_tile_layer()` always attaches the
  `tile_server` attribute shinywidgets' loopback proxy looks for.
- Deployment: tiles bound to `127.0.0.1` would vanish in a deployed app, and the tile API takes an
  unauthenticated `filename`/`url` parameter. shinywidgets proxies tiles same-origin through the app and
  allow-lists only rendered rasters and the tile route (`/etc/passwd`, unregistered files, and remote `url=`
  are refused).
- No "In the gallery" section: no website gallery app lists `localtileserver` in `widgets:`.
  `showcases/aoi-workbench` uses it through leafmap and lists `[leafmap, plotly]`.
