# Maintainer notes: Large data & performance

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- **Section 1, re-render vs. in-place table.** Raw figures (page now rounds
  these to 1-2 significant figures): plotly 5,000 points marker color, 36.3 KB
  in-place vs. 5.45 MB re-render (146x); lonboard 50,000 points per-point fill
  color, 141.8 KB vs. 6.19 MB (43x); ipyleaflet 177-country choropleth
  `layer.visible` toggle, 0.4 KB vs. 1.11 MB (2,500x); same choropleth
  `layer.style` color, 1.09 MB vs. 1.11 MB (1.02x). GeoJSON layer itself was
  819 KB.

- **Section 2, big-data renderer comparison table.** The page dropped the
  per-scale render-time columns (per-machine timing, not reproducible across
  hardware). Raw figures from the run behind the table:
  - plotly `Scattergl`: 5.58 MB/3.6s at 10K, 7.50 MB/4.5s at 100K, 26.7 MB/8.8s
    at 1M.
  - jscatter: 2.53 MB/1.5s at 10K, 4.45 MB/1.5s at 100K, 23.6 MB/3.7s at 1M.
  - lonboard: 5.03 MB/1.8s at 10K, 7.07 MB/2.0s at 100K, 25.2 MB/3.1s at 1M.
  - perspective: 6.48 MB/2.3s at 10K, 6.48 MB/2.1s at 100K, not run at 1M.
  - datashader (`rasterize` via holoviews): 2.19 MB/2.7s at 10K, 2.26 MB/2.7s
    at 100K, 2.36 MB/2.7s at 1M; pushed further to 10M points, 2.51 MB (a 15%
    increase over the 10K case for 1,000x the data).
  - embedding-atlas: 6.13 MB/1.7s at 10K, 7.05 MB/1.9s at 100K, 16.2 MB/2.3s at
    1M.
  - The datashader guide's own large-data section found a plain (non-rasterized)
    scatter through the same renderer didn't finish transferring 10,000,000
    points within 90 seconds.

- **Section 3, lifetimes and memory.** A 200,000-point lonboard
  `ScatterplotLayer`, built either fresh per session or once via
  `shared_lifetime()` in a sibling `globals.py`, with the server process's
  total RSS (including its `uv run` child processes) sampled at 0, 3, and 5
  concurrent Playwright browser contexts:
  - per-session (run 1): 175.4 MB / 284.6 MB (+109 MB) / 269.1 MB (+94 MB).
  - per-session (run 2): 147.9 MB / 238.4 MB (+91 MB) / 211.7 MB (+64 MB).
  - `shared_lifetime()`: 251.2 MB / 248.2 MB (+0 MB) / 248.4 MB (+0 MB).
  - Runs were noisy (Python's allocator doesn't always return freed memory
    promptly); the page now states the shape only (roughly 15-35 MB/session
    net for per-session, flat for `shared_lifetime()`).

- **Section 4, rate limiting.** Specific per-gesture fire counts behind the
  now-generalized prose: plotly `selecting()` 3 fires debounced vs. 8 with
  `rate_delay=0` for one drag; ipydatagrid `selected()` 2 fires (9-row drag)
  vs. 10 for an un-rate-limited `reactive_read()`; mosaic `params()` 3 fires
  debounced vs. 12 with `rate_delay=0` for one brush drag; ipyaladin
  drag-to-rotate, 4 debounced vs. 11 raw updates; lonboard `view_state()`,
  both the default and `rate_delay=0` panels fired exactly twice for an
  identical 10-step scroll-zoom burst (lonboard's own bundled JS already
  debounces at ~300ms upstream).

- **Section 5, bundle size table.** Raw figures (page now rounds to 1
  significant figure past the leading digit): shared framework ~5.05 MB
  (dominated by a 3.57 MB `libembed-amd.js`); matplotlib 0.23 MB (5.28 MB
  total); itables 0.81 MB (5.85 MB); ipyleaflet 1.25 MB + 0.50 MB basemap
  tiles (6.30 MB); jscatter 2.32 MB (7.37 MB); k3d 4.59 MB (9.64 MB); plotly
  5.37 MB (10.41 MB); perspective 6.48 MB (11.53 MB); lonboard 10.06 MB incl.
  a 5.25 MB `parquet-wasm` CDN fetch (15.11 MB).

Re-run the scripts under `examples/` (see the page's own links next to each
table) to re-check any of the above after a shinywidgets, plotly, lonboard,
or other renderer upstream bump, if the *shape* (which renderer wins at what
scale) is ever in doubt.
