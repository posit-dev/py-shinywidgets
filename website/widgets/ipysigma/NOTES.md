# Maintainer notes: ipysigma

Not published. Context for whoever next edits or re-checks this page.

- No accessor methods exist (`accessors: []`); every interaction goes through `graph.read("<trait>")`. Kept the
  canonical "Accessor reference"/"Tuning accessors" headings anyway, for consistency with the rest of the roster,
  rather than renaming them to "Traits reference".
- Rate limiting's "why it rarely matters" explanation originally described ipysigma's camera-sync coalescing in
  more mechanical detail (how many raw `camera_state` changes a continuous drag produces on the model,
  regardless of intermediate mouse positions). Trimmed to the outcome per the widget-guide voice rules; the full
  mechanism isn't needed to use `rate_policy` correctly.
- `shinywidgets` also works around a real ipysigma rendering bug: `kill()` leaves dead WebGL contexts behind when
  a view is removed, which blanks *other* graphs on the page after enough re-renders (browsers cap live WebGL
  contexts per page); shinywidgets releases them. Not on the page -- it's an internal fix, not something the
  reader needs to act on.
- Code blocks are excerpts on purpose: each block's header opens the full app.
