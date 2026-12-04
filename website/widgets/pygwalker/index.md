---
title: PyGWalker
decorator: render_pygwalker
extra: shinywidgets[pygwalker]
category: Data exploration
upstream: https://docs.kanaries.net/pygwalker
hero: img/quickstart.webp
tagline: Give users a Tableau-style drag-and-drop explorer over any pandas DataFrame, computed server-side.
accessors: []
description: "Give users a Tableau-style drag-and-drop explorer over any pandas DataFrame, computed server-side."
image: "img/quickstart.webp"
---

[PyGWalker](https://docs.kanaries.net/pygwalker) (from [Kanaries](https://kanaries.net)) turns a pandas
DataFrame into a Tableau-style exploration UI: drag fields onto shelves to build bar, line, scatter, and
other charts, switch to a searchable data table, and save or export whatever you build -- no chart code
required.

`@render_pygwalker` accepts a pandas (or, on a current-enough `pygwalker`, polars) `DataFrame`, or a widget
built by `pygwalker.api.anywidget.walk()` (use `walk()` directly when you need options like `theme_key`,
`appearance`, or a starting `spec`). Every chart PyGWalker draws is computed by **DuckDB running in your
Python process** -- the browser sends SQL, Python runs it, and only the aggregated result comes back, so a
one-row summary costs the same whether the underlying frame has 500 rows or 5 million.

![hero](img/quickstart.webp)

*The quick-start app: a pandas DataFrame in, a full drag-and-drop explorer out.*

## Installation

```bash
pip install 'shinywidgets[pygwalker]'
```

## Quick start

```{.python file="examples/01_quickstart.py"}
import plotly.express as px
import pygwalker
from shiny.express import ui
from shinywidgets import render_pygwalker

# Optional: stop PyGWalker's update checks (server and browser)
pygwalker.GlobalVarManager.set_privacy("offline")

ui.page_opts(fillable=True)

tips = px.data.tips()


@render_pygwalker
def explorer():
    return tips
```

That's the whole app: a DataFrame in, a full drag-and-drop explorer out, filling its container.

`set_privacy("offline")` is optional. Without it, PyGWalker asks Kanaries' servers for updates, from your
server and from every visitor's browser (which may then show an "update available" link). Call it before
creating any PyGWalker widget; it also hides PyGWalker's Kanaries cloud features.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_dashboard.webp) A filterable dashboard with export](gallery/showcase_tips_dashboard.py)
[![](img/scale_1M.webp) 1,000,000 rows, same cost as 244](examples/04_scale.py)
[![](img/build_chart_after.webp) Drag fields to build a chart](examples/02_build_a_chart.py)
[![](img/save_export_after.webp) Save a spec, export computed rows](examples/03_save_and_export.py)
[![](img/filter_persist_after.webp) A saved chart survives a data filter](examples/05_filter_and_persist_spec.py)
[![](img/linked_plotly_after.webp) Export drives a second chart](examples/06_linked_export_to_plotly.py)
[![](img/gallery_template_explorer.webp) A minimal filter + explorer starting point](gallery/template_explorer.py)
[![](img/layout_sizing.webp) Fill the card, or a fixed height](examples/07_layout_sizing.py)
:::

## Explorer features

### Drag-and-drop chart building

Drag a field onto an axis shelf and PyGWalker infers a sensible mark, aggregates numeric measures (`sum` by
default, changeable per field), and adds a legend for anything on Color. Dragging `total_bill` onto X, `tip`
onto Y, and `smoker` onto Color produces:

```{.python file="examples/02_build_a_chart.py"}
import plotly.express as px
from shiny.express import ui
from shinywidgets import render_pygwalker

ui.page_opts(fillable=True)
ui.markdown(
    "Drag **total_bill** onto *X-Axis*, **tip** onto *Y-Axis*, and **smoker** onto "
    "*Color* -- PyGWalker aggregates, charts, and colors it, with no chart code."
)

tips = px.data.tips()


@render_pygwalker
def explorer():
    return tips
```

![Empty shelves](img/build_chart_before.webp)
![Aggregated, colored scatter](img/build_chart_after.webp)

The saved chart spec (`Ctrl/Cmd+S`, read back in Python -- see [Reacting to interaction](#reacting-to-interaction))
matches what's on screen: the shelves hold `columns: [total_bill]`, `rows: [tip]`, `color: [smoker]`.

Every explorer also has a **Data** tab next to **Visualization** -- a searchable, paginated table over the
same data, with a per-column histogram or category breakdown in the header. Rows are fetched from Python on
demand, not shipped up front:

![the Data tab, 244 rows, per-column distributions](img/data_tab.webp)

### Any size dataset, because DuckDB computes it

The browser never holds your data -- it sends SQL, and DuckDB runs it in your Python process, so only the
*query result* crosses the wire. This explores 1,000,000 synthetic taxi-fare rows and builds an aggregated
chart exactly as fast as the 244-row `tips` example above:

```{.python file="examples/04_scale.py"}
import numpy as np
import pandas as pd
from shiny.express import ui
from shinywidgets import render_pygwalker

ui.page_opts(fillable=True)
ui.markdown(
    "1,000,000 synthetic rows. PyGWalker aggregates with DuckDB in the Python "
    "process, so only the query *result* crosses the wire -- opening the explorer "
    "and building a chart here cost the same bytes and time as "
    "02_build_a_chart.py's 244 rows."
)

rng = np.random.default_rng(0)
n = 1_000_000
trips = pd.DataFrame(
    {
        "fare": rng.gamma(4, 3, n).round(2),
        "distance_mi": rng.gamma(3, 1.5, n).round(2),
        "borough": rng.choice(
            ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"],
            n,
            p=[0.45, 0.25, 0.2, 0.07, 0.03],
        ),
        "payment": rng.choice(["card", "cash"], n, p=[0.7, 0.3]),
    }
)


@render_pygwalker
def explorer():
    return trips
```

![a stacked bar chart over 1M rows, same cost as 244](img/scale_1M.webp)

Opening the explorer and running the first chart query costs about the same regardless of row count: the
initial render ships PyGWalker's ~10 MB JavaScript bundle and schema once, and each aggregated chart query
afterward sends back only a small query result, not the underlying rows.

PyGWalker's own `walk()` is pinned to `kernel_computation=True` inside `pygwalker.api.anywidget.walk()` --
passing `kernel_computation=False` yourself raises `TypeError: ... got multiple values for keyword argument
'kernel_computation'`. There's no client-side mode through this renderer; it's simply how the anywidget
integration always works, which is exactly what makes the scale-invariance above possible.

## Reacting to interaction

There are no accessors on `render_pygwalker`, and nothing worth reading with `reactive_read()` either: the
widget's only data-carrying trait is `props`, a one-way JSON blob sent once at construction. What *is*
available: the widget accepts a `.on_msg()` handler, and every action the browser takes (building a chart,
saving, exporting, switching tabs) arrives there as a `pyg_request` message. Two are useful to applications:

| Message action | Fires when | Payload |
|---|---|---|
| `update_spec` | User presses **Ctrl/Cmd+S** (or the save icon) | `data["visSpec"]`: the full chart spec (shelves, field roles, layout) |
| `export_dataframe_by_sql` (or `export_dataframe`) | User clicks the export icon | Nothing useful in the message itself -- read `pygwalker.GlobalVarManager.last_exported_dataframe` immediately after |

This wires both up:

```{.python file="examples/03_save_and_export.py"}
import json

import pandas as pd
import plotly.express as px
import pygwalker
from shiny import reactive
from shiny.express import render, ui
from shinywidgets import render_pygwalker

ui.page_opts(fillable=True)

tips = px.data.tips()

saved_spec = reactive.value(None)
exported = reactive.value(None)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_pygwalker
        def explorer():
            return tips

    with ui.card():
        ui.card_header("What Python saw")

        @reactive.effect
        def _register_on_msg():
            def on_msg(widget, content, buffers):
                if content.get("type") != "pyg_request":
                    return
                msg = content["msg"]
                if msg["action"] == "update_spec":  # Ctrl/Cmd+S
                    saved_spec.set(msg["data"]["visSpec"])
                elif msg["action"].startswith("export_dataframe"):  # export icon
                    exported.set(pygwalker.GlobalVarManager.last_exported_dataframe)

            explorer.widget.on_msg(on_msg)

        ui.markdown("Press **Ctrl/Cmd+S** in the explorer: its saved encodings land here.")

        @render.code
        def spec_summary():
            spec = saved_spec.get()
            if spec is None:
                return "(not saved yet)"
            encodings = spec[0]["encodings"]
            used = {
                shelf: [f["name"] for f in fields]
                for shelf, fields in encodings.items()
                if fields and shelf in ("columns", "rows", "color")
            }
            return json.dumps(used, indent=2)

        ui.markdown("Click the export icon: the chart's computed rows land here.")

        @render.data_frame
        def exported_table():
            df = exported.get()
            if df is None:
                return render.DataGrid(pd.DataFrame({"status": ["(not exported yet)"]}))
            return render.DataGrid(df)
```

Register the `on_msg` handler in a separate `@reactive.effect`, not inside `explorer()`'s own body -- see
[Gotchas](#gotchas) for why.

Saving a chart (left) immediately shows its parsed shelves in Python (right); clicking export fills a real
`render.data_frame` with the chart's own computed rows -- not the raw table, the aggregated rows behind the
chart on screen:

![Nothing saved or exported yet](img/save_export_before.webp)
![Saved spec and exported, aggregated rows](img/save_export_after.webp)

The exported table's `total_bill_sum`/`tip_sum` values match the two points plotted in the chart on the
left, confirming export sends the chart's *computed* data, not a dump of the input DataFrame.

Save and export are the only observable moments: the current selection, filter, or sort inside a chart isn't
readable from Python at all, and there's nothing to react to continuously as a user drags fields around.

## Updating in place

PyGWalker's widget has no synced state trait, so there's no in-place update path -- every change means a
re-render, which re-sends the ~10 MB JavaScript bundle. Keep that in mind when a render function depends on
something that changes often.

The one piece of explorer state you can carry across a re-render is a **saved chart spec**: capture it via
`update_spec` (above), then pass it back as `walk(df, spec=...)` next time. PyGWalker's own `get_spec_json`
accepts the raw captured `visSpec` list as a JSON string directly:

```{.python file="examples/05_filter_and_persist_spec.py"}
import json

import plotly.express as px
from pygwalker.api.anywidget import walk
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_pygwalker

ui.page_opts(fillable=True)

tips = px.data.tips()
saved_spec = reactive.value(None)

ui.input_select(
    "day", "Day", choices=["All", *sorted(tips["day"].unique())], selected="All"
)
ui.markdown(
    "Build a chart, then press **Ctrl/Cmd+S**. Switching the day filter re-renders "
    "the explorer with the filtered data -- and replays the saved chart on it."
)


@render_pygwalker
def explorer():
    day = input.day()
    df = tips if day == "All" else tips[tips["day"] == day]
    with reactive.isolate():
        spec = saved_spec.get()
    return walk(df, spec=json.dumps(spec) if spec else "")


@reactive.effect
def _capture_spec():
    def on_msg(widget, content, buffers):
        if content.get("type") != "pyg_request":
            return
        if content["msg"]["action"] == "update_spec":
            saved_spec.set(content["msg"]["data"]["visSpec"])

    explorer.widget.on_msg(on_msg)
```

(`reactive.isolate()` keeps this render from re-running every time `saved_spec` itself changes -- it should
only react to `day`.) Build a chart, save it, then switch the day filter: the explorer re-renders against the
filtered data, but the same chart (same shelves, same color) reopens on it, now showing smaller totals:

![Total_bill x tip, colored by smoker](img/filter_persist_before.webp)
![After switching to Sat: Saturday-only totals](img/filter_persist_after.webp)

This is also the answer to "ship a pre-built exploration": call `walk(df, spec=...)` with a spec captured
once (e.g., written to a JSON file from a throwaway session) and every user opens on that chart, still free
to change it from there.

## Linking widgets

PyGWalker has no live accessors to wire into other widgets, so every pattern goes through the save/export
round trip:

- **Filter drives the explorer; the user's chart survives the filter.** Shown above
  ([`05_filter_and_persist_spec.py`](examples/05_filter_and_persist_spec.py)): a Shiny input re-renders
  PyGWalker against different data, and a captured `update_spec` keeps the chart itself stable across that
  re-render.
- **Export drives a second widget.** This captures `export_dataframe_by_sql` the same way, then feeds the
  exported rows into a `render_plotly` bar chart:

  ```{.python file="examples/06_linked_export_to_plotly.py"}
  import pandas as pd
  import plotly.express as px
  import pygwalker
  from shiny import reactive
  from shiny.express import ui
  from shinywidgets import render_plotly, render_pygwalker

  ui.page_opts(fillable=True)

  tips = px.data.tips()
  exported = reactive.value(None)

  with ui.layout_columns(col_widths=[7, 5]):
      with ui.card(full_screen=True):
          ui.card_header("Build a chart, then click the export icon")

          @render_pygwalker
          def explorer():
              return tips

          @reactive.effect
          def _capture_export():
              def on_msg(widget, content, buffers):
                  if content.get("type") != "pyg_request":
                      return
                  if content["msg"]["action"].startswith("export_dataframe"):
                      exported.set(pygwalker.GlobalVarManager.last_exported_dataframe)

              explorer.widget.on_msg(on_msg)

      with ui.card(full_screen=True):
          ui.card_header("The same computed rows, as a plotly bar chart")

          @render_plotly
          def bar():
              df = exported.get()
              if df is None:
                  return px.bar(title="Export a chart to see it here")
              num_col = next(c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]))
              cat_col = next(c for c in df.columns if c != num_col)
              return px.bar(df, x=cat_col, y=num_col, title=f"{num_col} by {cat_col}")
  ```

  ![Ready to export](img/linked_plotly_before.webp)
  ![Export fills a plotly bar chart with the same aggregated rows](img/linked_plotly_after.webp)

- **Save a spec, show it as a shareable artifact.** A one-line variant of the first pattern: write the
  captured `visSpec` to a file or database row from your `update_spec` handler, and you have a durable
  "this user's saved view" to reopen for them next session, email as a link, or audit.

## Large data

See [Any size dataset, because DuckDB computes it](#any-size-dataset-because-duckdb-computes-it) above --
PyGWalker's whole large-data story is that DuckDB runs the query in your Python process, so only the
aggregated *result* crosses the wire: the initial render costs the same regardless of row count, and
building one aggregated chart sends back only a small query result. This is the "summarize on the server"
approach from [Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data).
PyGWalker's DuckDB connections don't spill to disk, though, so a very large aggregation must fit in memory.

## Layout and sizing

In a filling layout (`fillable=True`, or a `full_screen=True` card), the explorer fills its container --
PyGWalker's own UI is tall (~750-800px) and scrolls internally if the container is shorter. Outside a filling
layout, the default height is a plain ipywidget default (400px), which is almost always too short; give it an
explicit height (`@render_pygwalker(height="420px")` or `output_widget("id", height="420px")` in Core) sized
to fit, and expect it to scroll:

```{.python file="examples/07_layout_sizing.py"}
import plotly.express as px
from shiny.express import ui
from shinywidgets import render_pygwalker

ui.page_opts(fillable=True)
tips = px.data.tips()

with ui.layout_columns(col_widths=[6, 6]):
    with ui.card(full_screen=True):
        ui.card_header("Fills the card (full_screen enabled)")

        @render_pygwalker
        def fill_explorer():
            return tips

    with ui.card():
        ui.card_header('Explicit height="420px" (scrolls inside)')

        @render_pygwalker(height="420px")
        def fixed_explorer():
            return tips
```

![left: fills its card; right: explicit height="420px", scrolling](img/layout_sizing.webp)

## Gotchas

### Security

PyGWalker draws charts by running SQL that the browser sends, in your Python process. That SQL is sandboxed:
visitors can only query the data you gave the widget, not server files or other widgets' data. But nothing
limits how expensive a query is, and a slow one blocks every session while it runs, so PyGWalker is best
suited to trusted or internal users.

### Other gotchas

- **"Open in desktop" and uploading charts to Kanaries with a visitor's own token are disabled** (both would
  reach outside the app), so they fail with a generic "Internal server error".
- **Export toasts point at a Jupyter-only variable.** `walker.last_exported_dataframe` doesn't exist in a
  Shiny app -- read `pygwalker.GlobalVarManager.last_exported_dataframe` instead (as this guide's examples
  do).
- **A polars DataFrame needs a recent pygwalker**; older releases don't support polars' dtype API, and
  `render_pygwalker` raises a clear `TypeError` telling you to pass `df.to_pandas()` instead.
- **Never use the top-level `pygwalker.walk()` (or `import pygwalker as pyg; pyg.walk(df)`)** inside a Shiny
  render function. Outside Jupyter it starts a blocking HTTP server instead of returning a widget; use
  `pygwalker.api.anywidget.walk()` instead (which you should call directly when you need `spec=`,
  `theme_key=`, etc.).
- **Reading `.widget` inside a renderer's own render function returns the *previous* render's widget**, with
  no error (true of every `render_*` output, not specific to PyGWalker). Register `on_msg` handlers in a
  separate `@reactive.effect`, as this guide's examples do.

## Learn more

- [PyGWalker documentation](https://docs.kanaries.net/pygwalker)
- [PyGWalker on GitHub](https://github.com/Kanaries/pygwalker)
- `help(shinywidgets.render_pygwalker)` for the full parameter and security reference
- Related guides: [perspective](../perspective/index.md), [quak](../quak/index.md), and
  [mosaic](../mosaic/index.md) -- the closest siblings in the "Tables & data exploration" category
