---
title: ipycanvas
decorator: render_ipycanvas
extra: shinywidgets[ipycanvas]
category: Input & drawing
upstream: https://ipycanvas.readthedocs.io
hero: img/hero.webp
tagline: Draw on a live HTML canvas from Python, and read mouse and keyboard events straight back into Shiny's reactive graph.
accessors: []
description: "Draw on a live HTML canvas from Python, and read mouse and keyboard events straight back into Shiny's reactive graph."
image: "img/hero.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: ipycanvas
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[ipycanvas](https://ipycanvas.readthedocs.io) is a Python binding to the browser's HTML5 Canvas 2D API, from the
same maintainers as ipyleaflet and ipywidgets. Where most widgets in this roster wrap an existing visualization
library, ipycanvas *is* the raw surface: rectangles, circles, paths, text, gradients, and pixel buffers, drawn
with plain method calls on a `Canvas` object -- a fit for freehand sketch pads, pixel editors, cellular automata,
and click-to-annotate tools that don't match an existing charting library. Draw commands batch over a binary
comm channel, so even thousands of shapes or a full-resolution image land quickly.

`@render_ipycanvas` renders a `Canvas`, `MultiCanvas`, `RoughCanvas`, or `MultiRoughCanvas`. The canvas's
`width`/`height` are drawing-buffer pixels, not layout sizes: shinywidgets fills the output's container and
centers the canvas within it, shrinking to fit (aspect preserved) rather than stretching the bitmap. The
decorated function's `.widget` is a live handle to the rendered canvas -- draw on it from anywhere (a
`reactive.effect`, a button handler, an `asyncio` task) and the browser updates in place, with no re-render.

ipycanvas has no reactive accessors: there's no single selection or viewport to expose. Its interaction model is
raw browser events instead -- `on_mouse_down`, `on_mouse_move`, `on_key_down`, and the rest -- each a plain
Python callback. "Reacting to interaction" below teaches the one recipe that turns those callbacks into Shiny
reactive values.

![hero](img/hero.webp)

*A tiny scikit-learn model guesses the digit as you draw it. [Try the app](gallery/showcase_digit_sketchpad.py).*

## Installation

```sh
pip install 'shinywidgets[ipycanvas]'
```

ipycanvas is pure Python with no native dependencies, so this resolves on every Python version shinywidgets
supports.

## Quick start

A `Canvas` is a drawing surface sized in buffer pixels. Draw on it once at render time with the same method calls
you'd use in a Jupyter notebook:

```{.python file="examples/01_quickstart.py"}
from ipycanvas import Canvas
from shiny.express import ui
from shinywidgets import render_ipycanvas

ui.page_opts(title="ipycanvas quickstart", fillable=True)

with ui.card(full_screen=True):

    @render_ipycanvas
    def canvas():
        c = Canvas(width=400, height=250)
        c.fill_style = "#f4f1ea"
        c.fill_rect(0, 0, 400, 250)
        c.fill_style = "steelblue"
        c.fill_rect(20, 20, 140, 90)
        c.fill_style = "#e67e22"
        c.fill_circle(260, 90, 55)
        c.font = "20px sans-serif"
        c.fill_style = "#222"
        c.fill_text("Hello from Python", 20, 160)
        return c
```

![quickstart](img/quickstart.webp)

In a filling layout (`ui.card(full_screen=True)`, no explicit `output_widget(height=)`), the canvas keeps its
400x250 buffer size and centers itself in the available space -- it never stretches to fill.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_digit_sketchpad_after.webp) Sketch a digit, classify it live](gallery/showcase_digit_sketchpad.py)
[![](img/gallery_game_of_life_running.webp) Conway's Game of Life, click to seed](gallery/template_game_of_life.py)
[![](img/mouse_events_after.webp) Freehand sketching from raw mouse events](examples/08_mouse_events_recipe.py)
[![](img/digit_classifier_one.webp) Classify a hand-drawn digit](examples/14_coordinate_digit_classifier.py)
[![](img/game_of_life_t1.webp) A Python-driven animation loop](examples/05_game_of_life.py)
[![](img/multicanvas_after.webp) Layered canvases, cleared independently](examples/03_multicanvas_layers.py)
[![](img/put_image_data.webp) Push a numpy array straight to pixels](examples/04_put_image_data.py)
[![](img/rough_canvas.webp) A hand-drawn sketch style, for free](examples/06_rough_canvas.py)
[![](img/drawing_primitives.webp) A bar chart built from raw drawing calls](examples/02_drawing_primitives.py)
[![](img/click_to_table_after.webp) Click to drop points into a table](examples/12_coordinate_click_to_table.py)
[![](img/table_to_canvas_after.webp) Table selection highlights the canvas](examples/13_coordinate_table_to_canvas.py)
[![](img/keyboard_after.webp) Move a square with arrow keys](examples/09_keyboard_recipe.py)
:::

Every canvas method -- `fill_rect`, `stroke_circle`, `stroke_line`, `fill_text`, gradients, `clip`, transforms,
and the rest -- is a direct call with no scene graph or re-render step, so ipycanvas doubles as a general-purpose
drawing surface for anything a charting library won't do out of the box.

## Canvas features

Two upstream APIs are worth knowing before the interaction patterns below.

### `MultiCanvas` layers

A `MultiCanvas(n, width=, height=)` is `n` independently-addressable canvases (`mc[0]`, `mc[1]`, ...) composited
into a single element. Put a background that never changes on one layer and foreground ink on another --
clearing the ink never touches the background:

```{.python file="examples/03_multicanvas_layers.py"}
    @render_ipycanvas
    def mc():
        canvas = MultiCanvas(2, width=W, height=H)
        grid, ink = canvas[0], canvas[1]

        # Layer 0: a dot grid, drawn once -- it's never touched again
        grid.fill_style = "#ccc"
        for x in range(10, W, 20):
            for y in range(10, H, 20):
                grid.fill_circle(x, y, 1.2)

        # Layer 1: a few "sticky note" shapes
        ink.fill_style = "#f1c40f"
        ink.fill_rect(40, 40, 90, 90)
        ink.fill_style = "#e74c3c"
        ink.fill_rect(160, 90, 90, 90)
        ink.fill_style = "#2ecc71"
        ink.fill_rect(260, 50, 90, 90)
        return canvas

    @reactive.effect
    @reactive.event(input.clear)
    def _():
        canvas = mc.widget
        if canvas is not None:
            canvas[1].clear()  # only the ink layer is erased
```

| Before | After clearing layer 1 |
|---|---|
| ![before](img/multicanvas_before.webp) | ![after](img/multicanvas_after.webp) |

### Pushing pixels with `put_image_data`

`put_image_data(array, x, y)` pushes an `(h, w, 4)` uint8 RGBA numpy array straight onto the canvas -- useful for
anything you'd rather compute as pixels than as a sequence of shape calls (heatmaps, images, simulation frames).
It's the basis for the animation loop and digit classifier below:

```{.python file="examples/04_put_image_data.py"}
c.put_image_data(corr_to_rgba(corr, CELL), 0, 0)
```

![put_image_data](img/put_image_data.webp)

### `hold_canvas()` is a no-op here

Upstream, `ipycanvas.hold_canvas()` batches draw commands by toggling a *module-level* manager shared by every
kernel. shinywidgets gives each rendered canvas its own per-session manager instead (so one session's drawing can
never leak into another's browser), so `hold_canvas()` ends up toggling a manager nobody's canvas is using.
Drawing inside the block still works, command by command, just not batched into one message -- safe to leave in
code shared with Jupyter; it just won't batch under Shiny:

```{.python file="examples/07_hold_canvas_noop.py"}
with hold_canvas(c):
    for i in range(8):
        c.fill_style = f"hsl({i * 40}, 65%, 55%)"
        c.fill_rect(10 + i * 50, 20, 40, 20 + i * 20)
```

![hold_canvas](img/hold_canvas.webp)

## Reacting to interaction

ipycanvas declares no accessors: its events are lower-level than "a selection changed" -- raw browser events
(`on_mouse_down`, `on_mouse_move`, `on_mouse_up`, `on_mouse_out`, `on_mouse_wheel`, `on_key_down`, touch
start/end/move/cancel) that call a plain Python function with the event's data. The recipe below is the one
thing to learn; every accessor elsewhere in this roster is this pattern pre-built for you.

### Mouse events to reactive values

Register a callback inside the render function. Inside it, read `input.*()` directly (no reactive context
needed there) and call `.set()` on a `reactive.value` to publish what happened:

```{.python file="examples/08_mouse_events_recipe.py"}
last_point = reactive.value(None)
stroke_count = reactive.value(0)
drawing = {"active": False}

with ui.layout_columns(col_widths=(8, 4)):
    with ui.card(full_screen=True):

        @render_ipycanvas
        def canvas():
            c = Canvas(width=420, height=260)
            c.fill_style = "#f4f1ea"
            c.fill_rect(0, 0, 420, 260)

            def on_down(x, y):
                drawing["active"] = True
                stroke_count.set(stroke_count() + 1)
                last_point.set((x, y))

            def on_move(x, y):
                if not drawing["active"]:
                    return
                c.stroke_style = "#2c7fb8"
                c.line_width = 3
                c.stroke_line(*last_point(), x, y)
                last_point.set((x, y))

            def on_up(x, y):
                drawing["active"] = False

            c.on_mouse_down(on_down)
            c.on_mouse_move(on_move)
            c.on_mouse_up(on_up)
            c.on_mouse_out(on_up)
            return c

    with ui.card():
        ui.card_header("What Python saw")

        @render.text
        def info():
            pt = last_point()
            pt_str = f"{pt[0]:.0f}, {pt[1]:.0f}" if pt else "none yet"
            return f"Strokes started: {stroke_count()}\nLast point: {pt_str}"
```

`(x, y)` arrive in **drawing-buffer pixels**, already correctly scaled even when the canvas is CSS-shrunk by a
filling layout. Other outputs read `stroke_count()`/`last_point()` like any other reactive value (the `info()`
output above).

| Before | After a drag |
|---|---|
| ![before](img/mouse_events_before.webp) | ![after](img/mouse_events_after.webp) |

### Keyboard events

A canvas is focusable (`tabindex=0`): click it once, then `on_key_down(key, shift_key, ctrl_key, meta_key)` fires
like any other keydown handler:

```{.python file="examples/09_keyboard_recipe.py"}
def on_key(key, shift_key, ctrl_key, meta_key):
    last_key.set(key)
    dx, dy = MOVES.get(key, (0, 0))
    pos["x"] = min(max(pos["x"] + dx, 0), 290)
    pos["y"] = min(max(pos["y"] + dy, 0), 210)
    redraw()

c.on_key_down(on_key)
```

| Before | After clicking the canvas and pressing arrow keys |
|---|---|
| ![before](img/keyboard_before.webp) | ![after](img/keyboard_after.webp) |

### Reading pixels with `.read()`

For one specific trait, reading it reactively works too: set `sync_image_data=True` on the constructor, and the
browser pushes the composited bitmap back to Python as PNG bytes on the `image_data` trait.
`canvas.read("image_data")` is the shortcut for this (the same as `reactive_read(canvas.widget, "image_data")`,
since `render_ipycanvas` has no accessor for it -- see [Reacting to
widgets](../../guide/reacting-to-widgets/index.md#beyond-the-accessors-read-and-reactive_read) for when each form
applies). Drawing a stroke changes the synced `image_data` bytes, and `canvas.read("image_data")` picks up the
change -- the bridge for anything that needs to *see* what was drawn, not just *where*: classifying a sketch,
cropping a signature, saving a snapshot.

<!-- snippet: skip -->
```python
c = Canvas(width=SIZE, height=SIZE, sync_image_data=True)
...
png_bytes = canvas.read("image_data")
if png_bytes is not None:
    img = Image.open(io.BytesIO(png_bytes))
```

No other ipycanvas trait is worth reading reactively: `width`/`height` are set by you, not the browser, and
everything else is write-only draw state.

### Rate limiting

There's no built-in rate policy for raw callbacks (that's an accessor-only feature). `on_mouse_move` fires on
every browser mousemove, with no batching or throttling of its own. Throttle yourself with a timestamp gate,
keeping a cheap counter ungated if you want every event to register and a throttled one to drive expensive
downstream work:

```{.python file="examples/10_rate_limiting.py"}
def on_move(x, y):
    event_count.set(event_count() + 1)  # cheap, update every time
    now = time.monotonic()
    if now - _last_sample["t"] < THROTTLE_S:
        return  # too soon since the last sample -- drop it
    _last_sample["t"] = now
    sampled_count.set(sampled_count() + 1)  # drives expensive work
```

[`examples/10_rate_limiting.py`](examples/10_rate_limiting.py) throttles the raw events down to a sample every
100ms.

![rate limiting](img/rate_limiting.webp)

## Updating in place

Draw on `.widget` from a `@reactive.effect` to update the canvas in place, without re-rendering the function that
created it. This matters because re-rendering tears down and rebuilds the widget from scratch -- anything drawn
outside the render function (mouse strokes, animation frames) is lost, since canvas content is draw commands, not
widget state:

```{.python file="examples/11_inplace_vs_rerender.py"}
@reactive.effect
def _update_square():
    c = canvas.widget
    if c is not None:
        c.fill_style = input.color()
        c.fill_rect(20, 20, 80, 80)


@reactive.effect
@reactive.event(input.rerender)
def _force_rerender():
    rerender_trigger.set(rerender_trigger() + 1)
```

| Strokes drawn, then color changed in place | After forcing a re-render |
|---|---|
| ![color change](img/inplace_after_color.webp) | ![re-render](img/inplace_after_rerender.webp) |

The hand-drawn stroke survives the in-place color change but disappears after the forced re-render, while the
square's color is still correctly reapplied. Reading `.widget` inside an effect subscribes that effect to
re-renders too, so in-place-update effects automatically re-run against a freshly rendered widget;
`reactive.isolate()` isn't needed in either effect above since neither reads a value it also writes -- reach for
it if you ever `.read()`/`reactive_read()` a trait inside the same effect that sets it, to avoid a feedback loop.

### Animation loops: Conway's Game of Life

Keep frequently-redrawn state (a grid, a particle list) as a plain mutable Python object rather than a
`reactive.value`, and have every writer -- a click handler, a button effect, an `invalidate_later()` tick --
redraw the widget directly afterwards. Because `.widget` stays live after render, the tick effect below can step
a simulation and redraw every frame, entirely from Python, with no client-side loop:

```{.python file="examples/05_game_of_life.py"}
    @reactive.effect
    def _tick():
        global grid
        reactive.invalidate_later(0.15)
        if not running():
            return
        grid = step(grid)
        c = life.widget
        if c is not None:
            c.put_image_data(grid_to_rgba(grid), 0, 0)
```

| Frame 1 | ~1s later |
|---|---|
| ![t0](img/game_of_life_t0.webp) | ![t1](img/game_of_life_t1.webp) |

`examples/05_game_of_life.py` and the Game of Life gallery template both use this shape -- see Gotchas below for
why a `reactive.value` read and written inside the same loop causes trouble instead.

## Linking widgets

### Click to place points

A mouse callback that appends to a reactive list, paired with an effect that redraws everything from that list,
is the general pattern for any "accumulate points" interaction:

```{.python file="examples/12_coordinate_click_to_table.py"}
with ui.layout_columns(col_widths=(7, 5)):
    with ui.card(full_screen=True):
        ui.p("Click anywhere on the canvas to drop a point.")

        @render_ipycanvas
        def canvas():
            c = Canvas(width=400, height=280)
            c.fill_style = "#f4f1ea"
            c.fill_rect(0, 0, 400, 280)

            def on_click(x, y):
                points.set(points() + [(x, y)])

            c.on_mouse_down(on_click)
            return c

    with ui.card():
        ui.card_header("Points (click order)")

        @render.data_frame
        def table():
            return pd.DataFrame(points(), columns=["x", "y"])


# Canvas content is stateless (draw commands, not widget state), so the
# simplest way to keep it in sync with `points` is to redraw everything each
# time it changes: clear, then replay.
@reactive.effect
def _draw_points():
    c = canvas.widget
    if c is None:
        return
    c.clear()
    c.fill_style = "#f4f1ea"
    c.fill_rect(0, 0, 400, 280)
    c.fill_style = "#c0392b"
    for x, y in points():
        c.fill_circle(x, y, 6)
```

| Before | After 4 clicks |
|---|---|
| ![before](img/click_to_table_before.webp) | ![after](img/click_to_table_after.webp) |

### Table selection highlights the canvas

The reverse direction: a `render.DataGrid(selection_mode="row")` drives which point gets a highlight ring on the
canvas, redrawn in an effect that reads `table.cell_selection()["rows"]`:

```{.python file="examples/13_coordinate_table_to_canvas.py"}
@reactive.effect
def _highlight_selected():
    rows = table.cell_selection()["rows"]
    redraw(rows[0] if rows else None)
```

| Before | After selecting "Mizar" |
|---|---|
| ![before](img/table_to_canvas_before.webp) | ![after](img/table_to_canvas_after.webp) |

### Draw a digit, classify it with a model

The flagship pattern: `sync_image_data` + `.read()` turns ink into pixels Python can hand to any model. Here, a
tiny scikit-learn SVM trained on `sklearn.datasets.load_digits()` (1797 handwritten 0-9's, 8x8 grayscale)
classifies whatever you draw:

```{.python file="examples/14_coordinate_digit_classifier.py"}
        @render.text
        def guess():
            png_bytes = canvas.read("image_data")
            if png_bytes is None:
                return "Draw something!"
            img = Image.open(io.BytesIO(png_bytes)).convert("L").resize((8, 8))
            pixels = np.asarray(img, dtype=float) / 255 * 16  # match 0-16 scale
            pred = clf.predict(pixels.reshape(1, -1))[0]
            return f"That looks like a {pred}"
```

| Before | Drew a "1" | Drew a "0" |
|---|---|---|
| ![before](img/digit_classifier_before.webp) | ![one](img/digit_classifier_one.webp) | ![zero](img/digit_classifier_zero.webp) |

The full version, with confidence bars and a running tally, is the digit sketchpad showcase in the gallery below.

## Large data

ipycanvas has no large-data mode of its own -- it's a drawing surface, not a data renderer, so there's no point
count or row count to scale against; draw commands just land quickly because they're batched over a binary comm
channel, not because of any GPU-accelerated data pipeline. If you need to interactively explore millions of
actual data points rather than draw shapes, reach for [k3d](../k3d/index.md#large-data) instead.

## Layout and sizing

In a filling layout (the default), the canvas keeps its constructor `width`/`height` as the drawing-buffer size
and centers itself, shrinking (aspect preserved) if the container is smaller. An explicit
`@render_ipycanvas(height="150px")` opts out of fill but still shrinks-and-centers. Setting `widget.layout.height`
directly also opts out of fill -- prefer the constructor or the output's `height=` instead, since the buffer
size itself is what you're actually sizing:

```{.python file="examples/15_layout_sizing.py"}
@render_ipycanvas(height="150px")
def fixed_height():
    return draw(Canvas(width=300, height=200))
```

All three paths shrink-and-center as expected: the default fills and centers at 300x200; `height="150px"`
shrinks to 225x150 (aspect preserved) and centers; and even `widget.layout.height = "120px"` (discouraged)
shrinks to 180x120 and centers correctly rather than stretching.

![layout and sizing](img/layout_sizing.webp)

## Gotchas

- **No accessors.** Use the `canvas.read("image_data")` recipe above for anything that needs to see pixels;
  everything else goes through plain mouse/keyboard callbacks.
- **Canvas content is stateless.** Draw commands aren't part of widget state, so a browser refresh (a new Shiny
  session) starts blank, and there's no built-in undo. Keep your own list of what you've drawn if you need either.
- **A reactive value read *and* written inside an `invalidate_later()` loop can starve input events.** The
  classic animation-loop line `generation.set(generation() + 1)` makes the tick effect depend on the very value
  it writes, so it re-invalidates itself continuously and button clicks stop registering. This is a plain core
  Shiny effect-dependency issue, not specific to shinywidgets or ipycanvas. Two fixes: keep animation-loop state
  in a plain mutable Python object and have each writer redraw the widget directly (see Updating in place
  above), or keep the `reactive.value` but read it inside `with reactive.isolate():` so the tick effect doesn't
  take a dependency on it.
- **Size with the constructor, not `layout.height`.** See Layout and sizing above -- both now behave the same
  (shrink, center, preserve aspect), but the constructor is the one place that also controls pixel resolution.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use ipycanvas:

::: {#gallery-apps}
:::

## Learn more

- [ipycanvas documentation](https://ipycanvas.readthedocs.io)
- [ipycanvas API reference](https://ipycanvas.readthedocs.io/en/latest/api_reference.html) -- the full drawing
  method list, events, and `MultiCanvas`/`RoughCanvas` details this guide doesn't repeat
- [drawdata guide](../drawdata/index.md) -- a different browser-drawing surface, producing labeled point/line data
  instead of raw pixels
- [matplotlib guide](../matplotlib/index.md) and [pythreejs guide](../pythreejs/index.md) -- for chart- and
  3D-scene-shaped drawing instead of a raw 2D canvas
