# PyGWalker (`render_pygwalker`)

## Overview

`pip install 'shinywidgets[pygwalker]'`. Give users a
Tableau-style drag-and-drop explorer over any pandas or polars DataFrame,
computed server-side — cost stays flat whether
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

# Optional: stop PyGWalker's update checks (server and browser)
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

- **Security**: browser-sent SQL is sandboxed to the widget's own data, but
  an expensive query blocks every session while it runs. Best for trusted
  users.
- **Keep computation server-side**: `walk(df, computation="browser")` embeds
  every row of `df` in the page, sending the whole dataset to every visitor.
  The default (used for a plain DataFrame) computes in Python. Don't pass
  the older `kernel_computation=` — `walk()` already sets it and raises.

**More:** <https://shinywidgets.org/widgets/pygwalker/>

Written against `pygwalker` 0.6.x.
