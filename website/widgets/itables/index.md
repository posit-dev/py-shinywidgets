---
title: ITables
pagetitle: "ITables in Shiny for Python"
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

[ITables](https://itables.org) brings [DataTables](https://datatables.net), the JavaScript table library, to
pandas and polars. Return a data frame, or an `ITable` with options like `select=True`, `buttons=[...]`, or
`column_filters="header"`, and `@render_itables` shows it sized to fill its card.

![Dashboard combining a continent filter dropdown, a sortable gapminder table, and a life-expectancy-vs-GDP scatter plot synced to the table's selection](img/gallery_showcase_gapminder_dashboard_after.webp)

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

![Sortable, searchable DataTable of 142 countries' 2007 gapminder data, with Albania's row selected](img/01_quickstart.webp)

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
    @render_itables
    def table():
        # The global search box is on by default; column_filters adds one text
        # input per column, wired to DataTables' own column search.
        return ITable(countries, column_filters="header", select=True)
```

![Global search box plus a per-column filter row, with the continent column filtered to Asia](img/02_search_and_filters.webp)

### SearchPanes

For a categorical column, [SearchPanes](https://datatables.net/extensions/searchpanes/) draws a checkbox panel
with a live row count per value -- closer to a BI tool's filter pane than a text box.

```{.python file="examples/03_search_panes.py"}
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

![Unfiltered](img/03_search_panes_before.webp){fig-alt="SearchPanes checkbox panel with a row count per continent and none checked, so the table still shows all 142 countries"}
![Asia checked](img/03_search_panes_after.webp){fig-alt="Asia checked in the SearchPanes panel, filtering the table down to its 33 Asian countries"}

### Export buttons

The [Buttons](https://datatables.net/extensions/buttons/) extension adds copy-to-clipboard and CSV/Excel export,
with no server round trip -- the browser already has the data.

```{.python file="examples/04_buttons_export.py"}
    @render_itables
    def table():
        return ITable(countries, buttons=["copyHtml5", "csvHtml5"], select=True)
```

![Copy and CSV export buttons above the table, requiring no server-side code](img/04_buttons_export.webp)

### Cell formatting and conditional styling

`columnDefs` accepts a DataTables `render` (reformat a cell's display value) or `createdCell` (restyle the cell)
as a `JavascriptFunction`. It runs in the browser, as the user sorts, searches, and pages. DataTables' own JS
recipes, such as `$.fn.dataTable.render.number(...)`, work as written.

```{.python file="examples/05_styling.py"}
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

![gdpPercap column formatted as currency and lifeExp cells colored red to green by value](img/05_styling.webp)

In a numeric column without its own `render`, `createdCell` receives a `[display_string, raw_number]` pair, not
a number, so compare `data[1]` as above; `data < 60` is always false.

### pandas Styler, rendered as-is

Pass a `Styler` (e.g. from `.style.background_gradient()` or `.format()`) with `allow_html=True`, and itables
renders its computed HTML and inline styles unchanged -- gradients, bold, custom number formats, anything
`Styler` can produce. `allow_html=True` means the content is trusted; don't point it at user-supplied HTML.

```{.python file="examples/06_pandas_styler.py"}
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

![DataTable with a pandas Styler's red-yellow-green background gradient and number formatting on the lifeExp column, rendered unchanged](img/06_pandas_styler.webp)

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

![A polars DataFrame rendered as a DataTable, with two selected rows (Albania and Angola) listed in a panel beside it](img/07_polars.webp)

## Reacting to interaction

Every `@render_itables` output has one accessor, `table.selected()`, a list of the positions the user has
clicked. Call it from any reactive context, the same way you'd call `input.my_slider()`, and that context
re-runs whenever the selection changes.

### Click a row for detail

```{.python file="examples/12_selection_detail_card.py"}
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

![Nothing selected yet](img/12_selection_detail_card_before.webp){fig-alt="Table beside an empty detail panel prompting 'Click a row to see its detail'"}
![Row clicked](img/12_selection_detail_card_after.webp){fig-alt="Australia's row selected, with its continent, life expectancy, population, and GDP per capita shown in the detail panel"}

`selected()` is `[]` until the user clicks a row, so handle that case, as above.

## Updating in place

A re-render (returning a new value from the decorated function) is the simplest way to reflect a changed
input, but it rebuilds the DataTables instance from scratch: sort, search, scroll position, and selection all
reset. For everything else -- selecting rows programmatically, swapping in new data, filtering without losing
the selection -- update `table.widget` in place from a `@reactive.effect` instead.

### Selecting rows programmatically

Set `.selected_rows` directly for the same effect as a click:

```{.python file="examples/10_programmatic_selection.py"}
@reactive.effect
@reactive.event(input.top5)
def _select_top5():
    # Setting .selected_rows on the widget highlights those rows in the
    # browser immediately, exactly as if the user had clicked them -- no
    # re-render, so sort/search/scroll state is untouched.
    top5 = countries.nlargest(5, "pop").index.tolist()
    table.widget.selected_rows = top5
```

![Before clicking Select](img/10_programmatic_selection_before.webp){fig-alt="Table with a 'Select the 5 most populous' button above it and no rows yet highlighted"}
![Top 5 selected](img/10_programmatic_selection_after.webp){fig-alt="China, India, the United States, Indonesia, and Brazil highlighted in the table after clicking the button"}

### Swapping the data

`.widget.update(df, **options)` replaces the data in place, so the sort column and scroll position survive.
`update()` drops options like `columnDefs` and `buttons` unless you pass them again, so keep them in one dict and
reuse it:

```{.python file="examples/13_update_in_place.py"}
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

![Before shrinking](img/13_update_in_place_before.webp){fig-alt="Full 142-row table before clicking 'Keep only the 10 most populous'"}
![10 most populous](img/13_update_in_place_after.webp){fig-alt="Table replaced in place with only the 10 most populous countries ranked by population"}

### Filtering, with the selection preserved

Positions survive a filter only if you remap them by a stable key:

```{.python file="examples/14_filter_preserves_selection.py"}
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

![All continents](img/14_filter_preserves_selection_before.webp){fig-alt="Continent dropdown set to All, with Albania and Australia selected in the table and listed in a side panel"}
![Europe only, Albania still selected](img/14_filter_preserves_selection_after.webp){fig-alt="The same table after setting the continent dropdown to Europe, with only European rows shown and Albania still selected."}

## Linking widgets

### Selection highlights a plot

Read `table.selected()` in an effect and write the result into another widget's trait, inside
`reactive.isolate()` so the write doesn't re-trigger the effect:

```{.python file="examples/11_selection_updates_plot.py"}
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

![No rows selected](img/11_selection_updates_plot_before.webp){fig-alt="Table beside a life-expectancy-vs-GDP scatter plot with every point the same gray color before any row is selected"}
![Selected countries highlighted](img/11_selection_updates_plot_after.webp){fig-alt="Three selected rows (Albania, Argentina, Austria) highlighted in red on the scatter plot, matching the table's selection"}

The same pattern works with any widget that has a trait you can set, not only [plotly](../plotly/index.md).

## Accessor reference

| Accessor | Returns | Before any interaction | Across a re-render | Default rate policy |
|---|---|---|---|---|
| `selected()` | `list[int]` | `[]`, or the table's `selected_rows=` | The new table's selection (`[]` unless it sets `selected_rows=`) | none |

A plain `@render_widget` returning an `ITable` also works, with the same sizing but without `.selected()`.

### `selected()`

Positions index the table's data, not its display, so they survive sorting, searching, and paging. A re-render
resets them. `.widget.update(df)` doesn't: the old positions now point into the new data and can select the wrong
rows. If the data can change, track selections by an ID column, as in
[Filtering, with the selection preserved](#filtering-with-the-selection-preserved).

```{.python file="examples/08_selected_rows_accessor.py"}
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

![Before sorting](img/08_selected_rows_accessor_before.webp){fig-alt="Albania and Argentina selected (positions 1 and 4) before the table is sorted by life expectancy"}
![Sorted, new row clicked](img/08_selected_rows_accessor_after.webp){fig-alt="The same table sorted by life expectancy after clicking the new first row, with the selected positions following the rows rather than their screen locations."}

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

![Albania and Argentina selected](img/15_export_selected_before.webp){fig-alt="An itables table of countries beside an Export card with a Download selected as CSV button, with Albania and Argentina selected and nothing downloaded yet."}
![Downloaded CSV, two rows](img/15_export_selected_after.webp){fig-alt="The downloaded CSV opened, containing exactly the two selected rows for Albania and Argentina."}

### Rate limiting

```{.python file="examples/09_rate_limiting.py"}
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

![Mid-burst, debounce still waiting](img/09_rate_limiting_during.webp){fig-alt="A panel mid-burst of clicks, showing the selected_rows() counter already climbing while the debounced reactive_read() counter has not yet caught up."}
![Debounce caught up](img/09_rate_limiting_after.webp){fig-alt="Once the debounce window elapses, the panel shows selected_rows() at 5 clicks and the debounced reactive_read() caught up to 2"}

### `.read()`

`table.read("selected_rows")` (or `reactive_read(table.widget, "selected_rows")`) returns the same value as
`table.selected()`, but follows the rate policy above instead of firing on every click. Nothing else on an
`ITable` is worth reading reactively.

## Large data

The whole table is sent to the browser up front. Past `maxBytes` (64 KB by default), ITables downsamples and
says so in the info line; `maxBytes=0` sends everything, but tens of thousands of rows take seconds to appear.
For more rows, use Shiny's `render.DataGrid`/`render.DataTable`, which draw only the visible rows, or
[ipydatagrid](../ipydatagrid/index.md)'s `StreamingDataGrid`. See
[Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data) for the general
approaches.

## Layout and sizing

- In a filling layout (the default), the table fills its container: the search box, filters, and footer stay
  put while the rows scroll. This relies on `scrollY="100%"`, the default unless you set `scrollY` yourself.
- `height=` on `@render_itables` (or `output_widget(..., height=...)`) sets a fixed height instead. Give it at
  least 350px; below that, the controls leave little room for rows. `buttons` and `column_filters="header"` each
  take another row of that height.
- In a `full_screen=True` card, the table fills the expanded card.
- Dark mode follows `ui.input_dark_mode()`.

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
- [ipydatagrid](../ipydatagrid/index.md): cell-block selection, in-cell bars, and editable cells.
- [reactable](../reactable/index.md): a lighter, theming-focused table.
- [perspective](../perspective/index.md): pivot-style exploration over very large data.
