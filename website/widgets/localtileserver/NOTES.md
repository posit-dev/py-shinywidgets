# Maintainer notes: localtileserver guide

- **`client.part(bbox)` CRS gotcha**: verified still true as of localtileserver 1.0.0 -- `bounds_crs` defaults
  to the dataset's native CRS, not WGS84, and `part()` fails silently (returns a degenerate ~1x1-pixel crop)
  rather than raising. Re-check this against the current release before trusting the Gotchas bullet long-term;
  the docstring is technically accurate about the default, so it may never change upstream.
- Restructured 2026-12-04 to match the plotly model guide
  (`.agents/skills/adding-shinywidgets-integrations/references/widget-guides.md`). Judgment calls:
  - Added a custom **Deployment and security** section (not in the canonical section list) right after
    Overview -- it's the headline reason shinywidgets wraps this library at all, so it reads before the
    per-interaction examples rather than after them.
  - The draw/zonal-stats example (`examples/04_draw_zonal_stats.py`) was moved from "Reacting to interaction"
    to **Linking widgets**: it drives a second widget (`@render_plotly` histogram), not just a plain
    `@render.ui`, which is what that section is for. It re-renders on purpose (new shape = different pixel
    count), the same pattern as plotly's "Zoom to filter" example.
  - No "In the gallery" section: no `website/gallery/*/*/index.md` app lists `localtileserver` in its
    `widgets:` front matter (the one gallery app that uses it, `showcases/aoi-workbench`, lists
    `widgets: [leafmap, plotly]` since it renders through leafmap).
  - Dropped the "Using real data" section: its content (bundled vs. streamed rasters, `localtileserver.examples`
    catalog) is now a single paragraph in Quick start, and each example's own file-header comment already
    states which data source it uses.
