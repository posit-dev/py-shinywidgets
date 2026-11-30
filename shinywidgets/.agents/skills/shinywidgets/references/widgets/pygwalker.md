# PyGWalker (`render_pygwalker`)

## Overview

`pip install 'shinywidgets[pygwalker]'`. Give users a
Tableau-style drag-and-drop explorer over any pandas (or polars, with
pygwalker >= 0.6) DataFrame, computed server-side — cost stays flat whether
the frame has 500 or 1,000,000 rows. Accepts a plain DataFrame (coerced
automatically) or a widget from `pygwalker.api.anywidget.walk()` (use this
to pass options like `theme_key`). **Don't use top-level `pygwalker.walk()`**
outside Jupyter — it starts a blocking web server instead of returning a
widget.

## Quick start

```python
import pandas as pd
import pygwalker
from shinywidgets import render_pygwalker

# Optional: without this, PyGWalker asks its maker's (Kanaries') servers whether
# a newer pygwalker exists -- from this Python process, and from every visitor's
# browser, which may then show them an "update available" link.
pygwalker.GlobalVarManager.set_privacy("offline")

df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})


@render_pygwalker
def walker():
    return df
```

Outside filling layouts, give it a height that fits PyGWalker's UI (e.g.
`"800px"`).

## Accessors

None — the widget has no traits that track the explorer's state, so
there's nothing to read reactively. For save/export events, use
`widget.on_msg` registered on the rendered widget.

## Updating in place

None — changing the explorer means re-rendering it, which re-sends
PyGWalker's large JS bundle. Avoid unnecessary re-renders.

## Gotchas

- **Security**: PyGWalker computes charts by running browser-sent SQL.
  Since pygwalker 0.5.0.3 (the extra's minimum), each widget gets its own
  locked-down DuckDB connection that only accepts read-only queries of its
  own data; shinywidgets also blocks visitor-supplied Kanaries tokens and
  "open in desktop". A visitor can still send expensive queries that block
  every session's Python process while they run, and large aggregations
  must fit in memory (no disk spilling). Best for trusted users.
- **Privacy**: by default PyGWalker asks Kanaries' servers for a newer
  release from both server and browser (visitors may see an "update
  available" link; no app data is sent). `set_privacy("offline")`, called
  before any widget is created, turns it off and also hides the Kanaries
  cloud tools.
- polars DataFrames need pygwalker >= 0.6 — older releases raise a `TypeError`
  pointing at `df.to_pandas()`.

**More:** <https://shinywidgets.org/widgets/pygwalker/>

Written against `pygwalker` 0.x.
