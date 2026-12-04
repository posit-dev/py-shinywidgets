# Maintainer notes: ipycytoscape

Not published. Context for whoever next edits or re-checks this page.

- `output_widget(height="auto"/"fit-content")` falling back to ipycytoscape's intrinsic 400px (instead of
  collapsing to 0px) was a real shinywidgets regression in an earlier development branch; fixed on current main
  and covered by a Playwright test (`tests/playwright/render_ipycytoscape_fill`). Re-check that test if this
  page's sizing claim ever looks wrong again.
- No "Linking widgets" section: every example here restyles the *same* single `CytoscapeWidget` (the detail
  cards are plain `render.ui`, not a second widget), so a heading named "Linking widgets" would misdescribe the
  content. "Highlight a neighborhood" (a click reaction) moved into "Reacting to interaction"; "Shortest path
  between two picks" and "Filter, keep the layout" (both restyle in place from other inputs) moved into
  "Updating in place". `website/guide/linked-views/index.md`'s roster list still points its ipycytoscape link at
  `#coordinating-multiple-views` (never updated to `#linking-widgets` either) -- it now has no matching section
  to point to at all; a maintainer sweeping that page should drop ipycytoscape from the list, or point it
  elsewhere, rather than re-adding a section just to satisfy the link.
- `data_driven_style`, `pandas_edgelist`, and `tooltips` examples dropped their inline walkthroughs and live only
  as Overview-grid thumbnails now (plain upstream Cytoscape.js/stylesheet API, per the widget-guide principles).
  The one fact worth keeping from `pandas_edgelist` (the renderer only auto-coerces networkx graphs) moved into
  the Quick start paragraph.
- Code blocks are excerpts on purpose: each block's header opens the full app.
- Verified against ipycytoscape 1.3.3. Upstream quirk behind the "register your own `widget.on(...)` inside the
  render function" rule: the frontend only wires up *new* event types the first time it sees them per element
  type, so a handler registered later (e.g. from a `@reactive.effect`) can be silently dropped. This is why all
  four built-in accessors register their handlers (`CytoscapeWidget.on()` for clicks, `Node`/`Edge.observe()` for
  selection) at construction time, before the view reaches the browser.
- `node.selected` can't be set from Python to drive selection because of an upstream mismatch: writing it toggles
  the node's *selectability* trait instead of its selection state, not what the JS property name implies.
- Re-check "comparing each node's `renderedPosition()` before and after moving the slider shows zero movement
  across all 77 nodes" (cut from the page per the addendum's "no measured numbers" rule) if the filter-preserves-
  layout claim is ever in doubt -- that was the evidence for it, on `examples/12_filter_preserve_layout.py`.
