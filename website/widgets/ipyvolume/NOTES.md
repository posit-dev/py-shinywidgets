# Maintainer notes: ipyvolume

Not published. Context for whoever next edits or re-checks this page.

## Install quirk

ipyvolume 0.6.3 imports `ipython_genutils` but doesn't declare it as a dependency; the `shinywidgets[ipyvolume]`
extra installs it explicitly to work around this. Requires ipywidgets 8.1+. Re-check whether this is still
needed after an ipyvolume version bump.

## `selected` trait bugs (upstream)

Two bugs observed in ipyvolume's native `selected`/`size_selected`/`color_selected` mechanism (relevant to
direct `Scatter` construction, not the pylab API):

1. Setting `selected=[]` crashes the view.
2. Even with a non-empty sentinel standing in for "nothing selected," the highlight only ever reflects the
   *first* value `selected` is set to after a figure renders -- a later value changes the trait (visible via
   `reactive_read`) but never moves the highlighted sphere, with no console error.

`examples/11_table_selection_highlight.py` sidesteps both by recomputing plain `color`/`size` arrays instead of
using `selected`. Re-verify against a new ipyvolume release before updating the Gotchas wording or this note.
