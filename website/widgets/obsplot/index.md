---
title: Observable Plot
pagetitle: "Observable Plot in Shiny for Python"
decorator: render_obsplot
extra: shinywidgets[obsplot]
category: Charts
upstream: https://observablehq.com/plot/
hero: img/hero.webp
tagline: Build Observable Plot's concise, grammar-of-graphics charts in Shiny, with tooltips and crosshairs that work for free.
accessors: []
description: "Build Observable Plot's concise, grammar-of-graphics charts in Shiny, with tooltips and crosshairs that work for free."
image: "img/hero.webp"
---

[Observable Plot](https://observablehq.com/plot/) is a concise charting grammar: declare marks (dot, line, bar,
...) and transforms (`binX`, `groupY`, `hexbin`, ...) over your rows, and it works out scales, axes, and legends.
[pyobsplot](https://juba.github.io/pyobsplot/) brings the same API to Python, and `@render_obsplot` shows the
result.

![Scatter plot of penguin flipper length vs. body mass, colored by species, with a legend and gridlines](img/hero.webp)

*Palmer penguins, flipper length vs. body mass, colored by species. [Try the app](examples/01_quickstart.py).*

## Installation

```sh
pip install 'shinywidgets[obsplot]'
```

This installs `pyobsplot`. The decorated function returns an `ObsplotWidget`, produced by calling `Plot.plot({...})`
(or an `Obsplot()` creator) -- the `Plot`/`Obsplot` objects themselves are plot *creators*, not charts, so calling
`Plot.plot` directly (rather than, say, returning `Plot` itself) is required. Only the default `format="widget"`
produces a chart `@render_obsplot` can display; the other formats (`"html"`, `"svg"`, `"png"`) return `None`.

## Quick start

A scatter plot of the Palmer penguins, colored by species, with a tooltip on hover (`"tip": True` on the mark):

```{.python file="examples/01_quickstart.py"}
from __future__ import annotations

import polars as pl
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="Observable Plot quickstart", fillable=True)

penguins = pl.read_csv(
    "https://github.com/juba/pyobsplot/raw/main/doc/data/penguins.csv"
)

with ui.card(full_screen=True):
    ui.card_header("Palmer penguins")

    @render_obsplot
    def plot():
        return Plot.plot(
            {
                "grid": True,
                "color": {"legend": True},
                "marks": [
                    Plot.dot(
                        penguins,
                        {
                            "x": "flipper_length_mm",
                            "y": "body_mass_g",
                            "fill": "species",
                            "tip": True,
                        },
                    ),
                ],
            }
        )
```

![Scatter plot of penguin flipper length vs. body mass, colored by species, with a hover tooltip available on each dot](img/01_quickstart.webp)

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_gapminder.webp) A gapminder explorer with a linked table](gallery/showcase_gapminder_dashboard.py)
[![](img/10_year_after.webp) Scrubbing a year without re-rendering](examples/10_year_slider_bubble.py)
[![](img/11_lasso_after.webp) Filtering a histogram by lasso](examples/11_lasso_filter_linked.py)
[![](img/12_table_after.webp) A table selection highlights a point](examples/12_table_row_highlight.py)
[![](img/08_select_after.webp) Switching between chart types](examples/08_select_input_spec.py)
[![](img/gallery_template_penguins_after.webp) A penguin-view-switcher template](gallery/template_penguins_explorer.py)
[![](img/03_facets.webp) Small multiples for free](examples/03_facets.py)
[![](img/06_hexbin.webp) 2D density for overplotted scatters](examples/06_hexbin.py)
[![](img/05_dodge_beeswarm.webp) A beeswarm with no overlap](examples/05_dodge_beeswarm.py)
[![](img/02_histogram.webp) A histogram without pre-binning](examples/02_histogram.py)
[![](img/04_groupY_bars.webp) Aggregating without leaving Python](examples/04_groupY_bars.py)
[![](img/07_tip_after.webp) A rich hover card](examples/07_tip.py)
:::

## Marks and transforms

Each of the following is a plain Observable Plot option -- nothing Shiny-specific yet. All use real gapminder or
penguins data.

### Histograms without pre-binning

`Plot.binX` groups continuous values into bins and `Plot.rectY` draws the bars; `fill: "continent"` stacks each
bin by group automatically:

```{.python file="examples/02_histogram.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="binX + rectY: a histogram from raw rows", fillable=True)

gapminder = px.data.gapminder()
# Filtering a pandas DataFrame leaves a non-contiguous index; pyobsplot
# chokes on that (see Gotchas), so reset it before plotting.
gapminder_2007 = gapminder[gapminder["year"] == 2007].reset_index(drop=True)

with ui.card(full_screen=True):
    ui.card_header("Life expectancy by continent, 2007")

    @render_obsplot
    def hist():
        return Plot.plot(
            {
                "color": {"legend": True},
                "marks": [
                    Plot.rectY(
                        gapminder_2007,
                        Plot.binX(
                            {"y": "count"},
                            {"x": "lifeExp", "fill": "continent"},
                        ),
                    ),
                    Plot.ruleY([0]),
                ],
            }
        )
```

![Stacked histogram of life expectancy by continent, binned without any pre-aggregation in Python](img/02_histogram.webp)

### Small multiples for free

Add an `"fx"` (or `"fy"`) channel to any mark and Plot facets automatically -- no separate `facet()` call, no
manual subplot loop:

```{.python file="examples/03_facets.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="Facets: small multiples for free", fillable=True)

gapminder = px.data.gapminder()
gapminder_2007 = gapminder[gapminder["year"] == 2007].reset_index(drop=True)

with ui.card(full_screen=True):
    ui.card_header("GDP per capita vs. life expectancy, by continent (2007)")

    @render_obsplot
    def faceted():
        return Plot.plot(
            {
                "height": 300,
                "x": {"type": "log", "label": "GDP per capita"},
                "fx": {"label": None},
                "marks": [
                    # Adding an "fx"/"fy" channel to a mark is enough: Plot
                    # facets automatically, no separate facet() call needed.
                    Plot.dot(
                        gapminder_2007,
                        {
                            "x": "gdpPercap",
                            "y": "lifeExp",
                            "fx": "continent",
                            "r": "pop",
                            "fill": "continent",
                        },
                    ),
                ],
            }
        )
```

![Five small scatter plots, one per continent, each showing GDP per capita vs. life expectancy with dot size for population](img/03_facets.webp)

### Aggregating without leaving Python

`Plot.groupY` computes the mean (or count, median, ...) per category in the browser; you still only ship the
raw rows:

```{.python file="examples/04_groupY_bars.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="groupY: aggregate without leaving Python", fillable=True)

gapminder = px.data.gapminder()
gapminder_2007 = gapminder[gapminder["year"] == 2007].reset_index(drop=True)

with ui.card(full_screen=True):
    ui.card_header("Average life expectancy by continent, 2007")

    @render_obsplot
    def bars():
        return Plot.plot(
            {
                # Plot under-sizes the left margin for a categorical axis
                # with an axis title, clipping the tick labels; widen it and
                # drop the title ("continent" is obvious from the labels).
                "marginLeft": 80,
                "y": {"label": None},
                "marks": [
                    # groupY computes the mean per continent in the browser;
                    # the rows go over the wire as-is.
                    Plot.barX(
                        gapminder_2007,
                        Plot.groupY(
                            {"x": "mean"},
                            {"y": "continent", "x": "lifeExp", "sort": {"y": "-x"}},
                        ),
                    ),
                    Plot.ruleX([0]),
                ],
            }
        )
```

![Horizontal bar chart of average life expectancy by continent, computed in the browser from raw per-country rows](img/04_groupY_bars.webp)

### A beeswarm with no overlap

`Plot.dodgeY` nudges overlapping dots apart along y so every data point stays visible -- the classic beeswarm,
with no manual jitter:

```{.python file="examples/05_dodge_beeswarm.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="dodge: a beeswarm with no overlap", fillable=True)

gapminder = px.data.gapminder()
gapminder_2007 = gapminder[gapminder["year"] == 2007].reset_index(drop=True)

with ui.card(full_screen=True):
    ui.card_header("Life expectancy, one dot per country (2007)")

    @render_obsplot
    def beeswarm():
        return Plot.plot(
            {
                "height": 320,
                "color": {"legend": True},
                "marks": [
                    # dodge nudges overlapping dots apart along y, so every
                    # country gets its own visible dot instead of a blob.
                    Plot.dotX(
                        gapminder_2007,
                        Plot.dodgeY(
                            {"x": "lifeExp", "fill": "continent", "r": 3}
                        ),
                    ),
                ],
            }
        )
```

![Beeswarm of one dot per country's life expectancy, colored by continent, with overlapping dots nudged apart so none are hidden](img/05_dodge_beeswarm.webp)

### Density for overplotted scatters

Plotting every country-year at once would be an unreadable blob of overlapping dots; `Plot.hexbin` aggregates
into hexagonal cells colored by count:

```{.python file="examples/06_hexbin.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="hexbin: 2D density for overplotted scatters", fillable=True)

gapminder = px.data.gapminder()

with ui.card(full_screen=True):
    ui.card_header("GDP per capita vs. life expectancy, every country-year")

    @render_obsplot
    def hexplot():
        return Plot.plot(
            {
                "x": {"type": "log", "label": "GDP per capita"},
                "color": {"scheme": "YlGnBu", "legend": True},
                "marks": [
                    Plot.dot(
                        gapminder,
                        Plot.hexbin(
                            {"fill": "count"},
                            {"x": "gdpPercap", "y": "lifeExp", "binWidth": 12},
                        ),
                    ),
                ],
            }
        )
```

![Hexbin density plot of GDP per capita vs. life expectancy across every country-year, colored by point count per cell](img/06_hexbin.webp)

### Rich hover cards

The quick start used the `"tip": True` shorthand on a mark. For full control, pair an explicit `Plot.tip` mark
with `Plot.pointer` (which finds the nearest data point to the cursor) and a `"channels"` dict naming exactly
which fields to show -- useful when the tooltip should surface columns that aren't otherwise plotted:

```{.python file="examples/07_tip.py"}
from __future__ import annotations

import polars as pl
from pyobsplot import Plot
from shiny.express import ui

from shinywidgets import render_obsplot

ui.page_opts(title="tip: a rich hover card, not just an (x, y)", fillable=True)

penguins = pl.read_csv(
    "https://github.com/juba/pyobsplot/raw/main/doc/data/penguins.csv"
)

with ui.card(full_screen=True):
    ui.card_header("Hover a point for full detail")

    @render_obsplot
    def tipped():
        return Plot.plot(
            {
                "color": {"legend": True},
                "marks": [
                    Plot.dot(
                        penguins,
                        {
                            "x": "flipper_length_mm",
                            "y": "body_mass_g",
                            "fill": "species",
                        },
                    ),
                    # tip + pointer: find the nearest point and show a
                    # custom set of fields, not just the plotted channels.
                    Plot.tip(
                        penguins,
                        Plot.pointer(
                            {
                                "x": "flipper_length_mm",
                                "y": "body_mass_g",
                                "channels": {
                                    "Species": "species",
                                    "Island": "island",
                                    "Sex": "sex",
                                },
                            }
                        ),
                    ),
                ],
            }
        )
```

![Nothing hovered yet](img/07_tip_before.webp){fig-alt="Scatter plot of penguins colored by species, with no tooltip showing before the cursor hovers a point"}
![Hover card with full detail](img/07_tip_after.webp){fig-alt="The same penguin scatter plot after hovering a point, with a tooltip card showing full detail for that penguin."}

Two authoring styles are worth knowing about as you go beyond these examples: most of the time you build a spec
entirely from Python dicts and `Plot.xyz(...)` calls (as above), but pyobsplot also exports `js("...")` to drop
down to a raw JavaScript expression (e.g., a custom scale function or color interpolator) when something isn't
exposed as a Python-friendly option. `d3` and `Math` are available the same way (`d3.interpolateViridis`, etc.)
for referencing D3/JS functions by name inside a spec.

## Reacting to interaction

obsplot has no accessors, and nothing to `.read()` or `reactive_read()`: `ObsplotWidget` has exactly one synced
trait, `spec`, and it only flows Python -> browser. Tooltips, crosshairs, and legend hover all run as transient
browser-side state with nothing behind them in the widget model. If you need the chart to report clicks or
selections back to Python, pair it with a widget that can -- see [Linking widgets](#linking-widgets).

### Driving the spec from inputs

The simplest way to make a chart interactive is to let it read `input.*()` and rebuild its spec -- a normal
Shiny re-render, no different from any other output:

```{.python file="examples/08_select_input_spec.py"}
from __future__ import annotations

import polars as pl
from pyobsplot import Plot
from shiny.express import input, ui

from shinywidgets import render_obsplot

ui.page_opts(title="Driving the spec from a Shiny input", fillable=True)

penguins = pl.read_csv(
    "https://github.com/juba/pyobsplot/raw/main/doc/data/penguins.csv"
)

VIEWS = {
    "Scatter": lambda: [
        Plot.dot(
            penguins,
            {"x": "flipper_length_mm", "y": "body_mass_g", "fill": "species"},
        ),
    ],
    "Scatter + regression": lambda: [
        Plot.dot(
            penguins,
            {"x": "flipper_length_mm", "y": "body_mass_g", "fill": "species"},
        ),
        Plot.linearRegressionY(
            penguins,
            {"x": "flipper_length_mm", "y": "body_mass_g", "stroke": "species"},
        ),
    ],
    "Density contours": lambda: [
        Plot.density(
            penguins,
            {"x": "flipper_length_mm", "y": "body_mass_g", "stroke": "species"},
        ),
    ],
}

ui.input_select("view", "View", choices=list(VIEWS))

with ui.card(full_screen=True):

    @render_obsplot
    def plot():
        return Plot.plot(
            {
                "grid": True,
                "color": {"legend": True},
                "marks": VIEWS[input.view()](),
            }
        )
```

![Scatter view](img/08_select_before.webp){fig-alt="Dropdown set to Scatter, showing penguins as a plain colored scatter plot"}
![Density contours view](img/08_select_after.webp){fig-alt="Same dropdown switched to Density contours, replacing the dots with overlapping contour lines per species"}

## Updating in place

The decorated function exposes `.widget`, the live `ObsplotWidget` instance, with a writable `.spec` trait:
assigning a new spec to `my_plot.widget.spec` redraws the chart in place, without re-running the render function
or involving Shiny's output machinery at all.

This matters more for obsplot than for most widgets: pyobsplot ships a sizeable JavaScript bundle, and a normal
re-render resends that whole bundle to the browser. An in-place `.widget.spec =` assignment skips that entirely,
and the output never flashes Shiny's "recalculating" (dimmed/spinner) state. There's no camera, zoom, or
selection state to preserve in a static SVG chart, so here the benefit is purely performance and visual
smoothness, not state preservation.

The clearest way to see the difference is to compare a button that re-renders against one that doesn't, with a
visible render counter:

```{.python file="examples/09_inplace_vs_rerender.py"}
from __future__ import annotations

import pandas as pd
from pyobsplot import Plot
from shiny import reactive
from shiny.express import input, render, ui

from shinywidgets import render_obsplot

ui.page_opts(title="In-place update vs. re-render", fillable=True)

data = pd.DataFrame({"x": range(30), "y": [((-1) ** i) * (i % 7) for i in range(30)]})


def spec(color: str = "black") -> dict:
    return {"marks": [Plot.line(data, {"x": "x", "y": "y", "stroke": color})]}


ui.input_action_button("rerender", "Rebuild the chart (re-render)")
ui.input_action_button("recolor", "Turn the line red (in place)")

render_count = reactive.value(0)


@render.code
def count():
    return f"full renders so far: {render_count.get()}"


with ui.card(full_screen=True):

    @render_obsplot
    def chart():
        input.rerender()
        with reactive.isolate():
            render_count.set(render_count.get() + 1)
        return Plot.plot(spec())


@reactive.effect
@reactive.event(input.recolor)
def _():
    # No re-render: pyobsplot redraws the same widget instance with the new
    # spec, so the anywidget JS bundle isn't resent and the output never
    # flashes its "recalculating" state.
    chart.widget.spec = spec("red")
```

![One render so far, black line](img/09_inplace_before.webp){fig-alt="A black zigzag line chart below Rebuild the chart and Turn the line red buttons, with a counter reading full renders so far: 1."}
![Still one render, red line](img/09_inplace_after_recolor.webp){fig-alt="The same line chart turned red in place after clicking Turn the line red, with the counter still reading one full render."}
![Two renders, color reset to black](img/09_inplace_after_rerender.webp){fig-alt="The line chart after clicking Rebuild the chart, with the render counter at two and the line color reset to black."}

Note the `reactive.isolate()` around the counter read-then-set inside `chart()`: without it, `render_count.get()`
would register a dependency on its own output, and `render_count.set()` would immediately invalidate it again --
an infinite re-render loop.

A more realistic use of in-place updates: a year slider that redraws a gapminder bubble chart on every tick,
instead of re-rendering (and re-sending the JS bundle) each time:

```{.python file="examples/10_year_slider_bubble.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny import reactive
from shiny.express import input, ui

from shinywidgets import render_obsplot

ui.page_opts(title="Scrubbing a year without re-rendering", fillable=True)

gapminder = px.data.gapminder()
years = sorted(gapminder["year"].unique().tolist())

ui.input_slider(
    "year", "Year", min=years[0], max=years[-1], value=years[0], step=5, sep=""
)


def spec_for_year(year: int) -> dict:
    year_rows = gapminder[gapminder["year"] == year].reset_index(drop=True)
    return {
        "x": {"type": "log", "label": "GDP per capita"},
        "y": {"domain": [20, 85], "label": "Life expectancy"},
        "r": {"range": [2, 24]},
        "color": {"legend": True},
        "marks": [
            Plot.dot(
                year_rows,
                {"x": "gdpPercap", "y": "lifeExp", "r": "pop", "fill": "continent"},
            ),
        ],
    }


with ui.card(full_screen=True):

    @render_obsplot
    def bubble():
        return Plot.plot(spec_for_year(years[0]))


@reactive.effect
def _():
    # Every slider tick replaces the spec in place; the output never shows
    # Shiny's "recalculating" overlay and the JS bundle is sent only once.
    bubble.widget.spec = spec_for_year(input.year())
```

![Slider at 1952](img/10_year_before.webp){fig-alt="Gapminder bubble chart at 1952, with the Year slider at its leftmost position and most bubbles clustered low"}
![Slider at 2007](img/10_year_after.webp){fig-alt="Same bubble chart scrubbed to 2007, with bubbles spread higher and further right as life expectancy and income rose"}

## Linking widgets

These two patterns pair obsplot with a widget that *does* have accessors, so a gesture in one view updates an
obsplot chart in place.

### Filtering a histogram by lasso

`render_plotly`'s `.selected_rows(df)` accessor returns the rows behind a box or lasso selection (see the
[plotly guide](../plotly/index.md) for the accessor's full semantics). A `@reactive.effect` reads it and
reassigns the obsplot histogram's spec to the filtered data -- no re-render on either side:

```{.python file="examples/11_lasso_filter_linked.py"}
from __future__ import annotations

import plotly.express as px
from pyobsplot import Plot
from shiny import reactive
from shiny.express import ui

from shinywidgets import render_obsplot, render_plotly

ui.page_opts(title="Lasso-select in Plotly, filter an Observable Plot chart", fillable=True)

gapminder_2007 = px.data.gapminder().query("year == 2007").reset_index(drop=True)


def hist_spec(data) -> dict:
    return {
        "x": {"domain": [20, 85], "label": "Life expectancy"},
        "marks": [
            Plot.rectY(data, Plot.binX({"y": "count"}, {"x": "lifeExp"})),
            Plot.ruleY([0]),
        ],
    }


with ui.layout_columns():
    with ui.card(full_screen=True):
        ui.card_header("Lasso-select countries")

        @render_plotly(listen_to=["selected_rows"])
        def scatter():
            fig = px.scatter(
                gapminder_2007,
                x="gdpPercap",
                y="lifeExp",
                color="continent",
                log_x=True,
                custom_data=[gapminder_2007.index],
            )
            return fig.update_layout(dragmode="select")

    with ui.card(full_screen=True):
        ui.card_header("Life expectancy of the selection")

        @render_obsplot
        def hist():
            return Plot.plot(hist_spec(gapminder_2007))


@reactive.effect
def _():
    rows = scatter.selected_rows(gapminder_2007)
    # selected_rows() keeps the original pandas index of the selected rows,
    # which pyobsplot can't serialize unless it starts at 0 (see Gotchas) --
    # reset it before handing the frame to Plot.
    data = rows.reset_index(drop=True) if len(rows) else gapminder_2007
    hist.widget.spec = hist_spec(data)
```

![Full histogram, nothing lassoed](img/11_lasso_before.webp){fig-alt="A Plotly scatter of countries by gdpPercap and lifeExp, colored by continent, beside a black Observable Plot histogram of life expectancy for all rows."}
![Lassoed a high-income cluster](img/11_lasso_after.webp){fig-alt="The same pair after lasso-selecting a high-income cluster in the Plotly scatter, with the histogram redrawn for only the selected countries."}

### A table selection highlights a point

`render_itables`'s `.selected()` returns the positions of selected rows (see the
[itables guide](../itables/index.md)). Here, selecting a country in the table draws a second, ringed `Plot.dot`
mark on top of the matching bubble:

```{.python file="examples/12_table_row_highlight.py"}
from __future__ import annotations

import plotly.express as px
from itables.widget import ITable
from pyobsplot import Plot
from shiny import reactive
from shiny.express import ui

from shinywidgets import render_itables, render_obsplot

ui.page_opts(title="Table row selection highlights a point", fillable=True)

gapminder_2007 = px.data.gapminder().query("year == 2007").reset_index(drop=True)
cols = ["country", "continent", "lifeExp", "gdpPercap"]


def spec(country: str | None) -> dict:
    marks = [
        Plot.dot(
            gapminder_2007,
            {"x": "gdpPercap", "y": "lifeExp", "fill": "continent", "r": 3},
        ),
    ]
    if country is not None:
        row = gapminder_2007[gapminder_2007["country"] == country].reset_index(
            drop=True
        )
        marks.append(
            Plot.dot(
                row,
                {
                    "x": "gdpPercap",
                    "y": "lifeExp",
                    "r": 9,
                    "stroke": "black",
                    "strokeWidth": 2,
                },
            )
        )
    return {"x": {"type": "log", "label": "GDP per capita"}, "marks": marks}


with ui.layout_columns():
    with ui.card(full_screen=True):
        ui.card_header("Select a row")

        @render_itables
        def table():
            return ITable(gapminder_2007[cols], select=True, lengthMenu=[5])

    with ui.card(full_screen=True):
        ui.card_header("Selected country")

        @render_obsplot
        def plot():
            return Plot.plot(spec(None))


@reactive.effect
def _():
    rows = table.selected()
    country = gapminder_2007.iloc[rows[0]]["country"] if rows else None
    plot.widget.spec = spec(country)
```

![No country selected](img/12_table_before.webp){fig-alt="A sortable country table beside a scatter plot with no row selected and no point highlighted"}
![Angola highlighted](img/12_table_after.webp){fig-alt="Angola's row selected in the table; a ringed black outline now marks its matching point in the scatter plot"}

Both patterns follow the same recipe: read another widget's accessor inside a `@reactive.effect`, compute a new
spec, and assign it to `my_chart.widget.spec`. Never read an accessor inside the obsplot render function itself
if you want in-place updates -- that would make the function depend on the accessor and re-render (rebuilding
the whole widget) every time it changes, which is the one thing this pattern is designed to avoid.

## Large data

obsplot has no large-data mode: pandas/polars DataFrames in the spec are serialized and sent with the widget
state in full, not lazily, so the payload grows with your row count. Aggregate in Python first (a `groupby`, a
`head`), or let Observable Plot's own `binX`/`groupY` transforms aggregate in the browser from a frame you've
already trimmed, rather than shipping millions of raw rows. For data that genuinely needs to stay in the
millions, a widget built for scale is a better fit for the dense view: [datashader](../datashader/index.md) for
a density raster or [jscatter](../jscatter/index.md#large-data) for a GPU scatter, each driving obsplot (or vice
versa) through the same [Linking widgets](#linking-widgets) pattern above. See
[Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data) for how the three
approaches compare.

## Layout and sizing

Observable Plot charts have a **fixed pixel width** (640px by default, set via the spec's `"width"` key): the
SVG shrinks proportionally, preserving aspect ratio, to fit a narrower container, but it never grows past the
spec's width, leaving blank space beside the chart in a wider one. If you want a wider chart in a wide layout,
set `"width"` explicitly in the spec rather than relying on the container.

Height follows the normal shinywidgets rules: `output_widget()`'s `fill`/`height` apply as usual, and if the
returned widget has an explicit `ipywidgets.Layout(height=...)`, filling is disabled for that output. In a
`fillable=True` card taller than the chart's own (fixed) height, the chart aligns to the top and leaves the
rest of the card blank. If you want the chart to look intentional rather than stranded in a tall card, give the
card a `height=` that roughly matches the chart's own height (as the gallery showcase does), or wrap it with
other content below.

## Gotchas

- A filtered pandas DataFrame raises `KeyError: 0` when plotted. Call `.reset_index(drop=True)` right after
  filtering, or use polars, which has no index.

## Learn more

- [Observable Plot documentation](https://observablehq.com/plot/) -- the full mark and transform reference.
- [pyobsplot documentation](https://juba.github.io/pyobsplot/) -- the Python API and format/export options.
- [altair](../altair/index.md) -- a more Pythonic, chainable spec-building API with the same grammar-of-graphics
  lineage.
- [plotnine](../plotnine/index.md) -- for a ggplot2-style API.
- [plotly](../plotly/index.md) -- for charts with built-in accessors reporting clicks and selections.
- [itables](../itables/index.md) -- the table side of the linked-view pattern above.
