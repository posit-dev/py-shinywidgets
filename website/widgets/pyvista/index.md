---
title: PyVista
decorator: render_pyvista
extra: shinywidgets[pyvista]
category: 3D
upstream: https://docs.pyvista.org
hero: img/scalar_coloring.webp
tagline: Turn a pyvista Plotter into an interactive, client-side 3D view -- rotate, zoom, pan, no server round-trips.
accessors: []
description: "Turn a pyvista Plotter into an interactive, client-side 3D view -- rotate, zoom, pan, no server round-trips."
image: "img/scalar_coloring.webp"
---

[PyVista](https://pyvista.org) is a Pythonic front end for VTK, the toolkit behind most of scientific and medical
3D visualization: meshes, volumes, and point clouds that would take pages of raw VTK code become a few lines of
`pv.Plotter()` calls.

`@render_pyvista` takes the `pyvista.Plotter` your function builds and exports it through PyVista's
`jupyter_backend="html"` path into a self-contained [vtk.js](https://kitware.github.io/vtk-js/) scene, embedded
as an iframe. shinywidgets fits that iframe to its container the same way it does for every other widget, and
raises clear errors for the two mistakes everyone makes first (calling `.show()`, reusing a closed `Plotter`).

The defining trade-off, and the reason this guide reads differently from its siblings: **the exported scene is a
snapshot.** Camera interaction -- drag to rotate, scroll to zoom -- happens entirely in the browser's WebGL
context, so it's free and fluid, but nothing about it is ever reported back to Python. There is no accessor here,
and no `reactive_read()` target either: the widget that lands in the browser has no synced state for Python to
read. Every other 3D renderer in this roster (`k3d`, `ipyvolume`, `pythreejs`) keeps a live ipywidgets connection
and can read the camera back; pyvista's html backend is the one that can't. What you *can* do -- and what this
guide spends most of its time on -- is drive the Plotter from ordinary Shiny inputs (a threshold, a clip plane, a
colormap) and pair the re-rendered view with statistics computed from the same mesh in Python.

![hero](img/scalar_coloring.webp)

*A synthetic rolling-hills terrain colored by its elevation field. [Try the app](examples/02_scalar_coloring.py).*

## Installation

```
pip install 'shinywidgets[pyvista]'
```

This installs PyVista with its `jupyter` extra (`trame`, `trame-vtk`, `trame-pyvista`, `anywidget`), which is what
`@render_pyvista` exports through.

## Quick start

```{.python file="examples/01_quickstart.py"}
import pyvista as pv
from shiny.express import ui
from shinywidgets import render_pyvista

pv.OFF_SCREEN = True  # required on a headless server

ui.page_opts(fillable=True)


@render_pyvista
def plot():
    pl = pv.Plotter()
    pl.add_mesh(pv.Sphere(), color="orange", show_edges=True)
    pl.view_isometric()
    return pl  # return the Plotter itself -- never call pl.show()
```

![quickstart](img/quickstart.webp)

Drag inside the view to rotate it, scroll to zoom. That's genuine WebGL interaction with zero server traffic --
you could spin this sphere for an hour without a single message reaching Python.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_after.webp) A terrain explorer with live stats](gallery/showcase_terrain_explorer.py)
[![](img/isosurface_contour.webp) Extract a bone surface from a CT scan](examples/03_isosurface_contour.py)
[![](img/streamlines.webp) Trace airflow with streamlines](examples/04_glyphs_streamlines.py)
[![](img/scalar_coloring.webp) Color terrain by its elevation field](examples/02_scalar_coloring.py)
[![](img/glyphs.webp) A vortex field as arrow glyphs](examples/05_glyphs.py)
[![](img/multiblock.webp) A multi-block assembly, each part addressable](examples/06_multiblock.py)
[![](img/coordinate_threshold_after.webp) A threshold slider drives an isosurface and its stats](examples/07_coordinate_threshold_stats.py)
[![](img/coordinate_clip_after.webp) Clip a terrain, read stats for the visible slab](examples/08_coordinate_clip_stats.py)
[![](img/coordinate_scalar_after.webp) Switch the colored field and its summary](examples/09_coordinate_scalar_choice.py)
[![](img/camera_rotated.webp) Jump to a camera preset](examples/10_camera_presets.py)
[![](img/gallery_template.webp) A starting template for your own isosurface](gallery/template_isosurface_explorer.py)
:::

Every pyvista `Plotter` works the same way: build it with `add_mesh()`/`add_volume()` calls like any pyvista
script, then return it instead of calling `.show()`.

## Driving the view from Shiny inputs

With no channel back to Python, "reacting to interaction" here means something different than it does for the
other renderers: a Shiny input drives both the 3D view and a second, Python-computed output, reading the same
mesh object the render function used. Cache any expensive load or download in a `@reactive.calc` so it runs
once, not on every input change -- both examples below separate "build the base mesh" (cached) from "apply this
render's filter" (cheap, re-run per input).

### A threshold slider re-renders an isosurface and its stats

```{.python file="examples/07_coordinate_threshold_stats.py"}
import pyvista as pv
from pyvista import examples
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_pyvista

pv.OFF_SCREEN = True

ui.page_opts(fillable=True)
ui.input_slider("threshold", "Bone-density threshold", 20, 200, 80, step=10)

with ui.layout_columns(col_widths=(8, 4)):
    with ui.card(full_screen=True):

        @reactive.calc
        def volume():
            # Downloaded and downsampled once per process, not per re-render
            v = examples.download_knee_full()
            dims = v.dimensions
            return v.extract_subset((0, dims[0] - 1, 0, dims[1] - 1, 0, dims[2] - 1), (3, 3, 3))

        @reactive.calc
        def isosurface():
            return volume().contour([input.threshold()])

        @render_pyvista
        def plot():
            pl = pv.Plotter()
            pl.add_mesh(isosurface(), color="ivory", smooth_shading=True)
            pl.view_isometric()
            return pl

    with ui.card():
        ui.card_header("Computed from the same mesh, in Python")

        @render.code
        def stats():
            mesh = isosurface()
            return f"{mesh.n_points:,} points\n{mesh.n_cells:,} triangles\n{mesh.area:,.0f} units^2 surface area"
```

Dragging the threshold from 80 to 150 shrinks the extracted surface from 38,748 to 5,340 triangles -- the stats
panel reads it straight off the mesh the plot just built:

| Before (threshold 80) | After (threshold 150) |
|---|---|
| ![threshold before](img/coordinate_threshold_before.webp) | ![threshold after](img/coordinate_threshold_after.webp) |

### A clip plane exposes a cross-section, paired with a stats readout

```{.python file="examples/08_coordinate_clip_stats.py"}
import pyvista as pv
from pyvista import examples
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_pyvista

pv.OFF_SCREEN = True

ui.page_opts(fillable=True)
ui.input_slider("cut", "Clip position (fraction of width)", 0.0, 1.0, 0.5, step=0.05)


@reactive.calc
def terrain():
    # Mount St. Helens, downloaded once per process and cached across re-renders
    dem = examples.download_st_helens()
    return dem.warp_by_scalar()


@reactive.calc
def visible_terrain():
    x0, x1, *_ = terrain().bounds
    cut_x = x0 + input.cut() * (x1 - x0)
    return terrain().clip(normal="x", origin=(cut_x, 0, 0))


with ui.layout_columns(col_widths=(8, 4)):
    with ui.card(full_screen=True):

        @render_pyvista
        def plot():
            pl = pv.Plotter()
            pl.add_mesh(
                visible_terrain(), scalars="Elevation", cmap="terrain", show_scalar_bar=False
            )
            pl.view_isometric()
            return pl

    with ui.card():
        ui.card_header("Stats for the visible slab")

        @render.code
        def stats():
            mesh = visible_terrain()
            elev = mesh["Elevation"]
            return (
                f"{mesh.n_points:,} points visible\n"
                f"mean elevation: {elev.mean():,.0f} m\n"
                f"max elevation: {elev.max():,.0f} m"
            )
```

| Full mountain (cut = 0.5) | Clipped to the near slope (cut = 0.2) |
|---|---|
| ![clip before](img/coordinate_clip_before.webp) | ![clip after](img/coordinate_clip_after.webp) |

The same pattern reads any Shiny input: the "Switch the colored field" app in the Overview above recolors the
mesh and updates a summary from a plain `ui.input_select()`, by switching which array `add_mesh(scalars=...)`
points at.

## Re-rendering is the only update

Every other `render_*` with no accessors (and most with) exposes a `.widget` you can mutate in place via an
effect, trading a cheaper update for losing the fresh-render guarantee. pyvista's exported widget has nothing to
mutate -- `.widget` exists (read-only, like every renderer) but it's a dead HTML snapshot with no live
connection, so the only way to change what's on screen is to have the render function build a new `Plotter` and
return it.

One consequence worth designing around: **the camera resets on every re-render**, to whatever `view_isometric()`
/ `camera_position` the render function sets (or pyvista's default framing if it sets none) -- never to wherever
the user last dragged it:

```{.python file="examples/10_camera_presets.py"}
import pyvista as pv
from pyvista import examples
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_pyvista

pv.OFF_SCREEN = True

ui.page_opts(fillable=True)
with ui.layout_columns(col_widths=12, fill=False):
    ui.input_action_button("iso", "Isometric")
    ui.input_action_button("top", "Top")
    ui.input_action_button("front", "Front")

view = reactive.value("iso")


@reactive.effect
@reactive.event(input.iso)
def _():
    view.set("iso")


@reactive.effect
@reactive.event(input.top)
def _():
    view.set("top")


@reactive.effect
@reactive.event(input.front)
def _():
    view.set("front")


@render_pyvista
def plot():
    pl = pv.Plotter()
    pl.add_mesh(examples.load_random_hills(), scalars="Elevation", cmap="terrain")
    {"iso": pl.view_isometric, "top": pl.view_xy, "front": pl.view_xz}[view()]()
    return pl
```

Dragging to rotate, then clicking a different preset button, jumps straight to that preset -- the drag is gone:

| Dragged to an arbitrary angle | After clicking "Top" |
|---|---|
| ![camera rotated](img/camera_rotated.webp) | ![camera top](img/camera_top.webp) |

This is also why clicking the *same* preset button twice does nothing visible: `reactive.value.set()` is a no-op
when the new value equals the old one, so nothing re-renders and the dragged view stays exactly as it was --
ordinary Shiny semantics, but easy to misread as "the reset button is broken" while testing your own app.

## Large data

There's no GPU-in-the-browser option here -- see "Re-rendering is the only update" above for why -- so
pyvista's large-data story is "summarize on the server," the same bucket as datashader and VegaFusion in
[Large data & performance's three approaches](../../guide/performance/index.md#three-approaches-to-large-data):
decimate or downsample the mesh in Python *before* it's exported (the CT scan in the Overview's isosurface
example is downsampled 3x per axis with `extract_subset()` before `contour()`; the full-resolution volume
produces an isosurface with roughly 20x more triangles for a visually similar result).

Every re-render re-exports the whole scene: a trivial unchanged mesh costs on the order of 10 KB to re-send,
while a mesh with tens of thousands of triangles can cost closer to a megabyte per change -- cost scales
roughly with mesh size. There's no rate limiting of its own (unlike the accessors on other renderers), so a
free-running slider ships one export per tick; gate heavy meshes behind `ui.input_action_button("update", ...)`
instead of a continuous slider. If you need picking or genuinely streamed updates at scale, that's pyvista's
`jupyter_backend="trame"` with its own websocket server embedded via `ui.tags.iframe` -- outside what this
renderer does.

## Layout and sizing

```{.python file="examples/11_layout_sizing.py"}
import pyvista as pv
from pyvista import examples
from shiny.express import ui
from shinywidgets import render_pyvista

pv.OFF_SCREEN = True

ui.page_opts(fillable=True)


def make_plotter():
    pl = pv.Plotter()
    pl.add_mesh(examples.load_random_hills(), scalars="Elevation", cmap="terrain")
    pl.view_isometric()
    return pl


with ui.layout_columns():
    with ui.card(full_screen=True):
        ui.card_header("Fills its card (default)")

        @render_pyvista
        def fills():
            return make_plotter()

    with ui.card():
        ui.card_header("Explicit height")

        @render_pyvista(height="250px")
        def fixed_height():
            return make_plotter()
```

![layout sizing](img/layout_sizing.webp)

- With no `height` (the default), the view fills its container -- card, sidebar, `full_screen`, fillable page --
  and tracks resizes. This is what the quick start and every example above relies on.
- `render_pyvista(height="250px")` is respected exactly -- both the output container and the inner
  iframe measure 250px tall -- independent of the surrounding card's own height.
- If you pre-build the widget yourself (`trame_pyvista.jupyter.show_trame(pl, mode="html")`) instead of returning
  the `Plotter`, pass `width="100%", height="100%"` explicitly -- without them it keeps the plotter's pixel
  `window_size` and sits small in the corner of a filling container instead of stretching to fit.
- Frame the camera yourself (`pl.view_isometric()`, or an explicit `camera_position`). Pyvista's default framing
  leaves wide margins around the mesh; every example above calls `view_isometric()` for exactly this reason.

## Gotchas

- **`pl.show()` returns `None` outside Jupyter -- the #1 copy-paste trap.** Every pyvista tutorial ends with
  `pl.show(jupyter_backend=...)`. Outside Jupyter, `show()` ignores the backend argument entirely and returns
  `None` (only a `UserWarning` on the server console hints why), and shinywidgets treats a `None` return as
  "render nothing" -- a silent blank output. Return the `Plotter` itself instead.
- **A `Plotter` is single-use.** Coercion exports the scene and closes the plotter (mirroring `Plotter.show()`'s
  `auto_close`), so caching and reusing one across renders fails with a `ValueError` naming the problem
  explicitly (shinywidgets pre-checks `plotter._closed` and points at constructing a fresh `Plotter` per render,
  rather than surfacing trame-pyvista's more cryptic underlying error).

## Learn more

- [PyVista documentation](https://docs.pyvista.org) and its [example gallery](https://docs.pyvista.org/examples/)
  -- the long tail of filters, meshes, and datasets this guide only samples
- [trame-pyvista](https://github.com/Kitware-Resources/trame-pyvista) -- the html-export backend this renderer
  uses, and the `trame`/`jupyter_backend="trame"` path for server-side rendering this renderer deliberately
  doesn't cover
- [k3d guide](../k3d/index.md), [ipyvolume guide](../ipyvolume/index.md),
  [pythreejs guide](../pythreejs/index.md) -- the siblings with a live browser-to-Python connection (a `camera()`
  accessor, in two cases); reach for one of those instead when you need the camera, picks, or any other
  interaction state back in Python
