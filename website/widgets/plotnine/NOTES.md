# Maintainer notes: plotnine

Not published. Context for whoever next edits or re-checks this page.

## Findings behind the page's claims

- Compositions (`|`/`/`) require plotnine >= 0.15.
- `reactive_read(canvas.toolbar, "_current_action")` returns `''`, `'pan'`, or `'zoom'` -- useful to know whether
  a drag is a pan/zoom gesture (e.g. to suppress click handling), but `_current_action` is a private ipympl
  trait (leading underscore), so treat it as liable to change in a future ipympl release. Left off the page
  since it's not stable public API.
- The axis-breaks gotcha (ticks can vanish on a narrow zoom) is an upstream plotnine design choice -- interactive
  zooming isn't part of its use case -- not a shinywidgets bug.
- `figure.get_layout_engine().plot.facet.layout.layout` (the panel-to-facet-value mapping used in "Click a
  facet, know the panel") is an internal attribute path, confirmed against plotnine 0.15.9
  (`_mpl.layout_manager` in the module path). Re-check it against a plotnine upgrade before relying on it again.
- `clicked()`/`limits()` are the same underlying `AccessorSpec` objects as `render_matplotlib`'s; plotnine has
  no `picked()` because its geoms raise `PlotnineError` on `geom_point(picker=5)` (`Parameters {'picker'} ...
  are not understood`).
- A non-`ggplot`/composition return (e.g. `guide_legend()`) raises `TypeError` up front; confirmed on current
  plotnine.
- `@render.plot` can't draw a composition at all: it raises `TypeError` naming the composition's exact type
  (`plotnine.composition._beside.Beside` for `scatter | box`).

## Screenshots

- `rate_limiting.webp`: the same slow drag fired 2 recomputes debounced vs. 15 with `rate_delay=0`.
- `facets_relayout.webp`/`facets_relayout_narrow.webp`: full width vs. a card resized to 650px wide.
