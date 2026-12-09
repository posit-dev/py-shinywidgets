---
title: Perspective
pagetitle: "Perspective in Shiny for Python"
decorator: render_perspective
extra: shinywidgets[perspective]
category: Tables & grids
upstream: https://perspective-dev.github.io/guide/
hero: img/gallery_showcase_dark.webp
tagline: Give users a pivot table over your data, and read back whatever query they build.
accessors: [filter, view_config]
description: "Give users a pivot table over your data, and read back whatever query they build."
image: "img/gallery_showcase_dark.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: perspective
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[Perspective](https://perspective-dev.github.io/guide/) is a streaming data-visualization engine built by the
FINOS open-source foundation: pivot, filter, and chart large, fast-moving datasets, with a WebAssembly query
engine that re-aggregates and re-filters instantly in the browser once your data is loaded. `@render_perspective`
turns a pandas or polars DataFrame into a full pivot-table UI with drag-and-drop grouping, a dozen chart
plugins, and computed columns. Two accessors, `filter()` and `view_config()`, read back whatever pivot, group,
or filter the user builds in the viewer, as a plain dict ready to replay in Python.

![A dark-themed trading desk app with a live trade blotter grid beside a treemap of notional value colored by profit and loss](img/gallery_showcase_dark.webp)

*A live trading desk: a shared table feeds a blotter grid and a P&L treemap at once.
[Try the app](gallery/showcase_trading_desk.py).*

## Installation

```sh
pip install 'shinywidgets[perspective]'
```

This installs `perspective-python`, which bundles the WebAssembly engine and every chart plugin -- no separate
JS build step.

## Quick start

A bare DataFrame becomes a full datagrid viewer. This guide's examples use `plotly.express`'s bundled gapminder
dataset (country-level population, life expectancy, and GDP for every five years, 1952-2007) since it's real,
well known, and ships with a package already in the dependency tree. The settings panel (the `»` toggle, top
right) is open by default, since that's how a user discovers pivoting.

```{.python file="examples/01_quickstart.py"}
from __future__ import annotations

import plotly.express as px
from shiny.express import ui
from shinywidgets import render_perspective

ui.page_opts(title="Perspective quickstart", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])


@render_perspective
def grid():
    return countries
```

![A full datagrid of 142 gapminder countries with the pivot and filter settings panel open on the right](img/quickstart.webp)

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_trading_desk.webp) A live trading desk, two linked viewers](gallery/showcase_trading_desk.py)
[![](img/plugins_treemap.webp) A population treemap, one plugin away](examples/03_plugins.py)
[![](img/pivoting.webp) Pivot by continent, split by year](examples/02_pivoting.py)
[![](img/filtered_summary_after.webp) An exact summary of what's visible](examples/10_linked_filtered_summary.py)
[![](img/crosswidget_chart_after.webp) A filter drives a plotly chart](examples/13_linked_crosswidget_chart.py)
[![](img/shared_table_after.webp) One table, two synced viewers](examples/11_linked_shared_table.py)
[![](img/save_restore_after.webp) Save a view, restore it later](examples/12_linked_save_restore.py)
[![](img/streaming.webp) A rolling window of streaming rows](examples/05_streaming.py)
[![](img/expressions.webp) Computed columns, live across pivots](examples/04_expressions.py)
[![](img/15_export_filtered_after.webp) Export exactly the filtered rows](examples/15_export_filtered.py)
[![](img/gallery_template_live_feed.webp) A streaming-grid starting template](gallery/template_live_feed.py)
:::

## Table features

### Pivoting and aggregates

Group rows into a hierarchy (`group_by`), split columns into side-by-side series (`split_by`), and choose how
numeric columns roll up (`aggregates`). A bare DataFrame return has nowhere to put this config, so build the
table yourself and pass it to `PerspectiveWidget`. Two gapminder snapshots 55 years apart, pivoted by continent
and split by year, turn into a world-population-growth table for free:

```{.python file="examples/02_pivoting.py"}
from __future__ import annotations

import plotly.express as px
from perspective import Server
from perspective.widget import PerspectiveWidget
from shiny.express import ui
from shinywidgets import render_perspective

ui.page_opts(title="Pivoting", fillable=True)

# Two snapshots 55 years apart, so a continent x year pivot tells a story
countries = px.data.gapminder().query("year in [1952, 2007]")


@render_perspective
def grid():
    # A bare DataFrame return gets a private per-session table for you, but
    # there's nowhere to pass pivot config -- build the table yourself so it
    # can go to the PerspectiveWidget constructor.
    table = Server().new_local_client().table(countries)
    return PerspectiveWidget(
        table,
        columns=["pop"],
        group_by=["continent"],
        split_by=["year"],
        aggregates={"pop": "sum"},
    )
```

![A datagrid pivoted by continent and split into 1952 and 2007 columns, showing population totals for each region](img/pivoting.webp)

### A dozen plugins, one API

`plugin=` switches the whole visualization: `"Datagrid"` (default), `"X Bar"`/`"Y Bar"`, `"X/Y Line"`,
`"X/Y Scatter"`, `"Treemap"`, `"Sunburst"`, `"Heatmap"`, `"Candlestick"`, `"OHLC"`. Every plugin reads the same
`group_by`/`split_by`/`aggregates`/`columns` config, so switching charts is a one-line change -- the textbook
"world population treemap" is one `plugin="Treemap"` away from the pivot above.

```{.python file="examples/03_plugins.py"}
from __future__ import annotations

import plotly.express as px
from perspective import Server
from perspective.widget import PerspectiveWidget
from shiny.express import ui
from shinywidgets import render_perspective

ui.page_opts(title="Plugins", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])


@render_perspective
def grid():
    # Same data, same aggregation -- just a different plugin. Perspective
    # also ships X/Y Bar, X/Y Line, X/Y Scatter, Sunburst, Heatmap,
    # Candlestick, and OHLC; switch `plugin` to try any of them.
    table = Server().new_local_client().table(countries)
    return PerspectiveWidget(
        table,
        plugin="Treemap",
        # Without "columns", the Treemap sizes rectangles by the first
        # numeric column -- the auto-added pandas "index" -- instead of pop
        columns=["pop"],
        group_by=["continent", "country"],
        aggregates={"pop": "sum"},
    )
```

![A treemap plugin rendering the same gapminder data as nested rectangles sized by population, grouped by continent and country](img/plugins_treemap.webp)

### Computed columns with expressions

`expressions` adds columns computed in Perspective's own expression language (ExprTK-based; column names are
double-quoted). They stay live across pivots, filters, and streamed updates, since they're evaluated by the
table's query engine, not in Python.

```{.python file="examples/04_expressions.py"}
from __future__ import annotations

import plotly.express as px
from perspective import Server
from perspective.widget import PerspectiveWidget
from shiny.express import ui
from shinywidgets import render_perspective

ui.page_opts(title="Expressions", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])


@render_perspective
def grid():
    # Expressions add a computed column, written in Perspective's own
    # expression language (column names are double-quoted). It's evaluated
    # in the table's engine, so it stays live across pivots and updates.
    table = Server().new_local_client().table(countries)
    return PerspectiveWidget(
        table,
        columns=["country", "pop", "gdpPercap", "gdp_billions"],
        expressions={"gdp_billions": '("gdpPercap" * "pop") / 1000000000'},
    )
```

![A datagrid with a computed gdp_billions column added via an expression, alongside the country, population, and gdpPercap columns](img/expressions.webp)

## Reacting to interaction

Every `@render_perspective` output has methods, called *accessors*, that read back what the user built in the
settings panel: `grid.filter()` and `grid.view_config()`. Call one from any reactive context, the same way
you'd call `input.my_slider()`, and that context re-runs whenever the user changes their pivot, filter, or sort.

### A summary of what's visible

Let the user pivot and filter in the browser, then replay their `view_config()` against the table in Python to
compute something the viewer itself can't show -- here, an exact row/population count for whatever's currently
visible.

```{.python file="examples/10_linked_filtered_summary.py"}
from __future__ import annotations

import plotly.express as px
from shiny.express import render, ui
from shinywidgets import render_perspective

ui.page_opts(title="Filtered summary", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])

with ui.layout_columns(col_widths=[9, 3]):
    with ui.card(full_screen=True):

        @render_perspective
        def grid():
            return countries

    with ui.card():
        ui.card_header("Exactly what's visible")

        @render.text
        def total():
            # view_config() carries the pivot/group/filter the user set in
            # the browser; replay it server-side so the total always matches
            # the rows on screen. Drop "plugin": it's how rows are drawn,
            # not which ones.
            cfg = {k: v for k, v in grid.view_config().items() if k != "plugin"}
            view = grid.widget.table.view(**cfg)
            cols = view.to_columns()
            view.delete()
            if "__ROW_PATH__" in cols:
                # Grouped views put a grand total in the first row (its
                # __ROW_PATH__ is []); summing every row would double-count it.
                pop = cols["pop"][0]
                rows = len(cols["__ROW_PATH__"]) - 1
            else:
                pop = sum(cols.get("pop", []))
                rows = len(cols.get("country", cols.get("pop", [])))
            return f"{rows} rows\n{pop:,.0f} people"
```

Grouping by continent in the browser collapses the grid; the summary card still reports the correct total
population by reading the grouped view's total row, not summed from every displayed row:

![flat view, every country](img/filtered_summary_before.webp){fig-alt="A Perspective datagrid listing every country in a flat view, with 142 rows, beside a summary card reading 142 rows and 6,251,013,179 people."}
![grouped by continent, summary still correct](img/filtered_summary_after.webp){fig-alt="The same grid after grouping by continent, collapsed to one row per continent, with the summary card still reporting the correct total population."}

## Updating in place

Two ways to change what a viewer shows: re-run the render function (a full rebuild) or mutate `.widget` in
place (`.widget.update()`, `.widget.theme = ...`, etc.) from an effect. Prefer in-place updates whenever the
user has set up a pivot, filter, or sort they'd be annoyed to lose -- a re-render discards all of it and
rebuilds the viewer from scratch, re-sending Perspective's JS bundle in the process.

### Theme and other cosmetic traits

```{.python file="examples/09_update_in_place.py"}
from __future__ import annotations

import plotly.express as px
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_perspective

ui.page_opts(title="Update in place", fillable=True)
ui.input_dark_mode(id="mode")

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])


@render_perspective
def grid():
    return countries


@reactive.effect
def _sync_theme():
    # Setting a trait on .widget pushes it to the live viewer over its comm:
    # whatever pivot/sort/filter the user already set stays, and Perspective's
    # multi-megabyte ESM bundle isn't re-sent. Re-running grid() instead would
    # rebuild the viewer from scratch and lose both.
    grid.widget.theme = "Pro Dark" if input.mode() == "dark" else "Pro Light"
```

Toggling dark mode keeps the sort by `gdpPercap` the user already set:

![light theme, sorted by gdpPercap](img/update_in_place_before.webp){fig-alt="A Perspective datagrid in the light theme, sorted by gdpPercap with Norway, Kuwait, and Singapore at the top, under a sun icon theme toggle."}
![dark theme, same sort](img/update_in_place_after.webp){fig-alt="The same datagrid after switching to the dark theme, with the gdpPercap sort order unchanged."}

The same rule applies to data changes: `.widget.update(df)` appends or upserts rows into the existing table in
place; re-running the render function to "refresh the data" instead rebuilds the table (and viewer) from
scratch, discarding the user's pivot along with it.

### Streaming new rows

`table.update()` pushes new rows to every viewer attached to that table -- no re-render, no lost
pivot/sort/filter state. Pair it with `limit=` to cap the table at a rolling window so a long-running stream
doesn't grow without bound. (There's no live public market-data feed to pull from without an API key, so this
one synthesizes notional for a few real stock tickers.)

```{.python file="examples/05_streaming.py"}
from __future__ import annotations

import random

import pandas as pd
from perspective import Server
from perspective.widget import PerspectiveWidget
from shiny import reactive
from shiny.express import ui
from shinywidgets import render_perspective

ui.page_opts(title="Streaming", fillable=True)

SYMBOLS = ["AAPL", "MSFT", "GOOG"]


def make_rows(n: int, start: int) -> list[dict]:
    return [
        {
            "id": start + i,
            "symbol": random.choice(SYMBOLS),
            "notional": round(random.uniform(1_000, 50_000), 2),
        }
        for i in range(n)
    ]


@render_perspective
def grid():
    # `limit` keeps only the most recent 500 rows, so the table is a rolling
    # window no matter how long the stream runs.
    table = Server().new_local_client().table(pd.DataFrame(make_rows(20, 0)), limit=500)
    return PerspectiveWidget(
        table,
        plugin="Y Bar",
        columns=["notional"],  # otherwise the auto "index"/"id" columns plot too
        group_by=["symbol"],
        aggregates={"notional": "avg"},
    )


next_id = reactive.value(20)


@reactive.effect
def _stream():
    reactive.invalidate_later(0.5)
    with reactive.isolate():
        start = next_id.get()
    next_id.set(start + 5)
    # update() streams straight into every viewer attached to this table over
    # its comm -- no re-render, so any pivot/sort/filter the user set stays.
    grid.widget.update(make_rows(5, start))
```

![A bar chart plugin showing average notional per stock symbol, fed by a table streaming new rows every half second](img/streaming.webp)

### Saving and restoring a view

`PerspectiveWidget.save()` captures the *entire* config -- pivot, sort, filter, plugin, theme, `columns_config`,
everything -- as a plain dict; `restore(**cfg)` puts it back. Unlike `view_config()`, this round-trip includes
the cosmetic keys, so it's the right tool for a "save my view" / "load my view" feature rather than for driving
a computation.

```{.python file="examples/12_linked_save_restore.py"}
from __future__ import annotations

from typing import Any, Dict, Optional

import plotly.express as px
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_perspective

ui.page_opts(title="Save and restore a view", fillable=True)
ui.input_action_button("save", "Save this view")
ui.input_action_button("restore", "Restore saved view")

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])

saved_view: reactive.Value[Optional[Dict[str, Any]]] = reactive.value(None)


@render_perspective
def grid():
    return countries


@reactive.effect
@reactive.event(input.save)
def _():
    # .widget.save() captures the full viewer config -- pivot, sort, filter,
    # plugin, theme, columns_config, everything -- as a plain dict. Store it
    # anywhere: a reactive.value, a file, a database row.
    saved_view.set(grid.widget.save())


@reactive.effect
@reactive.event(input.restore)
def _():
    cfg = saved_view.get()
    if cfg is not None:
        grid.widget.restore(**cfg)
```

Pivoting by continent, saving, and resetting back to a flat grid, clicking "Restore saved view" returns exactly
the saved pivot:

![reset to a flat grid](img/save_restore_before.webp){fig-alt="A Perspective datagrid reset to a flat, ungrouped list of countries, beneath Save this view and Restore saved view buttons."}
![restored to the saved continent pivot](img/save_restore_after.webp){fig-alt="The same grid after clicking Restore saved view, grouped again by the continent pivot that was saved earlier."}

## Linking widgets

Put the two ideas together and a viewer can drive -- or share state with -- another widget.

### One table, two synced viewers

Perspective tables aren't tied to a single viewer. Build one table and hand it to two `PerspectiveWidget`s -- a
detail grid and a summary chart -- and both repaint whenever the table changes, with no extra wiring. Since
Shiny Express re-runs the whole script once per session, a table built at the top level (not inside a render
function) is already private to that session. Building the table with `index="country"` makes `update()` an
upsert: rows matching an existing key are revised in place instead of appended, which is the right shape for "a
few countries' estimates got revised," not just "new rows arrived."

```{.python file="examples/11_linked_shared_table.py"}
from __future__ import annotations

import plotly.express as px
from perspective import Server
from perspective.widget import PerspectiveWidget
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_perspective

ui.page_opts(title="One table, two views", fillable=True)
ui.input_action_button("revise", "Apply revised population estimates")

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])

# Express re-runs this whole script once per session, so a table built here
# at the top level is already private to this session -- no extra bookkeeping
# needed to share it between the two viewers below. `index="country"` makes
# update() upsert: matching rows are revised in place instead of appended.
table = Server().new_local_client().table(countries, index="country")


@reactive.effect
@reactive.event(input.revise)
def _():
    # A real-world update: a few countries get revised population figures.
    # Streams to both viewers below at once -- they share one table.
    table.update(
        [
            {"country": "China", "pop": 1_360_000_000},
            {"country": "India", "pop": 1_200_000_000},
            {"country": "Nigeria", "pop": 150_000_000},
        ]
    )


with ui.layout_columns():

    @render_perspective
    def datagrid():
        return PerspectiveWidget(table, plugin="Datagrid")

    @render_perspective
    def treemap():
        return PerspectiveWidget(
            table,
            plugin="Treemap",
            columns=["pop"],  # otherwise sizes by the auto "index" column
            group_by=["continent", "country"],
            aggregates={"pop": "sum"},
        )
```

Clicking "Apply revised population estimates" updates China/India/Nigeria's figures once; reading the table
*through the treemap's own connection* immediately shows China's revised number, confirming the two viewers
share one table, not just the same starting data:

![initial populations](img/shared_table_before.webp){fig-alt="Side-by-side datagrid and treemap views sharing one table, both showing the original, unrevised population figures"}
![revised populations, both views updated](img/shared_table_after.webp){fig-alt="The same side-by-side datagrid and treemap after applying the revised population estimates, with both views now showing the updated figures."}

### A filter drives a chart

`view_config()`/`filter()` aren't limited to driving other Perspective views -- replay them against the table
from any other output. Here a [plotly](../plotly/index.md) bar chart re-aggregates exactly the rows the user's
filter leaves visible in the grid. This one re-renders the chart on purpose: a different filter can change which
continents exist in the result, so there's no fixed set of traces to restyle.

```{.python file="examples/13_linked_crosswidget_chart.py"}
from __future__ import annotations

import pandas as pd
import plotly.express as px
from shiny.express import ui
from shinywidgets import render_perspective, render_plotly

ui.page_opts(title="Perspective filter -> plotly chart", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])

with ui.layout_columns():

    @render_perspective
    def grid():
        return countries

    @render_plotly
    def chart():
        # Replay the user's filter (set in the viewer's settings panel)
        # server-side and chart exactly those rows by continent. Drop
        # "group_by": the raw rows are re-aggregated here in pandas instead.
        cfg = {
            k: v
            for k, v in grid.view_config().items()
            if k not in ("plugin", "group_by")
        }
        view = grid.widget.table.view(**cfg)
        cols = view.to_columns()
        view.delete()
        df = pd.DataFrame({"continent": cols["continent"], "pop": cols["pop"]})
        totals = df.groupby("continent", as_index=False)["pop"].sum()
        return px.bar(
            totals, x="continent", y="pop", title="Population by continent (filtered)"
        )
```

Filtering the grid to Asia updates the plotly chart to a single bar at Asia's population:

![unfiltered, every continent charted](img/crosswidget_chart_before.webp){fig-alt="A Perspective datagrid of 142 countries beside a plotly bar chart titled Population by continent (filtered), with bars for all five continents and Asia tallest."}
![filtered to Asia, chart shows one bar](img/crosswidget_chart_after.webp){fig-alt="The same grid after filtering to Asia, with the plotly chart now showing a single bar at Asia's population."}

## Accessor reference

| Accessor | Returns | Before any interaction | Across re-render | Default rate policy |
|---|---|---|---|---|
| `filter()` | `List[list]`, e.g. `[["continent", "==", "Africa"]]` | seeded `[]` (never `None`) | re-seeded from the new viewer (starts `[]` unless the new widget is constructed with a filter) | none |
| `view_config()` | `Dict[str, Any]` with keys `plugin`, `columns`, `group_by`, `split_by`, `aggregates`, `sort`, `filter`, `expressions` | seeded at render (always a dict) | re-seeded from the new viewer's config | none |

Both hold the viewer's *current* configuration rather than reporting a one-off event, so reading them never
needs `req()` -- there's always a value, even before the user has touched anything. A re-render re-seeds each
one from the new viewer rather than carrying over the old viewer's values. Neither declares a default rate
limit, because settings-panel edits are discrete clicks and drags, not continuous streams like a map pan.

### filter()

`filter()` mirrors the viewer's **Where** clause as a plain list, exactly as `PerspectiveWidget.save()["filter"]`
would report it. Build the same filter server-side with `table.view(filter=grid.filter())`.

```{.python file="examples/06_filter_accessor.py"}
from __future__ import annotations

import plotly.express as px
from shiny.express import render, ui
from shinywidgets import render_perspective

ui.page_opts(title="filter() accessor", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])


@render_perspective
def grid():
    return countries


@render.code
def filter_state():
    # filter() seeds at [] and never goes None, so "no filter set" and
    # "nothing reported yet" are the same value -- no req()/not-ready
    # handling needed.
    return str(grid.filter())
```

Dragging the `continent` column into the viewer's **Where** field and picking a value updates `filter()`:

![no filter set](img/filter_before.webp){fig-alt="An unfiltered datagrid with the filter() accessor reading as an empty list"}
![filtered to continent == Africa](img/filter_after.webp){fig-alt="The same datagrid after filtering to continent equal to Africa, with the filter() accessor now listing that condition instead of an empty list."}

### view_config()

`view_config()` is the subset of `PerspectiveWidget.save()` that determines *which rows are shown*: pivoting,
splitting, aggregation, sort, filter, and expressions, plus `plugin` (which affects how they're drawn, not which
rows). Cosmetic state -- `theme`, `title`, `settings`, `plugin_config`, `columns_config` -- is deliberately
excluded, so opening the settings panel or switching themes doesn't invalidate anything that depends on it.

```{.python file="examples/07_view_config_accessor.py"}
from __future__ import annotations

import plotly.express as px
from shiny.express import render, ui
from shinywidgets import render_perspective

ui.page_opts(title="view_config() accessor", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])


@render_perspective
def grid():
    return countries


@render.code
def config_state():
    # The structural subset of the viewer's config: plugin, columns,
    # group_by, split_by, aggregates, sort, filter, expressions. Cosmetic
    # changes (opening settings, switching themes) don't fire this.
    cfg = grid.view_config()
    return "\n".join(f"{k}: {v}" for k, v in cfg.items())
```

Clicking the `gdpPercap` column header to sort by it updates `view_config()["sort"]`:

![unsorted](img/view_config_before.webp){fig-alt="An unsorted datagrid with the view_config() accessor's sort key reading as an empty list"}
![sorted by gdpPercap, descending](img/view_config_after.webp){fig-alt="The same datagrid after clicking the gdpPercap header to sort descending, with the sort key in view_config() now naming gdpPercap instead of an empty list."}

To reproduce the exact rows a `view_config()` represents, replay it against the table, dropping `plugin` (which
`Table.view()` doesn't accept):

```{.python file="examples/10_linked_filtered_summary.py"}
cfg = {k: v for k, v in grid.view_config().items() if k != "plugin"}
view = grid.widget.table.view(**cfg)
```

## Tuning accessors

### Reading on demand

Because `filter()` is live from the moment the viewer renders, you can read it the instant you need the value
-- in a download handler, a button click, a chat tool call -- with no reader warming it up first.

```{.python file="examples/15_export_filtered.py"}
from __future__ import annotations

import io

import pandas as pd
import plotly.express as px
from shiny.express import render, ui
from shinywidgets import render_perspective

ui.page_opts(title="Read on demand: export filtered rows", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])

with ui.layout_columns(col_widths=[9, 3]):
    with ui.card(full_screen=True):

        @render_perspective
        def grid():
            return countries

    with ui.card():
        ui.card_header("Export")
        ui.p("Filter the grid (drag a column into Where), then download -- no need to read filter() anywhere else first.")

        # filter() is live from the moment the viewer renders, whether or not
        # anything has read it yet, so this handler can read it cold, the
        # instant the user clicks download: no warm-up reader required.
        @render.download_button(filename="filtered_countries.csv", label="Download filtered rows as CSV")
        def download_csv():
            view = grid.widget.table.view(filter=grid.filter())
            cols = view.to_columns()
            view.delete()
            df = pd.DataFrame(cols).drop(columns=["index"], errors="ignore")
            buf = io.StringIO()
            df.to_csv(buf, index=False)
            yield buf.getvalue()
```

Filtering to `continent == "Africa"`, then downloading -- the exported CSV contains exactly the filtered rows,
read cold at click time:

![unfiltered, nothing downloaded yet](img/15_export_filtered_before.webp){fig-alt="A Perspective datagrid of 142 unfiltered rows beside an Export card with a Download filtered rows as CSV button that has not been used yet."}
![filtered to Africa, ready to download](img/15_export_filtered_after.webp){fig-alt="The same grid filtered to continent Africa, beside the Export card whose Download filtered rows as CSV button is now ready to use."}

### Beyond the accessors

Cosmetic traits aren't part of `view_config()`, but they're still ordinary ipywidgets traits: `theme`, `title`,
and `settings` (whether the settings panel is open) are the ones worth reading. `grid.read("theme")` is the
preferred way to read them -- it falls through to `reactive_read()` on the rendered widget for any name that
isn't a declared accessor, so there's one method to reach for regardless of which tier a given name falls into.

```{.python file="examples/08_reactive_read_theme.py"}
from __future__ import annotations

import plotly.express as px
from shiny.express import render, ui
from shinywidgets import render_perspective

ui.page_opts(title="Beyond the accessors: read()", fillable=True)

countries = px.data.gapminder().query("year == 2007 and continent == 'Europe'")


@render_perspective
def grid():
    return countries


@render.code
def cosmetic_state():
    # theme/title/settings don't change which rows are shown, so they're
    # outside view_config() -- read() falls through to reactive_read() on
    # the widget for any trait that isn't a declared accessor.
    return f"theme: {grid.read('theme')!r}\nsettings panel open: {grid.read('settings')}"
```

Closing the settings panel flips the `settings` trait:

![settings panel open, no theme read yet](img/reactive_read_before.webp){fig-alt="A Perspective datagrid of European countries with its settings panel open, above a printout reading theme: None and settings panel open: True."}
![settings panel closed, theme filled in](img/reactive_read_after.webp){fig-alt="The same grid with the settings panel closed, and the printout below now showing a theme value and the settings panel as no longer open."}

One quirk: right after a render, `grid.read("theme")` (equivalently, `reactive_read(grid.widget, "theme")`) can
briefly read `None`, before the browser's first sync sets it. The two named accessors don't have this problem
-- they seed with a real value (`[]` or the config dict) the moment they're attached. If you read `theme` at
startup, handle `None`.

### Rate limiting

Neither accessor declares a default rate policy, so reading `filter()` or `view_config()` is never debounced or
throttled out of the box -- appropriate, since settings-panel edits are discrete actions, not a continuous
stream of events like a map drag. The renderer still accepts `rate_policy=`/`rate_delay=` kwargs (e.g.
`@render_perspective(rate_policy="debounce", rate_delay=0.5)`), which apply uniformly to any `reactive_read()`
on the widget -- useful if your app reads a trait that *does* fire rapidly, but not needed for the two
accessors themselves.

## Large data

Perspective's whole design is built for this: your DataFrame crosses the wire once, as Arrow (not JSON), into
the browser's own WebAssembly query engine; every pivot, filter, and group-by after that runs instantly
client-side with no further round trip. `table.update()` (see ["Streaming new rows"](#streaming-new-rows)
above) pushes only new rows for a live feed, not a full resend. Perspective's own docs describe multi-million
row datasets as the normal case for its WASM engine. It's a loose fit for "only send what's visible" (the
*view* you interact with is cheap because it's local, not because less data was shipped) -- see
[Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data) for the three
approaches this roster uses.

## Layout and sizing

Perspective fills its container out of the box; a `ui.card(full_screen=True, height=...)` or an explicit
`output_widget(height=...)` both work with no extra configuration. The viewer sits a few pixels inside its
container (Perspective's own padding), which is visible at small sizes but not worth fighting.

```{.python file="examples/14_layout_sizing.py"}
from __future__ import annotations

import plotly.express as px
from shiny.express import ui
from shinywidgets import render_perspective

ui.page_opts(title="Layout and sizing", fillable=True)

countries = px.data.gapminder().query("year == 2007").drop(columns=["year", "iso_num"])

with ui.card(full_screen=True, height="400px"):

    @render_perspective
    def grid():
        return countries
```

![A datagrid filling its card container edge-to-edge with no extra layout configuration](img/layout_sizing.webp)

## Gotchas

- Every DataFrame coerced to a table gets a visible `index` column, which can show up as a spurious series in
  bar/treemap plugins unless you restrict `columns=`. Pass `columns=[...]` naming only the columns you want.
  Polars DataFrames don't have this problem.
- `table.replace(df)` raises an error for pandas, polars, and pyarrow DataFrames; only records, a dict of
  columns, or Arrow IPC bytes work. Use `.widget.clear()` followed by `.widget.update(df)` to swap out all rows
  instead.
- `widget.columns_config = {...}` from Python overwrites the whole dict, but the browser's settings panel
  merges a user's column-formatting change into the existing dict instead -- so `restore(columns_config={})`
  can't clear a column's settings. Reset a column's styling with an explicit new value, not an empty dict.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use Perspective:

::: {#gallery-apps}
:::

## Learn more

- [Perspective user guide](https://perspective-dev.github.io/guide/)
- [Perspective Python API reference](https://perspective-dev.github.io/guide/python/)
- [Perspective viewer attributes](https://perspective-dev.github.io/guide/viewer/) (plugins, `columns_config`, themes)
- [itables](../itables/index.md) and [reactable](../reactable/index.md) -- plain sortable/filterable tables, no pivoting
- [ipydatagrid](../ipydatagrid/index.md) -- Python supplies the exact rows, with cell-level selection
- [mosaic](../mosaic/index.md) and [quak](../quak/index.md) -- DuckDB-backed exploration of large tables
- [plotly](../plotly/index.md), used in this guide's linked-chart example
