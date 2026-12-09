---
title: reactable
pagetitle: "reactable in Shiny for Python"
decorator: render_reactable
extra: shinywidgets[reactable]
category: Tables & grids
upstream: https://machow.github.io/reactable-py/
hero: img/05_custom_cells.webp
tagline: A polished, R-reactable-style data table -- sorting, filtering, grouping/aggregation, expandable details, and custom cell renderers -- with zero round-trips for interaction.
accessors: [selected, page, sorted, filtered, search]
description: "A polished, R-reactable-style data table -- sorting, filtering, grouping/aggregation, expandable details, and custom cell renderers -- with zero round-trips for interaction."
image: "img/05_custom_cells.webp"
---

[reactable](https://machow.github.io/reactable-py/) (reactable-py) is the Python port of R's
[reactable](https://glin.github.io/reactable/) package: a polished React table with sorting, per-column and
global filtering, searching, pagination, row selection, grouping with aggregation, expandable detail rows,
column groups, footers, and themes -- all client-side, so interacting with the table never round-trips to the
server. Five accessors -- `.selected()`, `.page()`, `.sorted()`, `.filtered()`, and `.search()` -- read the
table's live state back into Python.

![A reactable table with an MPG (city) column rendered as in-cell blue bar charts, built with one JS cell renderer function](img/05_custom_cells.webp)

*An in-cell bar chart, built from one JS cell renderer. [Try the app](examples/05_custom_cells.py).*

## Installation

```sh
pip install 'shinywidgets[reactable]'
```

## Quick start

```{.python file="examples/01_quickstart.py"}
from reactable import ColFormat, Column, Reactable
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="reactable + shinywidgets", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "type", "price", "mpg_city"]]

with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars,
            columns={"price": Column(format=ColFormat(prefix="$", digits=1))},
            searchable=True,
            filterable=True,
            highlight=True,
            striped=True,
        )
```

![A searchable, filterable reactable table of 93 cars with price formatted as currency and striped, highlighted rows](img/01_quickstart.webp)

`reactable.data.cars_93` ships with the package (a copy of R's `MASS::Cars93`); any pandas or polars DataFrame
works the same way.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_cars_dashboard_flat.webp) A dashboard: filter, group, select, search](gallery/showcase_cars_dashboard.py)
[![](img/05_custom_cells.webp) An in-cell bar chart, no extra library](examples/05_custom_cells.py)
[![](img/03_grouping.webp) Group and aggregate by manufacturer](examples/03_grouping.py)
[![](img/14_selection_to_detail_after.webp) Click a row for its detail](examples/14_selection_to_detail.py)
[![](img/15_search_to_chart_after.webp) Search drives a bar chart](examples/15_search_to_chart.py)
[![](img/04_expandable_details.webp) Expand a row for more detail](examples/04_expandable_details.py)
[![](img/07_column_groups_footers.webp) Column groups with a footer summary](examples/07_column_groups_footers.py)
[![](img/06_theming.webp) Theme colors, borders, and header style](examples/06_theming.py)
[![](img/17_export_selected_after.webp) Download just the selected rows](examples/17_export_selected.py)
[![](img/gallery_template_filterable_table_after.webp) A filterable table with a selection summary](gallery/template_filterable_table.py)
[![](img/02_formatting_styling.webp) Currency formatting and conditional color](examples/02_formatting_styling.py)
[![](img/13_update_data_after.webp) Update values without resetting the sort](examples/13_update_data.py)
:::

## Table features

Each of the following is a plain reactable option -- nothing Shiny-specific yet.

### Formatting and conditional styling

`ColFormat` handles currency, percent, dates, and digit rounding declaratively. A `Column(style=...)` callback
gets a `CellInfo(value, row_index, column_name)` per cell and returns a CSS dict, which is the usual way to
highlight values without writing a custom cell renderer.

```{.python file="examples/02_formatting_styling.py"}
from reactable import CellInfo, ColFormat, Column, Reactable
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="Formatting and conditional styling", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "price", "mpg_city"]]


def mpg_style(info: CellInfo) -> dict[str, str]:
    if info.value >= 25:
        return {"color": "#1a7f37", "fontWeight": "600"}
    if info.value <= 18:
        return {"color": "#cf222e", "fontWeight": "600"}
    return {}


with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars,
            columns={
                "price": Column(name="Price", format=ColFormat(prefix="$", digits=1)),
                "mpg_city": Column(name="MPG (city)", style=mpg_style),
            },
            highlight=True,
        )
```

![The cars table with price shown as currency and MPG (city) values colored green or red based on a threshold](img/02_formatting_styling.webp)

### Grouping and aggregation

Set `group_by` on the table and `aggregate=` on each column you want summarized; groups collapse to one row
with an expander.

```{.python file="examples/03_grouping.py"}
from reactable import JS, ColFormat, Column, Reactable
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="Grouping and aggregation", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "type", "price", "mpg_city"]]

# aggregate="mean" (and "sum"/"median") silently renders blank cells with a
# pandas DataFrame -- reactable-py's pandas column-type detection always
# reports "UNKNOWN" instead of "numeric", and those three aggregators only
# run for numeric-typed columns. A JS aggregate function sidesteps it.
mean_js = JS("values => values.reduce((a, b) => a + b, 0) / values.length")

with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars,
            columns={
                "price": Column(
                    name="Avg. price",
                    aggregate=mean_js,
                    format=ColFormat(prefix="$", digits=1),
                ),
                "mpg_city": Column(name="Avg. MPG", aggregate=mean_js, format=ColFormat(digits=1)),
                "model": Column(name="# models", aggregate="count"),
            },
            group_by=["manufacturer"],
            default_expanded=False,
        )
```

![grouping and aggregation, expanded](img/03_grouping.webp)

### Expandable row details

A `details=Column(details=fn, html=True)` adds an expander column; `fn` receives a `RowInfo` and returns an HTML
string rendered into the expanded panel.

```{.python file="examples/04_expandable_details.py"}
from reactable import Column, Reactable, RowInfo
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="Expandable row details", fillable=True)

cars = cars_93.to_pandas()[
    ["manufacturer", "model", "price", "horsepower", "passengers", "origin"]
]


def row_detail(row: RowInfo) -> str:
    car = cars.iloc[row.row_index]
    return (
        "<div style='padding:8px 16px'>"
        f"<b>{car.manufacturer} {car.model}</b> &mdash; "
        f"{car.horsepower} hp, seats {car.passengers}, built in {car.origin}."
        "</div>"
    )


with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars[["manufacturer", "model", "price"]],
            # The details column needs its own `html=True` to render markup
            # instead of escaping it as text.
            details=Column(details=row_detail, html=True),
            highlight=True,
        )
```

![Two expanded rows showing an HTML detail panel below each, giving the car's horsepower, seats, and country of origin](img/04_expandable_details.webp)

Without `html=True` on the details column, the markup renders as literal escaped text.

### Custom cell renderers

A `JS()` cell function gets a `cellInfo` with `.value`, `.row_index`, and `.column_name`, and returns an HTML
string -- enough for an in-cell bar chart with no extra library.

```{.python file="examples/05_custom_cells.py"}
from reactable import JS, Column, Reactable
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="Custom JS cell renderer", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "mpg_city"]].head(12)

bar_cell = JS(
    "function(cellInfo) {"
    "  const pct = Math.round((cellInfo.value / 35) * 100);"
    "  return ("
    "    '<div style=\"background:#e8f0fe;border-radius:3px\">' +"
    "    '<div style=\"background:#1a73e8;color:white;padding:2px 6px;'"
    "    + 'border-radius:3px;width:' + pct + '%;white-space:nowrap\">' +"
    "    cellInfo.value + '</div></div>'"
    "  );"
    "}"
)

with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars,
            columns={"mpg_city": Column(name="MPG (city)", cell=bar_cell, html=True)},
            pagination=False,
        )
```

![custom JS cell renderer](img/05_custom_cells.webp)

A `cell=` can also be a plain Python function (receiving a `CellInfo` and returning an HTML string), computed
once server-side when the table renders -- useful when the logic needs data that isn't in the row itself.

### Theming

`Theme(...)` sets colors, borders, and per-part CSS (header, striping, pagination) without touching a
stylesheet.

```{.python file="examples/06_theming.py"}
from reactable import ColFormat, Column, Reactable, Theme
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="Theming", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "price", "mpg_city"]]

theme = Theme(
    color="#1b1f23",
    background_color="#ffffff",
    border_color="#d0d7de",
    striped_color="#f6f8fa",
    highlight_color="#eef3ff",
    header_style={"background": "#24292f", "color": "white"},
)

with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars,
            columns={"price": Column(format=ColFormat(prefix="$", digits=1))},
            theme=theme,
            striped=True,
            highlight=True,
            bordered=True,
        )
```

![The same cars table restyled with a custom theme: a dark header bar, striped rows, and a bordered layout](img/06_theming.webp)

### Column groups and footers

`column_groups=[ColGroup(...)]` spans a header over several columns; `Column(footer=...)` computes a summary
row from a `ColInfo(values, name)`.

```{.python file="examples/07_column_groups_footers.py"}
from reactable import ColFormat, ColGroup, Column, Reactable
from reactable.data import cars_93
from shiny.express import ui
from shinywidgets import render_reactable

ui.page_opts(title="Column groups and footers", fillable=True)

cars = cars_93.to_pandas()[
    ["manufacturer", "model", "min_price", "price", "max_price", "mpg_city"]
]


def avg_footer(info) -> str:
    return f"${sum(info.values) / len(info.values):.1f}"


with ui.card(full_screen=True):

    @render_reactable
    def tbl():
        return Reactable(
            cars,
            columns={
                "min_price": Column(name="Min", format=ColFormat(prefix="$", digits=1)),
                "price": Column(
                    name="Avg",
                    format=ColFormat(prefix="$", digits=1),
                    footer=avg_footer,
                ),
                "max_price": Column(name="Max", format=ColFormat(prefix="$", digits=1)),
            },
            column_groups=[ColGroup(name="Price ($1000s)", columns=["min_price", "price", "max_price"])],
            pagination=False,
        )
```

![column groups and footers](img/07_column_groups_footers.webp)

(`avg_footer` uses `info.values` -- the column's full, unfiltered data -- rather than `aggregate=`, which is
group-row-only and hits the same numeric-type gotcha noted above.)

## Reacting to interaction

Every `@render_reactable` output has methods, called *accessors*, that report what the user did:
`tbl.selected()`, `tbl.search()`, and [more](#accessor-reference). Call one from any reactive context, the same
way you'd call `input.my_slider()`, and that context re-runs whenever the user does it again. Reading an
accessor is free until you do it: nothing is sent to the server, and nothing is computed client-side beyond
what the table already tracks, until the first time you read one.

### Click a row for detail

`selected()` gives positions in the currently-rendered data, so `df.iloc[rows]` gets you the selected records.
`on_click="select"` lets a row click toggle selection (in addition to the checkbox).

```{.python file="examples/14_selection_to_detail.py"}
from reactable import ColFormat, Column, Reactable
from reactable.data import cars_93
from shiny import req
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="Selection drives a detail card", fillable=True)

cars = cars_93.to_pandas()[
    ["manufacturer", "model", "price", "horsepower", "mpg_city", "passengers"]
]

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(
                cars,
                selection="single",
                on_click="select",
                columns={"price": Column(format=ColFormat(prefix="$", digits=1))},
                default_page_size=8,
            )

    with ui.card():
        ui.card_header("Selected car")

        @render.ui
        def detail():
            rows = tbl.selected()
            req(len(rows) > 0)
            car = cars.iloc[rows[0]]
            return ui.TagList(
                ui.h5(f"{car.manufacturer} {car.model}"),
                ui.p(f"${car.price}k, {car.horsepower} hp, {car.mpg_city} mpg city"),
                ui.p(f"Seats {car.passengers}"),
            )
```

![a row clicked, detail card shown](img/14_selection_to_detail_after.webp)

### Search drives a chart

`search()` and `filtered()` report the *query*, not the result set, so showing "what's visible" elsewhere means
reproducing reactable's matching (case-insensitive substring, across every column's stringified value) in
pandas.

```{.python file="examples/15_search_to_chart.py"}
import matplotlib.pyplot as plt
from reactable import Reactable
from reactable.data import cars_93
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="search() drives a chart", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "type", "price"]]


def visible_rows():
    # search()/filtered() report the *query*, not the matching rows, so
    # showing "what's visible" elsewhere means reproducing reactable's
    # search (case-insensitive substring, any column) in pandas.
    query = tbl.search().lower()
    if not query:
        return cars
    hit = cars.astype(str).apply(lambda col: col.str.lower().str.contains(query))
    return cars[hit.any(axis=1)]


with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(cars, searchable=True, default_page_size=8)

    with ui.card():
        ui.card_header("Visible rows, by type")

        @render.plot
        def chart():
            counts = visible_rows()["type"].value_counts()
            fig, ax = plt.subplots()
            counts.plot.barh(ax=ax)
            ax.set_xlabel("rows")
            return fig
```

![unfiltered](img/15_search_to_chart_before.webp){fig-alt="The full cars table next to a bar chart of visible rows by type, before any search is typed"}
![searched "chevrolet"](img/15_search_to_chart_after.webp){fig-alt="After searching for chevrolet, the table shows only Chevrolet models and the bar chart redraws to match"}

## Updating in place

Two ways to change a rendered table: **re-render** (have the render function depend on a reactive and return a
new `Reactable`) or **update `.widget.props` in place** inside a `@reactive.effect`. Re-rendering is simplest
and always correct -- it creates a fresh widget, so the user's sort, filter, page, and selection reset to the
table's defaults, matching ordinary Shiny semantics.

Updating `.widget.props` in place is cheaper (no new widget, no re-sent dependencies) and, for non-data props
like `defaultPageSize`, is the documented pattern:

```{.python file="examples/12_inplace_props.py"}
@reactive.effect
def _():
    # A non-data prop updates the mounted widget directly: no re-render,
    # no re-sent JS bundle, and any sort/filter/selection stays intact.
    w = tbl.widget
    if w is not None:
        w.props = {**w.props, "defaultPageSize": input.page_size()}
```

![page size at its default](img/12_inplace_props_before.webp){fig-alt="A reactable table of car manufacturers, models and prices, showing 6 rows per page with a Rows per page slider set to 6 above it"}
![page size dragged to 15](img/12_inplace_props_after.webp){fig-alt="The same table after dragging the Rows per page slider to 15, so each page now shows more rows"}

The same pattern updates the table's **data**, not just its non-data props. Reassign `.widget.props` with a new
`"data"` entry -- mutating `.widget.props["data"]` in place without reassigning the dict never syncs -- and the
table refreshes while the user's current sort, filter, page, and selection stay put, because it's still the
same widget instance:

```{.python file="examples/13_update_data.py"}
@reactive.effect
@reactive.event(input.inplace)
def _():
    w = tbl.widget
    if w is None:
        return
    prices = [round(p, 1) for p in cars["price"] * random.uniform(0.8, 1.2)]
    # Reassigning `props["data"]` (not mutating the dict in place)
    # refreshes the table and keeps the current sort, filters, page, and
    # selection as the user left them.
    w.props = {**w.props, "data": {**w.props["data"], "price": prices}}
```

![sorted by price ascending](img/13_update_data_before.webp){fig-alt="A reactable table of cars sorted by price ascending, with Re-render and Update in place buttons above it"}
![updated in place, sort preserved](img/13_update_data_after.webp){fig-alt="The same table after Update in place, with its values refreshed and the ascending sort by price still applied"}

Use re-render when the data actually changes shape (different columns, a totally different query) or when you
want the clean-slate reset. Use the in-place form when you're refreshing values the user is already looking at
and want to preserve their sort/filter/page/selection -- a live-updating price column, for example.

There's also a middle ground: the `dataKey` prop. The browser uses it as the table's React key, so *changing*
it forces a full remount -- sort, filters, page, selection, and expanded rows all reset to defaults -- while
every other prop stays as it was. That's the clean way to reset table state after an in-place data swap,
without paying for a re-render: put a counter or a hash of the dataset in `dataKey` and bump it when the new
data should be treated as a different table.

## Accessor reference

| Accessor | Returns | Before any interaction | Across re-render | Default rate policy |
|---|---|---|---|---|
| `selected()` | `list[int]` (0-based, data-space positions, like `df.iloc`) | cancels until the browser's first state report | re-seeded from the new table (starts `[]`) | none |
| `page()` | `int` (0-based) | cancels until the browser's first state report | re-seeded from the new table (starts `0`) | none |
| `sorted()` | `list[{"id": str, "desc": bool}]` | cancels until the browser's first state report | re-seeded from the new table (starts `[]`) | none |
| `filtered()` | `list[{"id": str, "value": str}]` | cancels until the browser's first state report | re-seeded from the new table (starts `[]`) | debounce, 250ms |
| `search()` | `str` | cancels until the browser's first state report | re-seeded from the new table (starts `""`) | debounce, 250ms |

Every accessor silently cancels (like `req(False)`) until the browser reports the table's state, which happens
once, shortly after the table first renders -- read them with `req()` semantics in mind, or let a dependent
output simply not render until then. All five describe the table's *own* state (not a record of a past click),
so a re-render re-seeds every one of them from the new table rather than carrying over the old table's values.
Sort/page/selection are click-driven and unthrottled; filter/search are per-keystroke streams and debounced by
default. Positions from `selected()` stay in data coordinates: sorting or paging the table doesn't change them.

### `selected()`

Requires `selection="multiple"` (or `"single"`) on the table. Position indices are stable across sort and page.

```{.python file="examples/08_selected_rows.py"}
from reactable import Reactable
from reactable.data import cars_93
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="selected()", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "price"]].head(8)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(cars, selection="multiple", default_page_size=8)

    with ui.card():
        ui.card_header("tbl.selected()")

        @render.code
        def selected():
            return str(tbl.selected())
```

![nothing selected](img/08_selected_rows_before.webp){fig-alt="No checkboxes selected yet, with the selected_rows() panel on the right showing an empty list"}
![1st and 3rd rows checked](img/08_selected_rows_after.webp){fig-alt="The table after checking its first and third rows, with the selected_rows() panel on the right now reporting those two rows instead of an empty list"}

### `page()` and `sorted()`

```{.python file="examples/09_page_sorted.py"}
from reactable import Reactable
from reactable.data import cars_93
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="page() and sorted()", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "price", "mpg_city"]]

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(cars, sortable=True, default_page_size=10)

    with ui.card():
        ui.card_header("Where the user is")

        @render.code
        def state():
            page_1based = tbl.page() + 1
            return f"page {page_1based}\nsorted {tbl.sorted()}"
```

![A table sorted by price ascending, with a panel on the right reporting the current page and sort state from page() and sorted()](img/09_page_sorted.webp)

### `filtered()` and `search()`

`filtered()` is a list of `{"id", "value"}` dicts, one per column with an active per-column filter; `search()`
is the global search box's text. Both debounce by default (250ms).

```{.python file="examples/10_filter_search.py"}
from reactable import Reactable
from reactable.data import cars_93
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="filtered() and search()", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "type", "price"]]

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(cars, filterable=True, searchable=True, default_page_size=8)

    with ui.card():
        ui.card_header("What's visible (debounced 250ms)")

        @render.code
        def state():
            return f"filtered {tbl.filtered()}\nsearch {tbl.search()!r}"
```

Filtering the `manufacturer` column to "acur" and searching "midsize":

![The table filtered to manufacturer containing "acur" and searched for "midsize", showing the one matching row, Acura Legend](img/10_filter_search.webp)

### Row clicks

Clicks aren't part of reactable's reported state, so no accessor sees them. reactable's own `on_click=JS(...)`
prop can forward a click as an ordinary Shiny input instead.

```{.python file="examples/16_row_click.py"}
from reactable import JS, Reactable
from reactable.data import cars_93
from shiny import req
from shiny.express import input, render, ui
from shinywidgets import render_reactable

ui.page_opts(title="Row clicks via on_click", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "price"]]

# Clicks aren't part of reactable's reported state, so no accessor sees them.
# reactable's own `on_click=JS(...)` prop can forward a click as an ordinary
# Shiny input instead.
on_click = JS(
    "function(rowInfo, colInfo) {"
    "  Shiny.setInputValue('row_clicked', "
    "    {row: rowInfo.index, col: colInfo.id}, {priority: 'event'});"
    "}"
)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(cars, on_click=on_click, default_page_size=8)

    with ui.card():
        ui.card_header("input.row_clicked()")

        @render.code
        def clicked():
            req(input.row_clicked())
            return str(input.row_clicked())
```

![row click via on_click](img/16_row_click.webp)

## Tuning accessors

### Reading on demand

Because an accessor is live from the moment the table renders, you can read it the instant you need the
value -- in a download handler, a button click, a chat tool call -- with no reader warming it up beforehand.

```{.python file="examples/17_export_selected.py"}
import io

from reactable import ColFormat, Column, Reactable
from reactable.data import cars_93
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="Read on demand: export selected rows", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "price", "mpg_city"]]

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_reactable
        def tbl():
            return Reactable(
                cars,
                selection="multiple",
                columns={"price": Column(format=ColFormat(prefix="$", digits=1))},
                default_page_size=8,
            )

    with ui.card():
        ui.card_header("Export")
        ui.p("Check some rows, then download -- no need to read selected() anywhere else first.")

        # selected() is live from the moment the table renders, whether
        # or not anything has read it yet, so this handler can read it cold,
        # the instant the user clicks download: no warm-up reader required.
        @render.download_button(filename="selected_cars.csv", label="Download selected as CSV")
        def download_csv():
            rows = tbl.selected()
            buf = io.StringIO()
            cars.iloc[rows].to_csv(buf, index=False)
            yield buf.getvalue()
```

![nothing checked yet](img/17_export_selected_before.webp){fig-alt="No rows checked yet, next to an Export panel with a Download selected as CSV button"}
![two rows checked, ready to download](img/17_export_selected_after.webp){fig-alt="The table with two rows checked, beside the Export panel whose Download selected as CSV button is now ready to export those rows"}

### Rate limiting

`filtered()` and `search()` debounce at 250ms by default, since both stream on every keystroke; `selected()`,
`page()`, and `sorted()` are click-driven and unthrottled. Override with `rate_policy`/`rate_delay` on the
decorator -- this changes the policy only for accessors that already debounce (it doesn't add a limit to
click-driven ones).

```{.python file="examples/11_rate_limiting.py"}
from reactable import Reactable
from reactable.data import cars_93
from shiny.express import render, ui
from shinywidgets import render_reactable

ui.page_opts(title="Rate limiting", fillable=True)

cars = cars_93.to_pandas()[["manufacturer", "model", "type", "price"]]

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):
        # A longer debounce (1s) than the 250ms default: useful if reading
        # search()/filtered() triggers expensive downstream work (a database
        # query, a heavy re-plot) you don't want firing on every keystroke.
        @render_reactable(rate_policy="debounce", rate_delay=1.0)
        def tbl():
            return Reactable(cars, searchable=True, default_page_size=8)

    with ui.card():
        ui.card_header("search() (1s debounce)")

        @render.code
        def state():
            return repr(tbl.search())
```

![The table filtered by typing "bmw" into search, with a side panel showing the debounced search() value a second later](img/11_rate_limiting.webp)

### Beyond the accessors

There isn't much to add here: `ReactableWidget` has exactly one meaningful ipywidgets trait, `.props` (the
whole table configuration as one dict), and it changes on every prop update -- including ones you make yourself
(see [Updating in place](#updating-in-place)). `reactive_read(tbl.widget, "props")` would fire on your own
writes as well as the user's, so it isn't a useful substitute for the accessors above. The accessors already
cover reactable's entire user-facing state surface.

## Large data

reactable is client-side, like itables: the whole data frame is serialized to the browser up front, and
pagination only limits what's rendered in the DOM at once, not what's sent over the wire. Unlike
[itables](../itables/index.md#large-data), reactable has no built-in downsampling (no `maxBytes` equivalent).
For tables beyond the low hundreds of thousands of rows, prefer
[ipydatagrid](../ipydatagrid/index.md#large-data)'s `StreamingDataGrid` (sends only the visible window) or a
DuckDB-backed view ([quak](../quak/index.md#large-data), [mosaic](../mosaic/index.md#large-data)) where only
aggregates and the visible rows cross the wire. See
[Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data) for how those
compare.

## Layout and sizing

In a filling layout (`ui.page_opts(fillable=True)`, `ui.card(full_screen=True)`), the table grows to fill its
container and pagination stays pinned at the bottom. Setting reactable's own `height=` prop (e.g.
`Reactable(df, height=250)`) opts out of filling -- it's treated like an explicit ipywidgets
`Layout(height=...)`, matching how other shinywidgets renderers handle a widget-level height. There's nothing
else reactable-specific to configure: `width`/`height`/`fill`/`fillable` on `@render_reactable` behave like
every other renderer in the package.

## Gotchas

- `aggregate="mean"`/`"sum"`/`"median"` silently produce blank cells with a pandas DataFrame, because
  reactable-py misclassifies every pandas column as non-numeric. Use a `JS()` aggregate function instead (shown
  in [Table features](#table-features)), or switch to a polars DataFrame, which isn't affected.

## Learn more

- [reactable-py documentation](https://machow.github.io/reactable-py/)
- [R reactable documentation](https://glin.github.io/reactable/) -- most R recipes translate directly
- [itables](../itables/index.md) -- a zero-config, DataTables.net-based table
- [ipydatagrid](../ipydatagrid/index.md) -- spreadsheet-style cell-block selection and in-cell renderers
- [perspective](../perspective/index.md) -- aggregation-first exploration of large datasets
