# Maintainer notes: Rerun

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- The `after` screenshot in "`selected()`: click an entity, read it back in Python" (`img/05_selection_after.webp`)
  was not produced by a real Playwright click. Clicking an entity in the 3D viewport or stream tree is drawn by
  rerun's own egui/Wasm canvas, not the DOM, so Playwright can't hit-test a specific entity by screen coordinates
  reliably -- clicks landed on the view background or the wrong box repeatedly when tried directly. The screenshot
  was instead produced by sending the same JSON message a real click sends
  (`{"type": "selection_change", "items": [...]}`) directly to the widget's model via `window.widgetManager`,
  which exercises the identical code path (`_on_raw_event` -> `_viewer_event_from_json_str` -> `selected()`) as a
  real click. This matches a skipped test already in shinywidgets' own Playwright suite for this exact reason.
- The "kept across re-render" claim (`selected()` isn't overwritten by a new viewer's load-time empty-selection
  report) is covered by `tests/playwright/rerun_accessors`, which forces a re-render with a selection in place and
  checks that the new viewer's load-time report doesn't overwrite it. When manually checked, `selected()` still
  returned the old selection several seconds after a forced re-render, well past the point the new viewer finished
  loading.
