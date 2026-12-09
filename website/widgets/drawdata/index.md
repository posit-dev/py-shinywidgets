---
title: drawdata
pagetitle: "drawdata in Shiny for Python"
decorator: render_drawdata
extra: shinywidgets[drawdata]
category: Input & drawing
upstream: https://koaning.github.io/drawdata/
hero: img/gallery_template_classifier_playground_after.webp
tagline: Draw a dataset with your mouse and watch Python -- and a live model -- respond to every stroke.
accessors: []
description: "Draw a dataset with your mouse and watch Python -- and a live model -- respond to every stroke."
image: "img/gallery_template_classifier_playground_after.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: drawdata
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[drawdata](https://koaning.github.io/drawdata/) lets you draw a dataset by hand instead of loading one.
`ScatterWidget` draws up to four classes of labeled points; `BarWidget` sculpts a histogram by dragging its
bars -- both built for showing what a decision boundary, a regression line, or a k-means fit actually looks
like as you draw it.

![Two hand-drawn point classes next to a live k-NN decision boundary that updates as the classifier playground redraws](img/gallery_template_classifier_playground_after.webp)

*A k-NN decision boundary, refit on every stroke. [Try the app](gallery/template_classifier_playground.py).*

## Installation

```sh
pip install 'shinywidgets[drawdata]'
```

## Quick start

```{.python file="examples/01_quickstart.py"}
from __future__ import annotations

from drawdata import ScatterWidget
from shiny.express import render, ui
from shinywidgets import render_drawdata

ui.page_opts(fillable=True)

with ui.card(full_screen=True):
    ui.card_header("Draw a dataset (pick a class, then drag)")

    @render_drawdata
    def canvas():
        return ScatterWidget(width=800, height=400, n_classes=2)


@render.code
def summary():
    # .read("data") re-runs this whenever a new drawing batch syncs; a
    # plain `canvas.widget.data` read would only ever see the first value.
    df = canvas.read("data")
    return f"{len(df)} points drawn"
```

Pick a class (`a` or `b`), drag the brush across the canvas, and the point count below updates:

![A scatter canvas with 20 hand-drawn points across two classes, built with a few lines of drawdata code](img/01_quickstart_after.webp)

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_model_explorer_classify_after.webp) One canvas, three ML tasks](gallery/showcase_model_explorer.py)
[![](img/07_classifier_boundary_after.webp) A live k-NN decision boundary](examples/07_classifier_boundary.py)
[![](img/08_regression_fit_after.webp) A live quadratic fit as you draw](examples/08_regression_fit.py)
[![](img/09_compare_distributions_after.webp) Compare two sculpted distributions](examples/09_compare_distributions.py)
[![](img/10_clustering_after.webp) Live k-means clustering](examples/10_clustering.py)
[![](img/11_fit_on_demand_after.webp) Fit a model only when asked](examples/11_fit_on_demand.py)
[![](img/02_live_dataframe_after.webp) A live dataframe of every stroke](examples/02_live_dataframe.py)
[![](img/03_bar_sculpting_after.webp) Sculpt a distribution with draggable bars](examples/03_bar_sculpting.py)
[![](img/06_clear_and_reset_after.webp) Clear a canvas, reset a histogram](examples/06_clear_and_reset.py)
[![](img/04_reading_drawn_data_after.webp) Watch the one-batch sync lag](examples/04_reading_drawn_data.py)
:::

## Sculpting with `BarWidget`

`BarWidget` is the other half of the library: drag bars up and down to build a histogram shape instead of
placing points. Pass a single-element `collection_names` for one plain distribution; the default, two names,
adds a button to switch between two distributions.

```{.python file="examples/03_bar_sculpting.py"}
        @render_drawdata
        def hist():
            # A single collection name hides the collection-switcher and
            # Clear buttons that show up with the default two names.
            return BarWidget(collection_names=["height_cm"], y_max=2.0, n_bins=20)
```

![A histogram sculpted by dragging its bars, next to a live summary reporting 19 of 20 bins raised and a mean height of 8.97](img/03_bar_sculpting_after.webp)

## Reacting to interaction

`render_drawdata` declares no accessor methods: every interaction goes through `canvas.read("<trait>")`.

### A live dataframe

Every stroke becomes rows in a plain Python list of dicts -- `{x, y, color, label, batch}` -- so a table of the
drawing is one `.read()` away.

```{.python file="examples/02_live_dataframe.py"}
        @render.data_frame
        def table():
            # canvas.widget.data_as_pandas is the same frame, but it's a plain
            # (non-reactive) property read -- it would compute once and never
            # update. Build the frame from .read("data") instead.
            data = canvas.read("data")
            return render.DataGrid(pd.DataFrame(data), height="100%")
```

![A hand-drawn scatter of up to 4 classes next to a live data frame table listing every stroke's x, y, color, and label](img/02_live_dataframe_after.webp)

## Updating in place

- `ScatterWidget` accepts live writes: `canvas.widget.data = []` clears the browser canvas immediately, with
  no re-render needed.
- `BarWidget` ignores writes after its first render, so resetting one means re-rendering it -- return a new
  `BarWidget()` from the render function.

```{.python file="examples/06_clear_and_reset.py"}
from __future__ import annotations

from drawdata import BarWidget, ScatterWidget
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_drawdata

ui.page_opts(fillable=True)

# BarWidget ignores Python-side trait writes after it first renders (its
# frontend registers no `change:` handlers), so the only way to reset one is
# to re-render it. Bumping this counter -- read, but otherwise unused, inside
# the render function -- forces exactly that.
bar_generation = reactive.Value(0)

with ui.layout_columns():
    with ui.card():
        ui.card_header("ScatterWidget: cleared in place")

        @render_drawdata
        def canvas():
            return ScatterWidget(width=800, height=400, n_classes=2)

        ui.input_action_button("clear_canvas", "Clear")

    with ui.card():
        ui.card_header("BarWidget: reset by re-rendering")

        @render_drawdata
        def hist():
            bar_generation()
            return BarWidget(collection_names=["dist"])

        ui.input_action_button("reset_hist", "Reset")


@render.code
def counts():
    s = canvas.read("data")
    b = [d for d in hist.read("data") if d["value"] != 0]
    return f"scatter: {len(s)} points  |  bar: {len(b)} raised bins"


@reactive.effect
@reactive.event(input.clear_canvas)
def _clear_canvas():
    # ScatterWidget *does* have a change:data handler, so this both updates
    # the Python-side trait and clears the browser canvas immediately.
    canvas.widget.data = []


@reactive.effect
@reactive.event(input.reset_hist)
def _reset_hist():
    bar_generation.set(bar_generation() + 1)
```

![Scatter and bar both drawn](img/06_clear_and_reset_before.webp){fig-alt="A ScatterWidget canvas with two classes of drawn points beside a BarWidget with four raised bars, above a status line reading scatter: 16 points | bar: 4 raised bins."}
![Both cleared](img/06_clear_and_reset_after.webp){fig-alt="Both widgets reset: the scatter canvas cleared in place and the bar chart reset by re-rendering, both now empty"}

## Linking widgets

Each pattern here draws into a `ScatterWidget` or `BarWidget` and feeds a second, independent output that
updates on every synced batch. These examples also fit a model with scikit-learn -- `pip install
scikit-learn` if you don't already have it, alongside plotly, matplotlib, or altair for the view itself.

### Decision boundary (plotly)

Draw two classes; a k-NN classifier refits on every stroke and plotly draws its decision regions underneath the
points. `scaleanchor="x"` on the y-axis keeps the plot's aspect ratio matched to the canvas, so the boundary
lines up visually with where you drew.

```{.python file="examples/07_classifier_boundary.py"}
        @render_plotly
        def boundary():
            df = pd.DataFrame(canvas.read("data"))
            fig = go.Figure()
            fig.update_xaxes(range=[0, W], visible=False)
            fig.update_yaxes(range=[0, H], visible=False, scaleanchor="x")
            fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
            if df.empty or df["label"].nunique() < 2:
                fig.add_annotation(
                    text="draw points of both classes",
                    x=W / 2,
                    y=H / 2,
                    showarrow=False,
                )
                return fig

            X = df[["x", "y"]].to_numpy()
            y = df["label"].to_numpy()
            clf = KNeighborsClassifier(n_neighbors=min(5, len(X))).fit(X, y)

            gx, gy = np.meshgrid(np.linspace(0, W, 120), np.linspace(0, H, 60))
            grid = np.c_[gx.ravel(), gy.ravel()]
            _, pred_idx = np.unique(clf.predict(grid), return_inverse=True)
            fig.add_contour(
                x=gx[0],
                y=gy[:, 0],
                z=pred_idx.reshape(gx.shape),
                showscale=False,
                opacity=0.35,
                colorscale="Portland",
            )
            for label, group in df.groupby("label"):
                fig.add_scatter(
                    x=group["x"],
                    y=group["y"],
                    mode="markers",
                    marker=dict(color=group["color"].iloc[0], size=8),
                    name=label,
                )
            return fig
```

![Only one class drawn](img/07_classifier_boundary_before.webp){fig-alt="A drawing canvas for class a with no points yet, beside an empty k-NN decision boundary panel that asks for points of both classes."}
![Decision boundary fit across both classes](img/07_classifier_boundary_after.webp){fig-alt="The same pair after drawing both classes, with the k-NN decision regions now shaded underneath the points."}

The [gallery template](gallery/template_classifier_playground.py) adds a neighbor-count slider and a clear
button to this pattern.

### Fit on demand

The classifier above refits on *every* synced batch -- fine for k-NN, but a heavier model (a grid search, a
GPU model, a slow custom fit) would make every stroke pause the UI. Gate the read behind a button instead with
`@reactive.event(input.fit)`: nothing reads `canvas.read("data")` until the user clicks "Fit model", but
because a synced trait holds whatever the browser last reported the moment the widget renders -- not just from
the output's first read -- every point drawn before that click is still there when it finally runs.

```{.python file="examples/11_fit_on_demand.py"}
        @render_plotly
        @reactive.event(input.fit)
        def boundary():
            # Nothing reads "data" until this click -- not a warm-up read,
            # not a visible output, nothing -- but every point drawn before
            # the click is still here: a synced trait holds the latest value
            # the moment the widget renders, whether or not anything has
            # read it yet. That's what makes "fit only when asked" safe
            # instead of needing a k-NN refit on every single stroke.
            df = pd.DataFrame(canvas.read("data"))
```

![Nothing read yet](img/11_fit_on_demand_before.webp){fig-alt="Two hand-drawn classes on the canvas, with the decision boundary panel still blank before clicking Fit model"}
![Fit model clicked](img/11_fit_on_demand_after.webp){fig-alt="After clicking Fit model, the decision boundary panel now shows a fitted boundary between the two drawn classes"}

### Regression fit (matplotlib)

With `n_classes=1`, every point is the same color; drawdata's own `data_as_X_y` property then reinterprets the
drawing as regression data (`X` = the x-coordinates, `y` = the y-coordinates) instead of classification data.
Draw a trend left to right and a quadratic curve refits underneath it.

```{.python file="examples/08_regression_fit.py"}
        @render_matplotlib
        def fit():
            # A dependency on "data" also covers data_as_X_y, computed from
            # the same trait; with one color drawn, it returns (X, y) for
            # regression instead of (X, hex colors) for classification.
            canvas.read("data")
            X, y = canvas.widget.data_as_X_y

            fig, ax = plt.subplots(figsize=(5, 2.5))
            ax.set_xlim(0, W)
            ax.set_ylim(0, H)
            if len(X) < 3:
                ax.text(
                    W / 2, H / 2, "draw at least 3 points", ha="center", color="grey"
                )
                return fig
            x = X.ravel()
            coeffs = np.polyfit(x, y, deg=2)
            xs = np.linspace(x.min(), x.max(), 100)
            ax.scatter(x, y, s=12, color="#1f77b4")
            ax.plot(xs, np.polyval(coeffs, xs), color="#d62728", linewidth=2)
            return fig
```

![A hand-drawn trend of points next to a quadratic curve refit through them after every stroke](img/08_regression_fit_after.webp)

### Sculpted distributions (altair)

`BarWidget`'s default `collection_names` (`["collection1", "collection2"]`) gives you a button to switch which
distribution you're currently sculpting -- useful for drawing two distributions to compare side by side. Altair
redraws both, overlaid with opacity, from the same `data` trait every other example uses.

```{.python file="examples/09_compare_distributions.py"}
        @render_altair
        def overlay():
            df = pd.DataFrame(hist.read("data"))
            chart = (
                alt.Chart(df)
                .mark_bar(opacity=0.7)
                .encode(
                    x=alt.X("bin:O", title=None),
                    y=alt.Y("value:Q", title=None, stack=None),
                    color=alt.Color("collection:N", legend=alt.Legend(title=None)),
                )
            )
            return chart
```

![Two sculpted distributions compared as overlaid bar charts of their per-bin means](img/09_compare_distributions_after.webp)

### Live clustering (altair)

Clustering doesn't need labels at all: draw a single-color cloud of points (`n_classes=1`) and k-means (`k`
from a slider) assigns and colors clusters live.

```{.python file="examples/10_clustering.py"}
        @render_altair
        def clusters():
            df = pd.DataFrame(canvas.read("data"))
            base = (
                alt.Chart()
                .mark_point()
                .encode(
                    x=alt.X("x:Q", scale=alt.Scale(domain=[0, W])),
                    y=alt.Y("y:Q", scale=alt.Scale(domain=[0, H])),
                )
            )
            if len(df) < input.k():
                return base
            labels = KMeans(n_clusters=input.k(), n_init=5, random_state=0).fit_predict(
                df[["x", "y"]]
            )
            df["cluster"] = [str(c) for c in labels]
            return (
                alt.Chart(df)
                .mark_point(filled=True, size=60)
                .encode(
                    x=alt.X("x:Q", scale=alt.Scale(domain=[0, W])),
                    y=alt.Y("y:Q", scale=alt.Scale(domain=[0, H])),
                    color=alt.Color("cluster:N", legend=None),
                )
            )
```

![An unlabeled cloud of hand-drawn points re-clustered into colored k-means groups after every stroke](img/10_clustering_after.webp)

## Reading widget state

`render_drawdata` declares no named accessor methods -- read a trait directly with `canvas.read("<trait>")`.
Both widgets also expose non-reactive convenience properties -- `.data_as_pandas`, `.data_as_polars`, and
(scatter only) `.data_as_X_y` -- that compute once from the trait's current value; call one after you've
already taken a dependency with `.read("data")` elsewhere in the function (as in
[the regression example](#regression-fit-matplotlib)), not on its own.

| Trait | Returns | Fires when | Default rate policy |
|---|---|---|---|
| `data` (`ScatterWidget`) | `list[dict]` with `x`, `y` (data-space, y-up), `color` (hex), `label` (`"a"`-`"d"`), `batch` (int) | a drawing batch (stroke) syncs, or undo/reset is clicked | not rate-limited by default |
| `data` (`BarWidget`) | `list[dict]` with `collection`, `value`, `bin`, `color` -- one entry per bin per collection, always present (defaults to `0`) | on every pointer move while dragging a bar | not rate-limited by default |
| `brushsize` (`ScatterWidget`) | `int`, default `40` | dragging the brush-size slider | not rate-limited by default |

### `data` (`ScatterWidget`)

`ScatterWidget` loses track of your *first* drawing batch. Draw one stroke and `canvas.read("data")` still
reports the old (possibly empty) value; draw a second stroke and Python receives *all* points from both. Undo
and reset sync immediately, so they're not affected. There's no way to force an earlier sync from Python.

```{.python file="examples/04_reading_drawn_data.py"}
@render.code
def state():
    # Each call to .read("data") re-runs this on every *synced* change to
    # "data" -- but the very first stroke of a session doesn't sync until a
    # second one starts (see the guide's "Reading widget state" section for why).
    data = canvas.read("data")
    batches = sorted({d["batch"] for d in data})
    return f"{len(data)} points synced to Python, across batches {batches}"
```

![First stroke not yet synced](img/04_reading_drawn_data_after_stroke1.webp){fig-alt="A drawing canvas with a few blue points after the first stroke, above a status line reading 0 points synced to Python, across batches []."}
![Second stroke flushes both](img/04_reading_drawn_data_after.webp){fig-alt="The same canvas after a second stroke, with the status line now reporting the points from both strokes synced to Python."}

### `data` (`BarWidget`)

Unlike `ScatterWidget`, every pointer move during a drag writes a new value -- there's no batching and no sync
lag. See [Updating in place](#updating-in-place) for why resetting a `BarWidget` needs a re-render rather than
a trait write.

## Tuning reads

### Reading on demand

A synced trait holds whatever the browser last reported the moment the widget renders, whether or not
anything has read it yet -- see [Fit on demand](#fit-on-demand) above, which gates a model fit behind a
button without losing any drawing made before the click.

### Rate limiting

`rate_policy`/`rate_delay` on `@render_drawdata` rate-limit `.read()` for *every* trait on that widget, same as
every other renderer's `.read()` tier -- there's no default throttle unless you set one. It matters most for
`BarWidget`, whose `data` trait writes on every pointer move during a drag, not just on release.

```{.python file="examples/05_rate_limiting.py"}
with ui.layout_columns():
    with ui.card():
        ui.card_header("Unthrottled")

        @render_drawdata
        def unthrottled():
            return BarWidget(collection_names=["dist"])

        @render.code
        def n_unthrottled():
            unthrottled.read("data")
            counts["unthrottled"] += 1
            return f".read() ran {counts['unthrottled']} times"

    with ui.card():
        ui.card_header("Throttled: rate_policy='throttle', rate_delay=1")

        @render_drawdata(rate_policy="throttle", rate_delay=1)
        def throttled():
            return BarWidget(collection_names=["dist"])

        @render.code
        def n_throttled():
            throttled.read("data")
            counts["throttled"] += 1
            return f".read() ran {counts['throttled']} times"
```

![During the drag](img/05_rate_limiting_during.webp){fig-alt="Mid-drag, the unthrottled read count has already reached 34 while the throttled count lags behind at 5"}
![Drag settles](img/05_rate_limiting_after.webp){fig-alt="Once the drag settles, the throttled read count catches up to 6 while the unthrottled count stays at 34"}

## Layout and sizing

The constructor's `width`/`height` set the *data coordinate space* you draw in, not a fixed display size:
`render_drawdata` scales the widget to fill the output's width, keeping that aspect ratio, and to fit the
output's height too in a fill layout or when you pass an explicit `height`.

- Pick the constructor's `width`/`height` for the coordinate range and aspect ratio you want to draw in, not
  for a target pixel size -- `ScatterWidget(width=1000, height=500)` draws in a 2:1 box no matter how large or
  small the rendered output ends up.
- `BarWidget`'s bars are keyed by index (`bin`), independent of display size, so sizing never affects how a
  drawn distribution reads back.
- Use `ui.card(full_screen=True)` and `fill=True` as you would for any other widget.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use drawdata:

::: {#gallery-apps}
:::

## Learn more

- [drawdata docs / live demo](https://koaning.github.io/drawdata/)
- [drawdata on GitHub](https://github.com/koaning/drawdata)
- [render-widget guide](../../guide/any-widget/index.md) -- the general `.read()` pattern used throughout this
  guide
- [ipycanvas](../ipycanvas/index.md) -- for free-form drawing or annotation; drawdata's canvas only ever
  produces points or bar heights, not arbitrary paths
- [plotly](../plotly/index.md), [matplotlib](../matplotlib/index.md), [altair](../altair/index.md) -- the model
  views paired with drawdata above
