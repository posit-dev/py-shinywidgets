# Maintainer notes: Altair

Not published. Context for whoever next edits or re-checks this page.

## VegaFusion failure mode

With only `vegafusion` installed (missing `vl-convert-python`), the chart silently never renders: no browser
console error, only a server-log `ImportError`. This is the general case of a widget error surfacing only in
the server log once rendering has already started
([#320](https://github.com/posit-dev/py-shinywidgets/issues/320)). Re-check this if VegaFusion's dependency
handling changes upstream.
