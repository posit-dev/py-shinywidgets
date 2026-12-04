# Maintainer notes: bqplot

Not published. Context for whoever next edits or re-checks this page.

## Findings behind the page's claims

- Shared-selector failure (the classic Jupyter "linked brushing" idiom, `BrushSelector(marks=[mark_a, mark_b])`
  across two separately rendered figures): the browser throws `Could not create a view for model id ...` and
  the selector's overlay never appears on either figure. Putting both figures in one `HBox` and rendering them
  through `render_widget` doesn't help -- same error. Use the Python round-trip pattern (read `selected()` on
  one figure, set `.selected` on the other's mark from an effect) instead.
- `bqplot.pyplot`'s process-global current figure: calling `bplt.scatter(...)` etc. without `bplt.figure()`
  first reuses one figure across every render/output/session and fails outright after the first re-render
  ("widget has been closed"). `bplt.figure(key=...)` doesn't fix it either -- the keyed figure persists in
  pyplot's registry, so the *second* render of that output still fails. Always call `bplt.figure()` and return
  its result.
- Returning a bare `Mark` instead of a `Figure` type-checks against `render_bqplot`'s signature but renders a
  silently blank output.
- Rate limiting: driving the same drag gesture at both panels in the rate-limiting example, the debounced panel
  updates once after the gesture settles while the throttled panel fires repeatedly throughout the drag.

## Screenshots

- `gallery_showcase_*`: the gapminder showcase app with autoplay, lasso, and a linked bar chart.
