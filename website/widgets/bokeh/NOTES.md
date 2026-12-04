# Maintainer notes: Bokeh

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- "Large data" section, WebGL vs. canvas: at 200,000 points, both backends sent effectively identical
  payloads (about 4.13 MB each, a 0.001% difference), measured directly from the two example panels.
- Same section, time-to-first-render: measured with isolated single-panel copies of the two example apps
  (three runs each, median reported), the WebGL panel reached a stable, fully-drawn scatter in 5.1 s versus
  7.4 s for the canvas panel -- about 30% faster. Both panels ship the same bytes per the payload measurement
  above. Worth re-measuring if Bokeh's WebGL backend or canvas renderer changes significantly.
