---
title: ITables
decorator: render_itables
extra: shinywidgets[itables]
category: Tables & grids
upstream: https://itables.org
hero: img/gallery_showcase_gapminder_dashboard_after.webp
tagline: Turn a pandas or polars data frame into a searchable, sortable, exportable DataTable that drives the rest of your app.
accessors: [selected]
description: "Turn a pandas or polars data frame into a searchable, sortable, exportable DataTable that drives the rest of your app."
image: "img/gallery_showcase_gapminder_dashboard_after.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: itables
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[ITables](https://itables.org) wraps [DataTables](https://datatables.net) (the jQuery table library) for pandas
and polars, maintained by Marc Wouts. Return a data frame -- or an `itables.widget.ITable` built with options
like `select=True`, `buttons=[...]`, or `column_filters="header"` -- and `@render_itables` gives you a
searchable, sortable, exportable table, sized to fill its card.

![hero](img/gallery_showcase_gapminder_dashboard_after.webp)

*A table, a continent filter, and a plotly scatter plot, kept in sync by one selection. [Try the
app](gallery/showcase_gapminder_dashboard.py).*

## Installation

```sh
pip install 'shinywidgets[itables]'
```

This installs `itables[widget]` (itables plus anywidget, which the Shiny integration requires).

## Quick start

```{.python file="examples/01_quickstart.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="itables quickstart", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("142 countries, 2007 (click a row to select it)")

    @render_itables
    def table():
        return ITable(countries, select=True)
```

![quickstart](img/01_quickstart.webp)

Returning a data frame directly (no `ITable(...)`) also works, but `select=True` and every other itables option
require constructing an `ITable` explicitly.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_gapminder_dashboard_after.webp) A searchable table drives a linked plot and filter](gallery/showcase_gapminder_dashboard.py)
[![](img/12_selection_detail_card_after.webp) Click a row for its detail](examples/12_selection_detail_card.py)
[![](img/11_selection_updates_plot_after.webp) Highlight selected rows on a plot](examples/11_selection_updates_plot.py)
[![](img/14_filter_preserves_selection_after.webp) Filter the table, keep the selection](examples/14_filter_preserves_selection.py)
[![](img/13_update_in_place_after.webp) Shrink the table without resetting it](examples/13_update_in_place.py)
[![](img/15_export_selected_after.webp) Download just the selected rows](examples/15_export_selected.py)
[![](img/03_search_panes_after.webp) Facet-filter with SearchPanes](examples/03_search_panes.py)
[![](img/05_styling.webp) Color cells by value](examples/05_styling.py)
[![](img/06_pandas_styler.webp) Render a pandas Styler's gradient](examples/06_pandas_styler.py)
[![](img/04_buttons_export.webp) Export to CSV with one click](examples/04_buttons_export.py)
[![](img/gallery_template_table_as_input_after.webp) A table whose selection drives a summary](gallery/template_table_as_input.py)
[![](img/07_polars.webp) Select rows in a polars table](examples/07_polars.py)
:::

DataTables' full extension catalog -- SearchPanes, SearchBuilder, RowGroup, FixedColumns, and more -- works
through the same keyword options; see [itables.org](https://itables.org) for the complete list.

## Table features

Each of the following is a plain itables/DataTables option -- nothing Shiny-specific yet.

### Search and column filters

DataTables' global search box is on by default. Add `column_filters="header"` for a text input per column --
useful once a table has more than a handful of columns and a single search box starts returning too much.

```{.python file="examples/02_search_and_filters.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Search and column filters", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("Global search box (top right) plus a per-column filter row")

    @render_itables
    def table():
        # The global search box is on by default; column_filters adds one text
        # input per column, wired to DataTables' own column search.
        return ITable(countries, column_filters="header", select=True)
```

![search and filters](img/02_search_and_filters.webp)

### SearchPanes

For a categorical column, [SearchPanes](https://datatables.net/extensions/searchpanes/) draws a checkbox panel
with a live row count per value -- closer to a BI tool's filter pane than a text box.

```{.python file="examples/03_search_panes.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="SearchPanes", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("Check continents in the pane to filter the table")

    @render_itables
    def table():
        # SearchPanes draws a faceted filter panel (one pane per listed column,
        # with row counts) above the table; checking a value filters like a
        # column search would.
        return ITable(
            countries,
            layout={"top1": "searchPanes"},
            searchPanes={"layout": "columns-1", "columns": [1]},
            select=True,
        )
```

![Unfiltered](img/03_search_panes_before.webp)
![Asia checked](img/03_search_panes_after.webp)

### Export buttons

The [Buttons](https://datatables.net/extensions/buttons/) extension adds copy-to-clipboard and CSV/Excel export,
with no server round trip -- the browser already has the data.

```{.python file="examples/04_buttons_export.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Export buttons", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("Copy and CSV export, no server-side code required")

    @render_itables
    def table():
        return ITable(countries, buttons=["copyHtml5", "csvHtml5"], select=True)
```

![buttons](img/04_buttons_export.webp)

### Cell formatting and conditional styling

`columnDefs` accepts a DataTables `render` (reformat a cell's display value) or `createdCell` (restyle the `<td>`
after it's built) as a `JavascriptFunction`. This runs in the browser, so it costs nothing server-side and
applies as the user sorts, searches, and pages.

```{.python file="examples/05_styling.py"}
from __future__ import annotations

import plotly.express as px
from itables import JavascriptFunction
from itables.widget import ITable
from shiny.express import ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Cell formatting and styling", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("A formatted column and conditional cell colors")

    @render_itables
    def table():
        return ITable(
            countries,
            columnDefs=[
                {
                    # Format gdpPercap (column index 4) as currency on display,
                    # but keep the raw number for sorting/filtering.
                    "targets": [4],
                    "render": JavascriptFunction(
                        "function(data, type) {"
                        "  return type === 'display' "
                        "    ? '$' + Number(data).toLocaleString() : data;"
                        "}"
                    ),
                },
                {
                    # Color the life-expectancy cell by value. Without a
                    # `render` of its own, this column's cell data arrives as
                    # itables' own [display_string, raw_number] pair, not a
                    # plain number -- index into it rather than comparing it
                    # directly.
                    "targets": [2],
                    "createdCell": JavascriptFunction(
                        "function(td, data) {"
                        "  var v = Array.isArray(data) ? data[1] : data;"
                        "  td.style.color = v < 60 ? '#c0392b'"
                        "    : v >= 75 ? '#1e8449' : '';"
                        "}"
                    ),
                },
            ],
        )
```

![styling](img/05_styling.webp)

A numeric column with no `render` of its own hands `createdCell` itables' internal `[display_string,
raw_number]` pair rather than a plain number (a column with its own `render`, like `gdpPercap` above, isn't
affected). Comparing that pair directly (`data < 60`) always comes out false -- index into it (`data[1]`) as
shown above.

### pandas Styler, rendered as-is

Pass a `Styler` (e.g. from `.style.background_gradient()` or `.format()`) with `allow_html=True`, and itables
renders its computed HTML and inline styles unchanged -- gradients, bold, custom number formats, anything
`Styler` can produce. `allow_html=True` means the content is trusted; don't point it at user-supplied HTML.

```{.python file="examples/06_pandas_styler.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="pandas Styler", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("A pandas Styler's gradient and number format, rendered as-is")

    @render_itables
    def table():
        styler = (
            countries.style.background_gradient(subset=["lifeExp"], cmap="RdYlGn")
            .format({"lifeExp": "{:.1f}", "gdpPercap": "${:,.0f}", "pop": "{:,.0f}"})
        )
        # A Styler always carries HTML (its inline styles), so itables requires
        # an explicit opt-in to render it.
        return ITable(styler, allow_html=True, select=True)
```

![pandas styler](img/06_pandas_styler.webp)

### polars, unchanged

`ITable` accepts a polars `DataFrame` directly -- no conversion to pandas. `selected()` still returns plain
positions, so index the polars frame the usual way (`pl_df[rows]`):

```{.python file="examples/07_polars.py"}
from __future__ import annotations

import plotly.express as px
import polars as pl
from itables.widget import ITable
from shiny.express import render, ui
from shinywidgets import render_itables

countries = pl.from_pandas(
    px.data.gapminder()
    .query("year == 2007")[["country", "continent", "lifeExp", "pop", "gdpPercap"]]
    .reset_index(drop=True)
)

ui.page_opts(title="polars", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables
        def table():
            # itables accepts a polars DataFrame directly; no pandas conversion
            return ITable(countries, select=True)

    with ui.card():
        ui.card_header("Selected rows (polars indexing)")

        @render.data_frame
        def selected():
            return countries[table.selected()]
```

![polars](img/07_polars.webp)

## Reacting to interaction

Every `@render_itables` output has one accessor, `table.selected()`, a list of the positions the user has
clicked. Call it from any reactive context, the same way you'd call `input.my_slider()`, and that context
re-runs whenever the selection changes.

### Click a row for detail

```{.python file="examples/12_selection_detail_card.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import render, ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Click row for detail", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables
        def table():
            return ITable(countries, select=True)

    with ui.card():
        ui.card_header("Detail")

        @render.ui
        def detail():
            rows = table.selected()
            if not rows:
                return ui.p("Click a row to see its detail.")
            row = countries.iloc[rows[-1]]
            return ui.TagList(
                ui.h5(row["country"]),
                ui.p(f"Continent: {row['continent']}"),
                ui.p(f"Life expectancy: {row['lifeExp']:.1f} years"),
                ui.p(f"Population: {row['pop']:,}"),
                ui.p(f"GDP per capita: ${row['gdpPercap']:,.0f}"),
            )
```

![Nothing selected yet](img/12_selection_detail_card_before.webp)
![Row clicked, detail shown](img/12_selection_detail_card_after.webp)

A single `@render.ui` reading `table.selected()` is enough for a master-detail layout -- handle the "nothing
selected yet" case explicitly, since that's the state on first load.

## Updating in place

A re-render (returning a new value from the decorated function) is the simplest way to reflect a changed
input, but it rebuilds the DataTables instance from scratch: sort, search, scroll position, and selection all
reset. For everything else -- selecting rows programmatically, swapping in new data, filtering without losing
the selection -- update `table.widget` in place from a `@reactive.effect` instead.

### Selecting rows programmatically

Set `.selected_rows` directly for the same effect as a click:

```{.python file="examples/10_programmatic_selection.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Select from Python", fillable=True)

ui.input_action_button("top5", "Select the 5 most populous")

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables
        def table():
            return ITable(countries, select=True)

    with ui.card():
        ui.card_header("Selected")

        @render.data_frame
        def selected():
            return countries.iloc[table.selected()]


@reactive.effect
@reactive.event(input.top5)
def _select_top5():
    # Setting .selected_rows on the widget highlights those rows in the
    # browser immediately, exactly as if the user had clicked them -- no
    # re-render, so sort/search/scroll state is untouched.
    top5 = countries.nlargest(5, "pop").index.tolist()
    table.widget.selected_rows = top5
```

![Before clicking Select](img/10_programmatic_selection_before.webp)
![Top 5 selected programmatically](img/10_programmatic_selection_after.webp)

### Swapping the data

`.widget.update(df, **options)` updates in place rather than tearing down and rebuilding the DataTables
instance a re-render would cause -- the browser never re-fetches itables' JS bundle, and anything the update
doesn't touch (sort column, scroll position) survives:

```{.python file="examples/13_update_in_place.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Update in place", fillable=True)

ui.input_action_button("shrink", "Keep only the 10 most populous")

with ui.card(full_screen=True):

    @render_itables
    def table():
        return ITable(countries, select=True, buttons=["copyHtml5"])


@reactive.effect
@reactive.event(input.shrink)
def _shrink():
    top10 = countries.nlargest(10, "pop")
    # Re-passing `buttons` matters: .update(df) without it silently drops the
    # button row (and any columnDefs) that the original ITable(...) call set.
    table.widget.update(top10, buttons=["copyHtml5"])
```

![Before shrinking](img/13_update_in_place_before.webp)
![Shrunk to the 10 most populous](img/13_update_in_place_after.webp)

### Filtering, with the selection preserved

Positions survive a filter only if you remap them by a stable key:

```{.python file="examples/14_filter_preserves_selection.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny import reactive, req
from shiny.express import input, render, ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)
continents = ["All", *sorted(countries["continent"].unique())]

TABLE_OPTS = {"select": True, "buttons": ["copyHtml5"]}

ui.page_opts(title="Filter keeps the selection", fillable=True)

ui.input_select("continent", "Continent", continents)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables
        def table():
            return ITable(countries, **TABLE_OPTS)

    with ui.card():
        ui.card_header("Still selected after filtering")

        @render.data_frame
        def selected():
            return current_rows().iloc[table.selected()]


# The current (possibly continent-filtered) rows. Positions from
# table.selected() are only meaningful against whatever data frame is
# currently shown, so track it here (ITable.update(df) doesn't expose its
# current data frame for reading it back).
current_rows = reactive.value(countries)


@reactive.effect
def _filter():
    continent = input.continent()
    req(table.widget)
    with reactive.isolate():
        shown = (
            countries
            if continent == "All"
            else countries[countries["continent"] == continent]
        )
        # Positions are into `shown`, so re-map the current selection by a
        # stable key (country name) instead of keeping the old positions,
        # which would now point at different rows (or be out of range).
        kept = set(current_rows().iloc[table.selected()]["country"])
        remapped = [i for i, c in enumerate(shown["country"]) if c in kept]
        table.widget.update(shown, selected_rows=remapped, **TABLE_OPTS)
        current_rows.set(shown)
```

![All continents, Albania and Australia selected](img/14_filter_preserves_selection_before.webp)
![Filtered to Europe, Albania still selected](img/14_filter_preserves_selection_after.webp)

## Linking widgets

Put the accessor together with another widget's own update-in-place trick, and the table can drive it
directly.

### Selection highlights a plot

Read `table.selected()` in an effect and write the result into another widget's trait, inside
`reactive.isolate()` so the write doesn't re-trigger the effect:

```{.python file="examples/11_selection_updates_plot.py"}
from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
from itables.widget import ITable
from shiny import reactive
from shiny.express import ui
from shinywidgets import render_itables, render_plotly

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Selection highlights a plot", fillable=True)

with ui.layout_columns(col_widths=[6, 6]):
    with ui.card(full_screen=True):
        ui.card_header("Select rows here")

        @render_itables
        def table():
            return ITable(countries, select=True)

    with ui.card(full_screen=True):
        ui.card_header("...to highlight them here")

        @render_plotly
        def scatter():
            fig = go.FigureWidget(
                go.Scatter(
                    x=countries["gdpPercap"],
                    y=countries["lifeExp"],
                    mode="markers",
                    marker={"color": "#bbb", "size": 8},
                    text=countries["country"],
                )
            )
            fig.update_xaxes(type="log", title="GDP per capita")
            fig.update_yaxes(title="Life expectancy")
            return fig


@reactive.effect
def _highlight_selection():
    selected = set(table.selected())
    with reactive.isolate():
        # In place: the scatter keeps its zoom/pan state across selections,
        # instead of rebuilding (and resending) the whole figure.
        scatter.widget.data[0].marker.color = [
            "#e41a1c" if i in selected else "#bbb" for i in range(len(countries))
        ]
```

![No rows selected](img/11_selection_updates_plot_before.webp)
![Selected countries highlighted on the plot](img/11_selection_updates_plot_after.webp)

*(Pairs well with [plotly](../plotly/index.md); the same pattern works with any renderer whose widget exposes a
settable trait.)*

## Accessor reference

| Accessor | Returns | Before any interaction | Across a re-render | Default rate policy |
|---|---|---|---|---|
| `selected()` | `list[int]` | seeded `[]` (the widget's initial `selected_rows` trait) | re-seeded from the new table (starts `[]` unless the new `ITable(...)` is constructed with `selected_rows=` set) | none -- fires once per click |

### `selected()`

Positions are into the table's **data**, not its current display: they survive sorting, searching, and paging.
They don't survive the data itself changing, in either of the two ways it can: a **re-render** (a new
`ITable(...)` from the decorated function) resets `selected()` to the new table's own selection (`[]` unless
you set one), so there's no stale-position risk there; `.widget.update(df)` (in place, same widget) is the risky
one -- the *old* positions carry over unchanged, now pointing into the *new* frame, which silently selects the
wrong rows if the position happens to still be in range. If your table's data can change, track selections by a
stable key (an ID column) instead of trusting the raw position across the change -- see [Filtering, with the
selection preserved](#filtering-with-the-selection-preserved) for the pattern.

```{.python file="examples/08_selected_rows_accessor.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny.express import render, ui
from shinywidgets import render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="selected()", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables
        def table():
            return ITable(countries, select=True)

    with ui.card():
        ui.card_header("table.selected()")

        @render.code
        def rows():
            return str(table.selected())

        @render.data_frame
        def selected():
            # Positions are into the data, not the display: they survive
            # sorting and searching.
            return countries.iloc[table.selected()]
```

Click two rows, then sort by life expectancy and click the new first row -- the position tracks the row, not
the screen location:

![Before sorting](img/08_selected_rows_accessor_before.webp)
![Sorted by life expectancy, new row clicked](img/08_selected_rows_accessor_after.webp)

## Tuning accessors

### Reading on demand

`selected()` is live from the moment the table renders, whether or not anything has read it yet. So you can
leave it unread until a button click or a download handler needs it -- the rows the user selected earlier
aren't lost:

```{.python file="examples/15_export_selected.py"}
import io

import plotly.express as px
from itables.widget import ITable
from shiny.express import render, ui
from shinywidgets import render_itables

ui.page_opts(title="Read on demand: export selected rows", fillable=True)

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables
        def table():
            return ITable(countries, select=True)

    with ui.card():
        ui.card_header("Export")
        ui.p("Click some rows, then download -- no need to read selected() anywhere else first.")

        # selected() is live from the moment the table renders, whether
        # or not anything has read it yet, so this handler can read it cold,
        # the instant the user clicks download: no warm-up reader required.
        @render.download_button(filename="selected_countries.csv", label="Download selected as CSV")
        def download_csv():
            rows = table.selected()
            buf = io.StringIO()
            countries.iloc[rows].to_csv(buf, index=False)
            yield buf.getvalue()
```

![Albania and Argentina selected](img/15_export_selected_before.webp)
![Downloaded CSV, two rows](img/15_export_selected_after.webp)

### Rate limiting

```{.python file="examples/09_rate_limiting.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from shiny import reactive, req
from shiny.express import render, ui
from shinywidgets import reactive_read, render_itables

countries = px.data.gapminder().query("year == 2007")[
    ["country", "continent", "lifeExp", "pop", "gdpPercap"]
].reset_index(drop=True)

ui.page_opts(title="Rate limiting", fillable=True)

# selected() fires once per click, not a continuous stream, so there's
# nothing to smooth there: rate_policy/rate_delay has no effect on it. They
# rate-limit reactive_read() on the widget instead -- useful if several rapid
# clicks (e.g. shift-click across many rows) would otherwise each trigger an
# expensive recompute.
with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_itables(rate_policy="debounce", rate_delay=1)
        def table():
            return ITable(countries, select=True)

    with ui.card():
        ui.card_header("Fires per click")
        accessor_count = reactive.value(0)
        read_count = reactive.value(0)

        @reactive.effect
        def _count_accessor():
            table.selected()
            with reactive.isolate():
                accessor_count.set(accessor_count() + 1)

        @reactive.effect
        def _count_reactive_read():
            req(table.widget)
            reactive_read(table.widget, "selected_rows")
            with reactive.isolate():
                read_count.set(read_count() + 1)

        @render.code
        def counts():
            return (
                f"table.selected(): {accessor_count()}\n"
                f"reactive_read() debounced 1s: {read_count()}"
            )
```

A burst of clicks: the accessor-driven counter climbs with every click, while the debounced `reactive_read()`
counter is still waiting out the window; once the window elapses, it catches up in a single step:

![Mid-burst, debounce still waiting](img/09_rate_limiting_during.webp)
![Debounce caught up](img/09_rate_limiting_after.webp)

### `.read()`

`table.read("selected_rows")` (or `reactive_read(table.widget, "selected_rows")`) returns the same value as
`table.selected()`, but follows the rate policy above instead of firing on every click. `ITable` has little
else worth reading reactively: `caption` and the DataTables options are write-only (set from Python, never read
back), and the data itself isn't a trait at all.

## Large data

itables is client-side: the whole frame is serialized to the browser up front. **`maxBytes`** (64 KB by
default, measured after JSON-encoding) downsamples anything larger and shows a note in the info line; pass
`maxBytes=0` to send everything, but expect tens of thousands of rows to take seconds to first paint -- see
[ITables vs. `render.data_frame`](#itables-vs-renderdata_frame) below. This is the "only send what's visible"
approach from [Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data):
downsampling keeps the *initial* payload bounded, but it isn't a virtualized grid -- for real scale, prefer
`render.DataGrid`/`DataTable` (virtualized, 100k+ rows smoothly) or
[ipydatagrid](../ipydatagrid/index.md#large-data)'s `StreamingDataGrid`.

## Layout and sizing

In a filling layout (the default), the table fills its container: a flex layout keeps the search box, column
filters, and footer fixed while the row area scrolls. This needs DataTables' own scrolling body, so
`render_itables` defaults `scrollY="100%"` unless you set `scrollY` yourself.

Give the output **at least ~350px** of height: at 200px, the search box and footer alone eat
most of the budget and the scrolling row area shrinks to a sliver (one row, mostly clipped); at 350px there's
room for roughly five rows before scrolling kicks in. `height=` on `@render_itables` (or `output_widget(...,
height=...)`) opts out of filling and uses that height as a fixed size with its own internal scroll, the same as
other `shinywidgets` renderers.

`full_screen=True` on the containing card works as expected; the table re-measures on resize. `buttons` and
`column_filters="header"` each add a row of controls, which eats into the same fixed height budget -- account
for that if you also set a short explicit height.

## Gotchas

- **A plain `@render_widget` works too.** `@render_widget` returning an `ITable` gets the same fill defaults
  and compatibility fixes as `@render_itables`; use `@render_itables` for the typed `.selected()` accessor and
  the narrower `ImportError` message.
- **No jQuery conflicts.** itables' bundled jQuery doesn't clash with Shiny's/bslib's own; JS option recipes
  that rely on DataTables' jQuery plugin (`$.fn.dataTable.render.number(...)` and friends) work as written.
- **Dark mode just works.** `ui.input_dark_mode()` needs no extra configuration.

## ITables vs. `render.data_frame`

Both render a data frame as an interactive table; the difference is in what the table is *for*.

| | ITables (`@render_itables`) | Shiny `render.DataGrid` / `render.DataTable` |
|---|---|---|
| Scale | Whole frame shipped to the browser; downsamples past ~64KB by default | Virtualized: renders only visible rows, handles 100k+ rows smoothly |
| Selection | Row(s), via click/Ctrl/Shift | Row, column, cell, or rectangular region |
| Editing | No | `editable=True`, cell-level |
| Search | Global search box + optional per-column filters/SearchPanes, built in | `filters=True` for per-column text filters; no global search box |
| Styling | DataTables `columnDefs`/CSS (JS), or a rendered pandas `Styler` | Python `styles=` callable -- no JS required |
| Export | `buttons=[...]` (copy, CSV, Excel, print) built in | None built in |
| Extras | SearchPanes, RowGroup, FixedColumns, and the rest of the DataTables extension catalog | None of that catalog; zero extra JS dependency |
| Dark mode | Follows `ui.input_dark_mode()` | Native (it's a Shiny/bslib component) |

Choose ITables when you want the DataTables feature set -- global search, export buttons, SearchPanes, a
Jupyter-familiar look -- and your data comfortably fits in the browser. Choose `render.DataGrid`/`DataTable`
for large data, cell editing, or finer-grained selection, with no extra dependency.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use itables:

::: {#gallery-apps}
:::

## Learn more

- [itables.org](https://itables.org) -- the full options reference, including every DataTables extension
  itables bundles (SearchPanes, SearchBuilder, RowGroup, FixedColumns, KeyTable, and more).
- [itables.org: Shiny](https://mwouts.github.io/itables/shiny.html) -- upstream's own Shiny notes.
- [DataTables](https://datatables.net) -- the underlying jQuery table library, for option names and extension
  docs that itables passes through.
- Related guides: [ipydatagrid](../ipydatagrid/index.md) for cell-block selection, in-cell bars, and editable
  cells; [reactable](../reactable/index.md) for a lighter, theming-focused alternative;
  [perspective](../perspective/index.md) for pivot/BI-style exploration over very large data.
