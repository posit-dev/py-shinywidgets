# Maintainer notes: Linked views

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- "Brushing large data" pattern (pattern 7), "### Measured" table: a 20-step,
  one-second drag against each example (18 datashader, 19 Scattergl raw
  points, 20 Mosaic in-widget crossfilter), with websocket traffic captured
  after a warm-up drag. Script: `measure/brush_payload.py`. Raw figures from
  that run, before rounding for the page:
  - 18 datashader, 1,000,000 rows: 142 KB/drag browser->server, 2.12 MB/drag
    server->browser, 526 ms latency/step.
  - 18 datashader, 5,000,000 rows (full): 206 KB/drag browser->server,
    2.12 MB/drag server->browser, 592 ms latency/step.
  - 19 Scattergl, 1,000,000 rows: 9.45 MB/drag browser->server, 4.93 MB/drag
    server->browser, 87 ms latency/step.
  - 19 Scattergl, 5,000,000 rows (full): comm channel failed outright (message
    too large for the default websocket frame limit).
  - 20 Mosaic, 5,000,000 rows (full): 33 KB/drag browser->server, 40.9 MB/drag
    server->browser, 3 ms latency/step.
  - The page rounds these to ~1-2 significant figures and drops the
    latency/step column (per-machine timing); re-run `measure/brush_payload.py`
    to re-check after a shinywidgets or plotly/holoviews/datamosaic upstream
    bump if the shape (flat vs. growing vs. failing) is in doubt.
