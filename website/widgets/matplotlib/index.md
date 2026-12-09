---
title: Matplotlib
pagetitle: "Matplotlib in Shiny for Python"
decorator: render_matplotlib
extra: shinywidgets[matplotlib]
category: Charts
upstream: https://matplotlib.org/ipympl/
hero: img/gallery_showcase_grid_demand_explorer.webp
tagline: Turn any matplotlib figure into a live, zoomable, clickable widget without leaving Python.
accessors: [clicked, picked, limits]
description: "Turn any matplotlib figure into a live, zoomable, clickable widget without leaving Python."
image: "img/gallery_showcase_grid_demand_explorer.webp"
---

[Matplotlib](https://matplotlib.org) is the foundation of the Python plotting ecosystem -- pandas' `.plot()`,
seaborn, statsmodels, and scikit-learn's `*Display` classes all draw onto a matplotlib `Figure` under the hood.
`@render_matplotlib` renders that figure as a live [ipympl](https://matplotlib.org/ipympl/) widget instead of a
static image, with pan, zoom, and click available as soon as it's on screen.

![Grid demand explorer dashboard with an hourly demand time series above and an averaged daily load profile below, plus a smoothing slider](img/gallery_showcase_grid_demand_explorer.webp)

*Zooming the top chart redraws the daily-profile panel below it in place, and a click pins a reading in the
sidebar. [Try the app](gallery/showcase_grid_demand_explorer.py).*

## Installation

```
pip install 'shinywidgets[matplotlib]'
```

This installs matplotlib and [ipympl](https://matplotlib.org/ipympl/), the widget backend `@render_matplotlib`
renders through.

## Quick start

```{.python file="examples/01_quickstart.py"}
from matplotlib.cbook import get_sample_data
from matplotlib.figure import Figure
from shiny.express import ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

# Google's daily closing price from its 2004 IPO through the 2008 crash,
# bundled with matplotlib as sample data
goog = get_sample_data("goog.npz")["price_data"]


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(goog["date"], goog["close"])
    ax.set_ylabel("Close ($)")
    return fig
```

![Stock closing-price line chart spanning 2004 to 2008, rising then falling sharply near the 2008 crash](img/quickstart.webp)

Decorate a function that returns a `Figure`, an `Axes`, or an `ipympl.backend_nbagg.Canvas` directly -- build it
with `matplotlib.figure.Figure()` or `plt.subplots()` rather than relying on pyplot's implicit current figure.
The figure renders with a toolbar (it fades in on hover): zoom-to-rectangle, pan, step back and forward through
views, home, and download as PNG. Drag a box over the 2007-2008 runup and crash to see it:

![Same closing-price chart zoomed with the toolbar's box-zoom tool to the 2007-2008 crash period](img/quickstart_zoomed.webp)

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_grid_demand_explorer_zoomed.webp) Zoom one panel, redraw another in place](gallery/showcase_grid_demand_explorer.py)
[![](img/rotate_3d_after.webp) Drag to rotate a 3D surface](examples/03_rotate_3d.py)
[![](img/rectangle_selector_after.webp) Box-select with matplotlib's own selector](examples/04_rectangle_selector.py)
[![](img/dark_mode_dark.webp) Match light and dark theme](examples/05_dark_mode.py)
[![](img/accessor_clicked_after.webp) Click to inspect a point](examples/06_accessor_clicked.py)
[![](img/accessor_picked_after.webp) Identify a specific artist](examples/07_accessor_picked.py)
[![](img/accessor_limits_after.webp) Zoom is a reactive value](examples/08_accessor_limits.py)
[![](img/coordinate_select_table_after.webp) Box-select drives a filtered table](examples/14_coordinate_select_table.py)
[![](img/coordinate_click_detail_after.webp) Click drives a detail card](examples/13_coordinate_click_detail.py)
[![](img/gallery_template_zoom_and_click_after.webp) A zoom-and-click starting template](gallery/template_zoom_and_click.py)
[![](img/pandas_plot.webp) Anything built on matplotlib comes along for free](examples/02_pandas_plot.py)
:::

Anything that hands matplotlib a `Figure` or `Axes` -- pandas' own `.plot()`, seaborn, statsmodels, scikit-learn
displays -- renders the same way. 3D axes (`mplot3d`) rotate by dragging with no extra code, and matplotlib's
own interactive widgets (`RectangleSelector`, `SpanSelector`, sliders, buttons) work unmodified.

## Reacting to interaction

The output gains methods, called *accessors*, that read what the user does to the figure, much like
`input.my_slider()` reads an input. Call one from any reactive context (a `@render.*` function,
`@reactive.calc`, or `@reactive.effect`), and that context re-runs whenever the value changes.

### Click to inspect a point

```{.python file="examples/06_accessor_clicked.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny import req
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

t = np.linspace(0, 10, 300)
signal = np.sin(t) + 0.15 * np.random.default_rng(0).standard_normal(300)


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(t, signal, lw=1)
    return fig


@render.code
def reading():
    ev = req(plot.clicked())
    return f"x={ev.xdata:.2f}  y={ev.ydata:.2f}"
```

![Noisy oscillating line chart with a clicked point's coordinates, (4.8, -0.06), reported below the axes](img/accessor_clicked_after.webp)

`clicked()` is `None` until the first press, then a `matplotlib.backend_bases.MouseEvent` whose `.xdata`/`.ydata`
are in the data coordinates of the axes under the press (`.inaxes`). Every press fires -- it doesn't deduplicate,
so a double-click arrives as three presses. A press that starts a toolbar pan/zoom drag, or lands outside any
axes, doesn't count: if you've just used the zoom or pan tool, click it again to turn it off before clicking a
point, or the press is ignored.

### Zoom is a reactive value

```{.python file="examples/08_accessor_limits.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

t = np.linspace(0, 100, 5000)
y = np.sin(t) + 0.05 * t


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(t, y, lw=0.8)
    return fig


@render.code
def window():
    (x0, x1), (y0, y1) = plot.limits()
    return f"x: {x0:.1f} to {x1:.1f}\ny: {y0:.2f} to {y1:.2f}"
```

![Full range shown](img/accessor_limits_before.webp){fig-alt="Growing-amplitude oscillation shown in full, x-axis spanning -5 to 105 and y-axis -1.09 to 6.12"}
![Zoomed to one stretch](img/accessor_limits_after.webp){fig-alt="The same growing-amplitude oscillation zoomed to one stretch of the x-axis instead of the full range."}

`limits(ax=0)` is seeded from the figure's rendered limits, then updates after every zoom or pan step --
including ones made from Python (e.g. `ax.set_xlim(...)` in an effect). It can't be read inside the plot's own
render function (which builds a new figure every run); read it in another output or an effect instead. `ax`
indexes `.widget.figure.axes`, so `limits(ax=1)` reads a second subplot.

### Zoom drives a summary panel

```{.python file="examples/12_coordinate_zoom_summary.py"}
import numpy as np
import pandas as pd
from matplotlib.dates import num2date
from matplotlib.figure import Figure
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

# Two years of hourly demand with a seasonal cycle, a daily double-peak, and
# quiet weekends -- the kind of series where "what happened in this window?"
# only makes sense once you've zoomed into it.
hours = pd.date_range("2024-01-01", periods=24 * 365 * 2, freq="h")
hour_of_day = hours.hour.to_numpy()
rng = np.random.default_rng(3)
demand = (
    100
    + 20 * np.sin(2 * np.pi * hours.dayofyear.to_numpy() / 365)
    + 15 * np.sin(2 * np.pi * (hour_of_day - 6) / 24)
    + 10 * np.sin(4 * np.pi * (hour_of_day - 8) / 24)
    - 15 * (hours.dayofweek.to_numpy() >= 5)
    + rng.normal(0, 3, len(hours))
)


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(hours, demand, lw=0.3)
    ax.set_ylabel("Demand (MW)")
    return fig


@render.code
def summary():
    (x0, x1), _ = plot.limits()
    start, end = num2date(x0).replace(tzinfo=None), num2date(x1).replace(tzinfo=None)
    mask = (hours >= pd.Timestamp(start)) & (hours <= pd.Timestamp(end))
    visible = demand[mask]
    if visible.size == 0:
        return "Zoom in to see a summary of the visible window"
    return (
        f"{visible.size} hours visible\n"
        f"mean {visible.mean():.1f} MW, peak {visible.max():.1f} MW"
    )
```

![Full series](img/coordinate_zoom_summary_before.webp){fig-alt="Hourly power demand across 2024 and 2025 showing a seasonal wave, with a readout below summarizing the whole series: 17520 hours visible, mean 95.7 MW, peak 154.1 MW."}
![Zoomed in, summary updated](img/coordinate_zoom_summary_after.webp){fig-alt="The same demand chart zoomed into May to August 2024, with the readout below updated to 2030 hours visible, mean 97.5 MW, peak 141.7 MW."}

### Click drives a detail card

```{.python file="examples/13_coordinate_click_detail.py"}
import numpy as np
from matplotlib.cbook import get_sample_data
from matplotlib.dates import date2num
from matplotlib.figure import Figure
from shiny import req
from shiny import ui as core_ui
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

goog = get_sample_data("goog.npz")["price_data"]


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(goog["date"], goog["close"], lw=0.8)
    ax.set_ylabel("Close ($)")
    return fig


@render.ui
def detail():
    ev = req(plot.clicked())
    i = int(
        np.clip(np.searchsorted(date2num(goog["date"]), ev.xdata), 0, len(goog) - 1)
    )
    date = goog["date"][i]
    return core_ui.value_box(
        f"{date.item().strftime('%b %d, %Y')}", f"${goog['close'][i]:.2f}"
    )
```

Note the `from shiny import ui as core_ui` import: Shiny Express's own `ui.value_box` is a layout-time context
manager with no return value, so a `@render.ui` function that needs to build and return a `Tag` uses the plain
`shiny.ui` module instead.

![Nothing clicked yet](img/coordinate_click_detail_before.webp){fig-alt="Stock closing-price chart with no date clicked yet, so no detail card has appeared"}
![Price shown for a clicked date](img/coordinate_click_detail_after.webp){fig-alt="The same stock closing-price chart after clicking a date, with a detail card now showing the price for that date."}

### Box-select drives a filtered table

Matplotlib's own `RectangleSelector` works unmodified, since its callback is a plain Python function: it gets
the press and release events of the drag, in data coordinates, so you can turn them into a mask over your own
data and write it to a `reactive.value` -- no accessor needed. Here, dragging a box over the points recolors
them and filters a table:

```{.python file="examples/14_coordinate_select_table.py"}
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.widgets import RectangleSelector
from shiny import reactive
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

rng = np.random.default_rng(5)
cars = pd.DataFrame(
    {
        "model": [f"Car {i + 1}" for i in range(120)],
        "weight": rng.uniform(1.5, 5.0, 120).round(2),
    }
)
cars["mpg"] = (45 - 6 * cars["weight"] + rng.normal(0, 2.5, 120)).round(1)
selected = reactive.value(np.zeros(len(cars), dtype=bool))

with ui.layout_columns(col_widths=(7, 5)):

    @render_matplotlib
    def plot():
        fig = Figure(layout="constrained")
        ax = fig.subplots()
        points = ax.scatter(cars["weight"], cars["mpg"], alpha=0.7)
        ax.set_xlabel("Weight (1000 lbs)")
        ax.set_ylabel("Miles per gallon")

        def on_select(press, release):
            x0, x1 = sorted([press.xdata, release.xdata])
            y0, y1 = sorted([press.ydata, release.ydata])
            mask = cars["weight"].between(x0, x1) & cars["mpg"].between(y0, y1)
            points.set_facecolors(np.where(mask, "tab:orange", "tab:blue"))
            fig.canvas.draw_idle()
            selected.set(mask.to_numpy())

        fig._selector = RectangleSelector(ax, on_select, interactive=True)
        return fig

    with ui.card():

        @render.data_frame
        def table():
            return cars[selected()]
```

![Scatter plot of miles per gallon vs. weight with a pink selection box, the boxed cars filtering a table beside it](img/coordinate_select_table_after.webp)

This pattern pairs well with [itables](../itables/index.md) or [reactable](../reactable/index.md) in place of
the plain `@render.data_frame` table, for sorting and paging in the selected subset.

## Updating in place

The decorated function gains a read-only `.widget` attribute -- the rendered `Canvas` -- once it has rendered.
Editing its figure's artists and calling `.widget.draw_idle()` updates the picture without re-rendering the
widget: the user's zoom, pan position, and any pending selection survive, and no new comm handshake or JS
bundle has to ship to the browser. Re-rendering (returning a new figure from the decorated function) is
simpler, but rebuilds the `Canvas` from scratch, so the view resets.

Use in-place updates when the figure's zoom/pan state matters to the user (dashboards, exploratory tools);
re-render when the shape of the plot itself changes (different number of subplots, totally different data) or
when simplicity matters more than preserving view state.

```{.python file="examples/11_inplace_vs_rerender.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)
ui.input_slider("freq", "Frequency", 1, 10, 3)

x = np.linspace(0, 1, 400)


def base_plot():
    fig = Figure(layout="constrained", figsize=(4, 3))
    ax = fig.subplots()
    ax.plot(x, np.sin(2 * np.pi * 3 * x))
    ax.set_ylim(-1.1, 1.1)
    return fig


with ui.layout_columns():
    with ui.card(full_screen=True):
        ui.card_header("Re-render: rebuilds the figure, zoom resets")

        @render_matplotlib
        def rerendered():
            fig = Figure(layout="constrained", figsize=(4, 3))
            ax = fig.subplots()
            ax.plot(x, np.sin(2 * np.pi * input.freq() * x))
            ax.set_ylim(-1.1, 1.1)
            return fig

    with ui.card(full_screen=True):
        ui.card_header("In-place: edits the line, zoom survives")

        @render_matplotlib
        def inplace():
            # Doesn't depend on input.freq(): built once, edited afterward
            return base_plot()


@reactive.effect
def _():
    with reactive.isolate():
        canvas = inplace.widget
    if canvas is None:
        return
    line = canvas.figure.axes[0].lines[0]
    line.set_ydata(np.sin(2 * np.pi * input.freq() * x))
    canvas.draw_idle()
```

Both panels zoomed to the same region, then the frequency slider moved from 3 to 8:

![Both panels zoomed in](img/inplace_vs_rerender_zoomed.webp){fig-alt="Two plots under a Frequency slider set to 3, a re-rendered figure on the left and an in-place figure on the right, both zoomed to the same region of steep blue line segments."}
![Frequency raised to 8](img/inplace_vs_rerender_after_slider.webp){fig-alt="The same two plots after raising the slider to 8: the left plot resets to its full x-axis range while the right keeps its zoomed window with a restyled line."}

The left panel snaps back to the full x-axis range (a fresh `Figure`, fresh axes limits); the right panel keeps
the exact zoomed window while its line restyles underneath. `reactive.isolate()` around the `.widget` read keeps
the effect from depending on *every* render of `inplace` (it would otherwise re-run whenever the widget identity
changed, pointlessly) -- read inputs normally outside the isolate block so the effect still re-runs when they
change. The same pattern drives animation and streaming: a `reactive.effect` that calls
`reactive.invalidate_later(dt)` and edits the figure on each tick delivers updates to the browser as they
happen -- call `relim()`/`autoscale_view()` first if the data range changes.

## Accessor reference

| Accessor | Returns | Before any interaction | Across re-render | Default rate policy |
|---|---|---|---|---|
| `clicked()` | `matplotlib.backend_bases.MouseEvent` | `None` | kept | not rate-limited |
| `picked()` | `matplotlib.backend_bases.PickEvent` | `None` | kept | not rate-limited |
| `limits(ax=0)` | `((x0, x1), (y0, y1))` for axes `ax` | seeded value (the figure's rendered limits) | re-seeded | debounced, 250 ms |

### `picked()`

Only artists created with `picker=` are pickable (e.g. `ax.scatter(..., picker=5)`, where `5` is the hit-test
tolerance in points):

```{.python file="examples/07_accessor_picked.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny import req
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

cities = ["Austin", "Boise", "Chicago", "Denver", "Eugene", "Fargo"]
pop = np.array([980, 235, 2700, 715, 175, 125])
growth = np.array([2.8, 3.1, 0.4, 2.2, 1.6, 0.9])


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.scatter(pop, growth, s=80, picker=5)
    ax.set_xlabel("Population (thousands)")
    ax.set_ylabel("Growth rate (%)")
    return fig


@render.code
def picked():
    ev = req(plot.picked())
    i = ev.ind[0]
    return f"{cities[i]}: {pop[i]}k people, {growth[i]}% growth"
```

![Scatter of growth rate vs. population with one picked point identified as Eugene, 175k people, 1.6% growth](img/accessor_picked_after.webp)

`.ind` is a tuple of indices into the picked artist's data arrays -- for an exact line, usually one index; for a
dense scatter, every point under the cursor.

### Across a re-render

`clicked()` and `picked()` attach the moment the figure renders and record a press whether or not anything has
read them yet -- there's no warm-up read needed. Across a re-render, both **keep** their last value: the event
then describes the *previous* render's figure, so prefer an ID-keyed lookup over a positional index if your data
can change shape between renders. `limits()` behaves differently, because it's the figure's own view state, not
something the user did: it **re-seeds** from the new figure's limits rather than carrying over the old zoom.

## Tuning accessors

### Reading on demand

Because every accessor is live from the moment the figure renders, it's safe to read one anywhere -- a button
handler, a download handler, a `@reactive.event` -- not just from an output that's always on screen. Here, a
"Save current view" button reads `plot.limits()` on click and appends it to a running list, with no warm-up
`@reactive.effect` needed to make the first read work:

```{.python file="examples/16_read_on_demand.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)
ui.input_action_button("save", "Save current view")

t = np.linspace(0, 50, 4000)
y = np.sin(t) + 0.3 * np.sin(5 * t) + 0.02 * t**1.2
bookmarks = reactive.value([])


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(t, y, lw=0.8)
    return fig


@reactive.effect
@reactive.event(input.save)
def _save_view():
    (x0, x1), _ = plot.limits()
    bookmarks.set([*bookmarks(), f"{x0:.1f} to {x1:.1f}"])


@render.code
def saved():
    views = bookmarks()
    if not views:
        return "No views saved yet -- zoom in, then click Save."
    return "\n".join(f"{i + 1}. {v}" for i, v in enumerate(views))
```

![Oscillating chart with a "Save current view" button and a running list of two saved zoom ranges below it](img/read_on_demand_after.webp)

Clicking **Save** before any zoom records the figure's full extent (`limits()` is already seeded, not `None`);
zooming in and clicking **Save** again appends the new window.

### Rate limiting

`limits()` is debounced 250 ms by default -- a zoom-to-rectangle drag fires many `xlim_changed`/`ylim_changed`
events, and only the settled value after the pause reaches Python. Pass `rate_delay=0` to react to every event
instead (e.g. to drive a second plot smoothly while panning), or `rate_policy="throttle"` to get evenly-spaced
updates during a long drag rather than waiting for it to stop:

```{.python file="examples/10_rate_limiting.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny.express import render, ui
from shinywidgets import as_widget, render_matplotlib

ui.page_opts(fillable=True)

t = np.linspace(0, 10, 2000)
y = np.sin(t)
counts = {"default": 0, "fast": 0}


def make_plot():
    fig = Figure(layout="constrained", figsize=(4, 3))
    ax = fig.subplots()
    ax.plot(t, y)
    canvas = as_widget(fig)
    canvas.toolbar_visible = "visible"  # skip the hover-to-reveal fade
    return canvas


with ui.layout_columns():
    with ui.card():
        ui.card_header("default: debounced 250ms")

        @render_matplotlib
        def default_out():
            return make_plot()

        @render.code
        def default_count():
            default_out.limits()
            counts["default"] += 1
            return f"limits() recomputed {counts['default']} times"

    with ui.card():
        ui.card_header("rate_delay=0: every event")

        @render_matplotlib(rate_delay=0)
        def fast_out():
            return make_plot()

        @render.code
        def fast_count():
            fast_out.limits()
            counts["fast"] += 1
            return f"limits() recomputed {counts['fast']} times"
```

Panning the same distance on both plots: the debounced plot recomputes once the drag settles, while the
`rate_delay=0` plot recomputes continuously, once per intermediate event along the drag.

![Side-by-side panels: a 250ms-debounced plot recomputed twice, versus an unthrottled one that recomputed 16 times for the same drag](img/rate_limiting.webp)

### Beyond the accessors

`.read()` (which falls through to `reactive_read()` for names that aren't accessors) has nothing useful to read
on the `Canvas` -- its synced traits are all chrome (`header_visible`, `toolbar_position`, ...) or private. For
anything the three accessors don't cover, connect matplotlib's own callbacks and set a `reactive.value` from
them, the same way `RectangleSelector` drove the filtered table above:

```{.python file="examples/04_rectangle_selector.py"}
import numpy as np
from matplotlib.figure import Figure
from matplotlib.widgets import RectangleSelector
from shiny import reactive
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

# matplotlib's own widgets (selectors, sliders, buttons, ...) work unmodified:
# their callbacks are plain Python functions, so they can set reactive values.
rng = np.random.default_rng(2)
weight = rng.uniform(1.5, 5.0, 150)
mpg = 45 - 6 * weight + rng.normal(0, 2.5, 150)
n_selected = reactive.value(0)


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    points = ax.scatter(weight, mpg, alpha=0.7)
    ax.set_xlabel("Weight (1000 lbs)")
    ax.set_ylabel("Miles per gallon")

    def on_select(press, release):
        x0, x1 = sorted([press.xdata, release.xdata])
        y0, y1 = sorted([press.ydata, release.ydata])
        mask = (weight >= x0) & (weight <= x1) & (mpg >= y0) & (mpg <= y1)
        points.set_facecolors(np.where(mask, "tab:orange", "tab:blue"))
        fig.canvas.draw_idle()
        n_selected.set(int(mask.sum()))

    # Keep a reference: matplotlib selectors stop working once garbage collected
    fig._selector = RectangleSelector(ax, on_select, interactive=True)
    return fig


@render.text
def summary():
    return f"{n_selected()} cars in the box"
```

![No points selected](img/rectangle_selector_before.webp){fig-alt="Miles-per-gallon vs. weight scatter plot with matplotlib's own rectangle selector active and zero cars currently boxed"}
![Points inside the box highlighted](img/rectangle_selector_after.webp){fig-alt="The same scatter plot after dragging a box with the rectangle selector, with the points inside the box now highlighted."}

Keep a reference to the selector (`fig._selector = ...` above): matplotlib selectors stop working once garbage
collected. The same goes for connecting a raw event, such as mouse movement:

```{.python file="examples/09_beyond_accessors_hover.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny import reactive
from shiny.express import render, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)

t = np.linspace(0, 10, 300)
y = np.sin(t)
hover = reactive.value("move the mouse over the plot")


@render_matplotlib
def plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(t, y)

    def on_move(event):
        if event.inaxes is None:
            return
        hover.set(f"x={event.xdata:.2f}  y={event.ydata:.2f}")

    fig.canvas.mpl_connect("motion_notify_event", on_move)
    return fig


@render.code
def coords():
    return hover()
```

![Oscillating line chart with a hover readout reporting the cursor's data coordinates, x=3.61, y=0.16](img/beyond_accessors_hover.webp)

Other hooks worth knowing: `"key_press_event"` (the figure needs focus -- click it first), `"scroll_event"`
(disabled by default; set `canvas.capture_scroll = True`), and `ax.callbacks.connect("ylim_changed", ...)` if
you need the y-limits without the x (`limits()` returns both together).

## Large data

`@render_matplotlib` has no large-data mode of its own: ipympl redraws the whole figure to a bitmap on every
pan, zoom, or `draw_idle()` call, with no WebGL context and no server-side rasterization step. For a genuinely
large series, either widget gets cheaper as data grows: Shiny's own `@render.plot` (same matplotlib drawing
underneath, a static PNG per render instead of a live canvas), or a sibling built for scale, such as
[bokeh](../bokeh/index.md#large-data)'s `output_backend="webgl"`, [plotly](../plotly/index.md#large-data)'s
`Scattergl`, or [datashader](../datashader/index.md) if the shape you want is a density raster. See
[Large data & performance](../../guide/performance/index.md#three-approaches-to-large-data) for how those
approaches compare.

## Layout and sizing

```{.python file="examples/15_layout_sizing.py"}
import numpy as np
from matplotlib.figure import Figure
from shiny.express import ui
from shinywidgets import as_widget, render_matplotlib

ui.page_opts(fillable=True)

t = np.linspace(0, 10, 300)


def line_plot():
    fig = Figure(layout="constrained")
    ax = fig.subplots()
    ax.plot(t, np.sin(t))
    return fig


with ui.layout_columns():
    with ui.card(full_screen=True):
        ui.card_header("Fills its card (default)")

        @render_matplotlib
        def fills():
            return line_plot()

    with ui.card():
        ui.card_header("Explicit height, no footer")

        @render_matplotlib(height="220px", fillable=True)
        def fixed_height():
            canvas = as_widget(line_plot())
            canvas.footer_visible = False  # header is already hidden by default
            return canvas
```

![Two cards comparing a chart that fills its card's height against one with an explicit height and no footer](img/layout_sizing.webp)

- With no `height` (the default), the figure fills and resizes with its container, ignoring `figsize`. This is
  what you want inside a `ui.card()` or a fillable page.
- With an explicit `height`, the figure keeps its `figsize` **unless** you also pass `fillable=True` -- without
  it, the figure silently renders at its full `figsize` regardless of the requested height, rather than being
  constrained to it. Pass both together to get a specific box size.
- `full_screen=True` on the containing `ui.card()` works as expected; the figure re-fits when the card expands.
- A coerced canvas's "Figure N" header is hidden by default. If you want it back (e.g. to match a notebook
  screenshot), pass `header_visible=True` via `as_widget()`. The cursor-position footer stays visible by
  default; hide it the same way, with `canvas.footer_visible = False`, as above.

### Matching dark mode

Build the figure under `plt.style.context()` and make its background transparent so the card's own color shows
through:

```{.python file="examples/05_dark_mode.py"}
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from shiny.express import input, ui
from shinywidgets import render_matplotlib

ui.page_opts(fillable=True)
ui.input_dark_mode(id="mode")

t = np.linspace(0, 2 * np.pi, 200)


@render_matplotlib
def plot():
    style = "dark_background" if input.mode() == "dark" else "default"
    with plt.style.context(style):
        fig = Figure(layout="constrained")
        ax = fig.subplots()
        ax.plot(t, np.sin(t))
        ax.plot(t, np.cos(t))
    # Transparent background so the card's own color shows through instead of
    # matplotlib's opaque white/black
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    return fig
```

![Light](img/dark_mode_light.webp){fig-alt="Light-theme chart with blue and orange sine and cosine curves crossing twice"}
![Dark](img/dark_mode_dark.webp){fig-alt="Same crossing curves redrawn on a dark theme, now in teal and yellow with a moon icon toggle"}

Re-rendering on a mode switch resets zoom, since it rebuilds the figure; see [Updating in
place](#updating-in-place) to change styling without losing the user's view.

## Gotchas

- Pyplot figures are closed automatically once rendered, the same way `@render.plot` closes its figure. Prefer
  `Figure()` or an explicit `plt.subplots()` over implicit current-figure idioms (`plt.plot()`, `plt.gca()`, a
  seaborn call without `ax=`): those share state across the whole process, so a concurrent session can still
  interact with another session's figure before it closes.
- Without `layout="constrained"` (or a tight-layout call), labels can get clipped when the figure resizes to
  fill a card. Set `layout="constrained"` when you create the `Figure`, as the examples above do.

## Learn more

- [Matplotlib documentation](https://matplotlib.org/stable/)
- [ipympl documentation](https://matplotlib.org/ipympl/)
- [plotnine guide](../plotnine/index.md) -- grammar-of-graphics plots on the same ipympl engine, sharing
  `clicked()` and `limits()`
- Shiny's [`@render.plot`](https://shiny.posit.co/py/api/express/express.render.plot.html) -- the static,
  higher-concurrency alternative
