# Maintainer notes: Plotly

Not published. Context for whoever next edits or re-checks this page.

## Findings behind the page's claims

- `@render_plotly` listens to plotly.js events directly rather than through plotly.py's widget, which drops
  some events and strips `customdata`.
- `relayout()` filters the raw `plotly_relayout` event to range/autorange keys. The raw event also fires on
  every render (`autosize`) and every modebar click (`dragmode`). Like R plotly's
  `event_data("plotly_relayout")`, the value is kept across re-renders.
- `brushed()` on a log-x axis: `lassoPoints["x"]` are raw `gdpPercap` values, not log10. `relayout()` ranges
  on the same axis are log10.
- 3D: double-clicking a `scatter_3d` scene's background never dispatches `plotly_doubleclick` (checked with a
  direct JS listener; the gesture registers as two tiny camera-orbit `relayout` events).
- `.read()` fall-through: `reactive_read(fig.widget, "layout.xaxis.range")` raises `ValueError` (`layout` is a
  plotly.py wrapper, not a synced trait). `_widget_data`/`_widget_layout` are synced but never change after the
  initial render. `_js2py_relayout`/`_js2py_pointsCallback` fire on interaction but are private and fire twice
  per event. Hence "the accessors are the whole interaction surface".
- A re-render blanks the plot for about a second while plotly.js (a ~5 MB bundle) reloads; longer on a loaded
  machine.
- Layout defaults: margins `l=16, r=16, t=32, b=16` and `responsive: True` (plotly 6 needs the flag to track
  container resizes). With `height="300px"` the plot settles at exactly 300px, not plotly's 360px fallback,
  whether or not `fillable` is set.

## Screenshots

- `rate_limiting.webp`: the same slow drag fired `selecting()` 2 times debounced vs. 12 with `rate_delay=0`.
- `selecting_mid.webp`: taken mid-drag, with `selecting()` at 31 points before `selected()` fired.
- `img/selected_before.webp` isn't used by the page.
