# Maintainer notes: Datashader

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- "What you can build" section (`rasterize` vs `datashade`): measured directly, `datashade=True` sent roughly
  2.7 MB vs 4.9 MB for `rasterize=True`, for the same 760x600 frame, before websocket compression.
- "Payload and latency at scale" table: measured on Playwright Chromium (headless, websocket frames captured
  directly), plain hvPlot scatter vs `rasterize=True`, both `responsive=True` at a similar viewport.
  - plain scatter: 100,000 rows -> 2.2 s to first pixels, 2.1 MB; 1,000,000 rows -> 3.8 s, 20.6 MB;
    10,000,000 rows -> did not finish rendering in 90 s.
  - rasterize: 100,000 / 1,000,000 / 10,000,000 rows -> 3.1-3.3 s to first pixels, ~6.9 MB each.
- Re-aggregation on zoom (10,000,000 points, real wheel-zoom gesture, gesture-end to updated image arriving):
  0.24 s, image payload 6.6 MB. A continuous 5-tick wheel-zoom burst produced 2 re-aggregations (not one per
  tick), totaling about 13.3 MB, regardless of whether the underlying data was 1,000,000 or 10,000,000 points.
- Gotchas section: Datashader's Numba-compiled aggregation itself stayed well under 100 ms even at 10,000,000
  points on the machine used for this measurement.
- Zoom re-aggregation was also checked against `tests/playwright/render_holoviews_datashader/test_render_holoviews_datashader.py`
  (real mouse-wheel zoom and drag-pan against a 200,000-point rasterized scatter) and re-verified independently
  at 1,000,000 and 10,000,000 points with real `page.mouse.wheel()` gestures: zero console/server errors, image
  re-aggregates to the new region, displayed point count drops to what's in view.

Worth re-measuring if Datashader's aggregation pipeline, HoloViews' Bokeh rendering, or the websocket transport
changes significantly.
