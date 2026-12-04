# Maintainer notes: Observable Plot

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- obsplot has no accessors because pyobsplot (0.5.4) never syncs anything back from browser to Python: grepping
  the installed `pyobsplot` package's client JS bundle (~1.4 MB) for `model.save_changes` or `model.set(` -- the
  calls an anywidget would use to push state back to Python -- turned up zero matches. `ObsplotWidget` declares
  exactly one synced trait, `spec`, Python-to-browser only. Re-grep after a pyobsplot major-version bump in case
  this changes.
- Observable Plot's fixed-width behavior (640px default, doesn't grow past it) was confirmed in the browser:
  in a 700px-wide container the chart's SVG shrank to fit (output width matched almost exactly); widening the
  browser to 1600px left the SVG pinned at 640px with blank space beside it.
- The `reset_index(drop=True)` gotcha (pyobsplot 0.5.4's pandas serializer does `col.dropna()[0]`, an
  unconditional label-based index into position 0) was reproduced directly: filtering `gapminder` to
  `year == 2007` and passing it to `Plot.dot()` without resetting the index raised `KeyError: 0` every time.
  Worth re-checking against a future pyobsplot release in case the serializer is fixed upstream.
- `showcase_gapminder_dashboard.py` originally had a second obsplot chart (a histogram) beside the bubble chart.
  It was dropped because the two charts' scales contaminated each other on first paint. If a future edit adds a
  second obsplot chart to one page, watch for this before assuming it's safe.
