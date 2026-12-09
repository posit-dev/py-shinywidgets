---
title: vizarr
pagetitle: "vizarr in Shiny for Python"
decorator: render_vizarr
extra: shinywidgets[vizarr]
category: Scientific
upstream: https://github.com/hms-dbmi/vizarr
hero: img/hero.webp
tagline: Pan and zoom gigapixel, multichannel bioimages (OME-Zarr/OME-NGFF) in Shiny, streamed from a local array or fetched directly from a remote store.
accessors: []
description: "Pan and zoom gigapixel, multichannel bioimages (OME-Zarr/OME-NGFF) in Shiny, streamed from a local array or fetched directly from a remote store."
image: "img/hero.webp"
---

[vizarr](https://github.com/hms-dbmi/vizarr) pans and zooms gigapixel, multichannel bioimages
(OME-Zarr/OME-NGFF) entirely in the browser, with no tile server and no image pyramid pre-baked into PNGs. Point
it at a Zarr store or a plain numpy array, and it reconstructs the resolution pyramid, channel names, colors,
and Z-stacks from the store's own metadata automatically.

![A vizarr viewer showing a confocal z-stack of stained cell nuclei, with separate channel sliders in the layer panel](img/hero.webp)

*The quick start output -- a confocal z-stack of cell nuclei, viewed directly from its public URL.
[Try the app](examples/01_quickstart.py).*

## Installation

```sh
pip install 'shinywidgets[vizarr]'
```

This installs vizarr and a `zarr` version it's compatible with, kept as a separate extra so it doesn't conflict
with a newer `zarr` your project might also need. The viewer's JavaScript loads from a CDN at render time, so
the app needs internet access.

## Quick start

A public OME-NGFF sample from the [Image Data Resource](https://idr.openmicroscopy.org/) (IDR) -- a confocal
z-stack of cell nuclei, two channels (LaminB1, DAPI). `add_image()` takes the URL directly; the browser fetches
the store itself, so shinywidgets never touches the pixel data.

```{.python file="examples/01_quickstart.py"}
# A public OME-NGFF (OME-Zarr) sample from the Image Data Resource (IDR): a
# spinning-disk confocal z-stack of nuclei (LaminB1 in blue, DAPI in yellow).
# vizarr's browser code fetches this URL directly -- shinywidgets never sees
# the pixel data.
import vizarr
from shiny.express import ui

from shinywidgets import render_vizarr

IDR_SAMPLE = "https://minio-dev.openmicroscopy.org/idr/v0.3/idr0062-blin-nuclearsegmentation/6001240.zarr"

ui.page_opts(title="vizarr quick start", fillable=True)

with ui.card(full_screen=True):

    @render_vizarr
    def viewer():
        v = vizarr.Viewer()
        v.add_image(source=IDR_SAMPLE)
        return v
```

![The same confocal z-stack of cell nuclei, fetched directly from its public URL, with per-channel opacity sliders in the layer panel](img/quickstart.webp)

vizarr built its own layer-control panel (channel toggles, a Z slider for the stack, an opacity slider) and read
the channel names and colors straight from the store's `omero` metadata -- none of that came from Python.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_after.webp) A full tissue image explorer](gallery/showcase_tissue_explorer.py)
[![](img/minimap_after.webp) A minimap tracks the viewport](examples/07_linked_minimap.py)
[![](img/histogram_after.webp) A live histogram of the viewport](examples/08_linked_histogram.py)
[![](img/camera_after_fly.webp) Read the camera, fly to a point](examples/04_camera_view_state.py)
[![](img/multichannel_contrast.webp) Multichannel color and contrast from metadata](examples/03_multichannel_contrast.py)
[![](img/contrast_after.webp) A contrast slider that rebuilds the viewer](examples/06_channel_toggle_rerender.py)
[![](img/addlayer_after.webp) Add a layer without losing the camera](examples/05_add_layer_in_place.py)
[![](img/numpy_array.webp) View a plain numpy array](examples/02_numpy_array.py)
[![](img/gallery_template.webp) A minimal starting template](gallery/template_ome_zarr_viewer.py)
:::

## Viewer features

### A plain numpy array

No zarr store, no file: `add_image()` accepts a numpy array directly, wrapping it in a single-chunk in-memory
zarr store for you.

```{.python file="examples/02_numpy_array.py"}
# Any in-memory numpy array can be viewed directly -- no zarr store, no file,
# no server. vizarr wraps the array in a single-chunk in-memory zarr store and
# streams it to the browser as you view it. `scipy.datasets.face()`
# downloads a small sample photo the first time it's called (cached after).
import numpy as np
import vizarr
from scipy.datasets import face
from shiny.express import ui

from shinywidgets import render_vizarr

gray = np.mean(face(), axis=-1).astype(np.uint8)  # (768, 1024) grayscale

ui.page_opts(title="vizarr: a plain numpy array", fillable=True)

with ui.card(full_screen=True):

    @render_vizarr
    def viewer():
        v = vizarr.Viewer()
        v.add_image(source=gray, name="raccoon")
        return v
```

![a plain numpy array](img/numpy_array.webp)

This is the fastest way to eyeball an array mid-analysis -- a segmentation mask, a denoised frame, anything your
pipeline already has in memory. For anything bigger than a quick look, write proper OME-Zarr so you get a
resolution pyramid instead of one full-resolution chunk.

### Multichannel composites

The recommended way to control per-channel color and contrast is the OME-NGFF `omero` metadata convention --
write it once into the store's attributes, and both vizarr's standalone viewer and this Shiny integration read
it identically. Here's a synthetic 3-channel tissue image (nuclei, cytoplasm, vessels) written as a local
OME-Zarr store; shinywidgets streams its chunks to the browser as you pan and zoom.

```{.python file="examples/03_multichannel_contrast.py"}
# A local, synthetic 3-channel OME-Zarr store. The colors and contrast limits
# come entirely from the store's own OME-NGFF "omero" metadata -- vizarr reads
# that convention automatically, the same way it would for a real microscope's
# export. shinywidgets serves this store's chunks to the browser on demand
# (prefer a remote URL for large images).
import tempfile

import numpy as np
import vizarr
import zarr
from shiny.express import ui

from shinywidgets import render_vizarr

rng = np.random.default_rng(42)
n = 512
yy, xx = np.mgrid[0:n, 0:n]
nuclei = np.zeros((n, n), np.float32)
for _ in range(250):
    cy, cx, r = rng.integers(15, n - 15, 3)
    nuclei += rng.uniform(140, 240) * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * max(3, r % 8) ** 2))
cytoplasm = 25 + 18 * np.sin(xx / 65) * np.cos(yy / 55) + 0.35 * nuclei
vessels = 200 * np.abs(np.sin((xx + 2 * yy) / 75)) ** 64 * 255
image = np.stack([nuclei, cytoplasm, vessels]).clip(0, 255).astype(np.uint8)

grp = zarr.open_group(f"{tempfile.mkdtemp()}/tissue.zarr", mode="w")
_ = grp.create_dataset("0", data=image[None, :, None, :, :], chunks=(1, 1, 1, 256, 256))
grp.attrs["multiscales"] = [{"version": "0.1", "datasets": [{"path": "0"}]}]
grp.attrs["omero"] = {
    "channels": [
        {"color": "4488FF", "window": {"start": 0, "end": 255}, "label": "DAPI", "active": True},
        {"color": "44FF44", "window": {"start": 0, "end": 255}, "label": "Cytoplasm", "active": True},
        {"color": "FF4444", "window": {"start": 0, "end": 255}, "label": "Vessels", "active": True},
    ],
    "rdefs": {"model": "color"},
}

ui.page_opts(title="vizarr: multichannel contrast and colors", fillable=True)

with ui.card(full_screen=True):

    @render_vizarr
    def viewer():
        v = vizarr.Viewer()
        v.add_image(source=grp, name="synthetic tissue")
        return v
```

![multichannel contrast and colors](img/multichannel_contrast.webp)

`add_image()` also accepts low-level per-call overrides (`channel_axis`, `colors`, `contrast_limits`,
`visibilities`, `opacity`) for arrays without their own OME metadata; prefer the `omero` convention above when
you can.

### Z-stacks and resolution pyramids

Any OME-NGFF store with a `z` axis or multiple `multiscales` levels gets a Z slider and pyramid-aware tiling
automatically -- that's where the quick start's `Z: 118/235` slider came from. There's nothing Shiny- or
Python-side to configure; it's a property of the store's metadata, read once at mount.

## Reading widget state

vizarr has no reactive accessors: channel color, contrast, and visibility set through its side panel are local
browser state that never reaches Python. Only the camera syncs back.

| Trait | Returns | Fires when | Default rate policy |
|---|---|---|---|
| `view_state` | `{"target": [x, y], "zoom": z}` (image-pixel coordinates; `zoom` follows deck.gl's convention, screen pixels per image pixel = `2 ** zoom`) | the user pans or zooms the viewer | debounced ~200 ms, not configurable from Python |

### `view_state`

`view_state` starts at `{}` before the viewer's first paint, then settles to vizarr's own "fit the whole image"
default a moment after mount. Setting `.widget.view_state = {...}` moves the camera in place;
`viewer.read("view_state")` is the only way to know what the user is looking at, and it already handles the
case before the viewer has rendered.

```{.python file="examples/04_camera_view_state.py"}
# vizarr has no accessors, but its
# `view_state` trait -- the pan/zoom camera, as {"target": [x, y], "zoom": z}
# -- syncs from the browser whenever you pan or zoom, debounced ~200ms.
# `viewer.read("view_state")` turns that into a reactive input (it falls
# through to reactive_read() on the rendered widget, and cancels on its own
# before the first render -- no manual `viewer.widget is None` check needed).
# Setting `.view_state` from Python flies the camera to a region of interest,
# in place (no re-render).
import tempfile

import numpy as np
import vizarr
import zarr
from shiny import reactive
from shiny.express import input, render, ui

from shinywidgets import render_vizarr

rng = np.random.default_rng(42)
n = 512
yy, xx = np.mgrid[0:n, 0:n]
nuclei = np.zeros((n, n), np.float32)
for _ in range(250):
    cy, cx, r = rng.integers(15, n - 15, 3)
    nuclei += rng.uniform(140, 240) * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * max(3, r % 8) ** 2))
image = nuclei.clip(0, 255).astype(np.uint8)[None, None, None, :, :]

grp = zarr.open_group(f"{tempfile.mkdtemp()}/nuclei.zarr", mode="w")
_ = grp.create_dataset("0", data=image, chunks=(1, 1, 1, 256, 256))
grp.attrs["multiscales"] = [{"version": "0.1", "datasets": [{"path": "0"}]}]

ui.page_opts(title="vizarr: reading the camera", fillable=True)

with ui.layout_sidebar():
    with ui.sidebar():
        ui.input_action_button("fly", "Fly to center")

        @render.code
        def camera():
            vs = viewer.read("view_state")
            if not vs:
                return "loading..."
            target = vs.get("target", [0, 0])
            return f"zoom:   {vs.get('zoom', 0):.2f}\ntarget: ({target[0]:.0f}, {target[1]:.0f})"

    with ui.card(full_screen=True):

        @render_vizarr
        def viewer():
            v = vizarr.Viewer()
            v.add_image(source=grp, name="nuclei")
            return v

    @reactive.effect
    @reactive.event(input.fly)
    def _():
        if viewer.widget is not None:
            viewer.widget.view_state = {"target": [256, 256], "zoom": 2.0}
```

![Default fit view](img/camera_before.webp){fig-alt="The viewer's read-only camera panel showing the default zoom and target before any panning, next to a Fly to center button"}
![Panned and zoomed](img/camera_after_panzoom.webp){fig-alt="After panning and zooming by hand, the camera panel reports a higher zoom value and a shifted target"}
![Flown to target (256, 256)](img/camera_after_fly.webp){fig-alt="The viewer after clicking Fly to center, with the camera panel now reporting a target of (256, 256)"}

### Minimap of the viewport

Converting `zoom`/`target` into an image-space crop uses deck.gl's zoom convention (screen pixels per image
pixel is `2 ** zoom`); the result is approximate, since Python doesn't know the viewer's exact on-screen pixel
size.

```{.python file="examples/07_linked_minimap.py"}
# The viewport you're looking at, drawn on a minimap of the whole image.
# `viewer.read("view_state")` is the only interaction state vizarr exposes
# (no accessors; it falls through to reactive_read() on the rendered
# widget), but it's enough to keep a second view in sync: `zoom` follows
# deck.gl's convention (screen pixels per image pixel is 2 ** zoom), so the
# viewport's image-space half-width is derived from the card's pixel size
# and the current zoom.
import tempfile

import matplotlib.pyplot as plt
import numpy as np
import vizarr
import zarr
from matplotlib.patches import Rectangle
from shiny import req
from shiny.express import render, ui

from shinywidgets import render_vizarr

rng = np.random.default_rng(1)
n = 512
yy, xx = np.mgrid[0:n, 0:n]
nuclei = np.zeros((n, n), np.float32)
for _ in range(250):
    cy, cx, r = rng.integers(15, n - 15, 3)
    nuclei += rng.uniform(140, 240) * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * max(3, r % 8) ** 2))
image = nuclei.clip(0, 255).astype(np.uint8)

grp = zarr.open_group(f"{tempfile.mkdtemp()}/nuclei.zarr", mode="w")
_ = grp.create_dataset("0", data=image[None, None, None, :, :], chunks=(1, 1, 1, 256, 256))
grp.attrs["multiscales"] = [{"version": "0.1", "datasets": [{"path": "0"}]}]

ui.page_opts(title="vizarr: viewport minimap", fillable=True)
CANVAS_PX = 700  # approximate on-screen width of the viewer card, in pixels

with ui.layout_columns(col_widths=(8, 4)):

    with ui.card(full_screen=True):

        @render_vizarr
        def viewer():
            v = vizarr.Viewer()
            v.add_image(source=grp, name="nuclei")
            return v

    with ui.card():
        ui.card_header("Minimap")

        @render.plot
        def minimap():
            vs = viewer.read("view_state")
            req(vs)
            target = vs.get("target", [n / 2, n / 2])
            half_width = (CANVAS_PX / 2) / (2 ** vs.get("zoom", 0))

            fig, ax = plt.subplots(figsize=(3, 3))
            ax.imshow(image, cmap="gray", vmin=0, vmax=255)
            ax.add_patch(
                Rectangle(
                    (target[0] - half_width, target[1] - half_width),
                    2 * half_width,
                    2 * half_width,
                    fill=False,
                    edgecolor="red",
                    linewidth=2,
                )
            )
            ax.set_xticks([])
            ax.set_yticks([])
            return fig
```

![Default view](img/minimap_before.webp){fig-alt="The viewer at its default zoom, with the minimap on the right showing a rectangle covering roughly the full image"}
![Viewport rectangle tracks the pan and zoom](img/minimap_after.webp){fig-alt="The viewer panned and zoomed in, with the minimap's rectangle now covering only the part of the image in view"}

### Live histogram of the viewport

The same crop, summarized with `numpy` and `matplotlib` instead of drawn as a rectangle: the pixels under the
camera, recomputed every time it settles.

```{.python file="examples/08_linked_histogram.py"}
# A live histogram of the pixels currently in view. vizarr only ever shows
# you pixels -- it has no notion of "the data under the viewport" -- but
# Python already holds the source array, so cropping it to the current
# `view_state` and summarizing it is just numpy, recomputed every time the
# camera settles (vizarr debounces `view_state` to ~200ms).
import tempfile

import matplotlib.pyplot as plt
import numpy as np
import vizarr
import zarr
from shiny import req
from shiny.express import render, ui

from shinywidgets import render_vizarr

rng = np.random.default_rng(1)
n = 512
yy, xx = np.mgrid[0:n, 0:n]
nuclei = np.zeros((n, n), np.float32)
for _ in range(250):
    cy, cx, r = rng.integers(15, n - 15, 3)
    nuclei += rng.uniform(140, 240) * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * max(3, r % 8) ** 2))
image = nuclei.clip(0, 255).astype(np.uint8)

grp = zarr.open_group(f"{tempfile.mkdtemp()}/nuclei.zarr", mode="w")
_ = grp.create_dataset("0", data=image[None, None, None, :, :], chunks=(1, 1, 1, 256, 256))
grp.attrs["multiscales"] = [{"version": "0.1", "datasets": [{"path": "0"}]}]

ui.page_opts(title="vizarr: viewport histogram", fillable=True)
CANVAS_PX = 700  # approximate on-screen width of the viewer card, in pixels

with ui.layout_columns(col_widths=(8, 4)):

    with ui.card(full_screen=True):

        @render_vizarr
        def viewer():
            v = vizarr.Viewer()
            v.add_image(source=grp, name="nuclei")
            return v

    with ui.card():
        ui.card_header("Intensity histogram (pixels in view)")

        @render.plot
        def histogram():
            vs = viewer.read("view_state")
            req(vs)
            target = vs.get("target", [n / 2, n / 2])
            half_width = (CANVAS_PX / 2) / (2 ** vs.get("zoom", 0))

            x0, x1 = np.clip([target[0] - half_width, target[0] + half_width], 0, n).astype(int)
            y0, y1 = np.clip([target[1] - half_width, target[1] + half_width], 0, n).astype(int)
            crop = image[y0:y1, x0:x1]

            fig, ax = plt.subplots(figsize=(3.3, 2.6))
            if crop.size:
                ax.hist(crop.ravel(), bins=32, range=(0, 255), color="#2ca02c")
            ax.set_xlabel("pixel intensity")
            ax.set_ylabel("count")
            fig.tight_layout()
            return fig
```

![Histogram of the pixels currently in view](img/histogram_after.webp)

## Updating in place

### Adding a layer

`.widget.add_image()` appends a new layer to the running viewer. vizarr's browser code only ever *adds* layers
-- there's no "remove" or "replace" -- so this never rebuilds the viewer, and the camera you already set stays
exactly where it was.

```{.python file="examples/05_add_layer_in_place.py"}
# `.widget.add_image()` appends a new layer to the running viewer: vizarr's
# browser code only ever *adds* layers (there's no "remove" or "replace"), so
# this never rebuilds the viewer or re-sends its JS bundle -- the camera you
# already set stays put. Compare this to a full re-render (next example),
# which always resets the camera unless you restore it yourself.
import tempfile

import numpy as np
import vizarr
import zarr
from shiny import reactive
from shiny.express import input, ui

from shinywidgets import render_vizarr


def single_channel_zarr(data, color):
    grp = zarr.open_group(f"{tempfile.mkdtemp()}/img.zarr", mode="w")
    _ = grp.create_dataset("0", data=data[None, None, None, :, :], chunks=(1, 1, 1, 256, 256))
    grp.attrs["multiscales"] = [{"version": "0.1", "datasets": [{"path": "0"}]}]
    grp.attrs["omero"] = {
        "channels": [{"color": color, "window": {"start": 0, "end": 255}, "active": True}]
    }
    return grp


rng = np.random.default_rng(0)
base = (rng.random((512, 512)) * 180 + 40).astype(np.uint8)
wedge = (np.triu(np.ones((512, 512))) * 220).astype(np.uint8)  # bright triangle

base_store = single_channel_zarr(base, "FFFFFF")
overlay_store = single_channel_zarr(wedge, "FF2222")

ui.page_opts(title="vizarr: add a layer in place", fillable=True)

ui.input_action_button("add", "Add overlay layer (in place)")

with ui.card(full_screen=True):

    @render_vizarr
    def viewer():
        v = vizarr.Viewer()
        v.add_image(source=base_store, name="base")
        return v


@reactive.effect
@reactive.event(input.add)
def _():
    if viewer.widget is not None:
        viewer.widget.add_image(source=overlay_store, name="overlay", opacity=0.5)
```

![One layer](img/addlayer_before.webp){fig-alt="The viewer showing a single base noise-texture layer, before clicking Add overlay layer"}
![Two layers, camera unchanged](img/addlayer_after.webp){fig-alt="The viewer after clicking Add overlay layer, now showing a second layer over the base noise texture with the camera unchanged"}

### Changing an existing layer

A channel's contrast, color, and visibility are fixed when its layer is added -- there's no Python-side call
that updates one already on screen. So a Shiny input that controls an *existing* channel (a contrast slider,
say) has to rebuild the viewer: the render function reruns and returns a brand new `vizarr.Viewer()`, with the
channel's `window` taken from the current input value.

```{.python file="examples/06_channel_toggle_rerender.py"}
# A channel's contrast/color/visibility is fixed when its layer is added --
# vizarr's browser code never updates an already-added layer, only appends new
# ones (see the previous example). So a Shiny input that controls an
# *existing* channel (here, a contrast slider) has to rebuild the viewer: the
# render function reruns and returns a fresh `vizarr.Viewer()`, with the
# channel's `window` taken from the current slider value.
#
# Unlike the add-a-layer case, the camera can't be reliably carried across
# this kind of re-render: vizarr's deck.gl view always re-fits itself to the
# whole image on mount and reports that back to Python a moment later,
# racing (and often beating) any `view_state` you restore -- so a
# contrast/channel control like this one is simplest to accept as a full
# reset of the camera.
import tempfile

import numpy as np
import vizarr
import zarr
from shiny.express import input, ui

from shinywidgets import render_vizarr

rng = np.random.default_rng(1)
n = 512
yy, xx = np.mgrid[0:n, 0:n]
nuclei = np.zeros((n, n), np.float32)
for _ in range(250):
    cy, cx, r = rng.integers(15, n - 15, 3)
    nuclei += rng.uniform(140, 240) * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * max(3, r % 8) ** 2))
image = nuclei.clip(0, 255).astype(np.uint8)

grp = zarr.open_group(f"{tempfile.mkdtemp()}/nuclei.zarr", mode="w")
_ = grp.create_dataset("0", data=image[None, None, None, :, :], chunks=(1, 1, 1, 256, 256))
grp.attrs["multiscales"] = [{"version": "0.1", "datasets": [{"path": "0"}]}]

ui.page_opts(title="vizarr: contrast slider (re-render)", fillable=True)

ui.input_slider("max_contrast", "Contrast ceiling", min=40, max=255, value=255, step=5)

with ui.card(full_screen=True):

    @render_vizarr
    def viewer():
        grp.attrs["omero"] = {
            "channels": [
                {
                    "color": "44FF88",
                    "label": "nuclei",
                    "active": True,
                    "window": {"start": 0, "end": input.max_contrast()},
                }
            ]
        }
        v = vizarr.Viewer()
        v.add_image(source=grp, name="nuclei")
        return v
```

![Zoomed in, ceiling 255](img/contrast_before.webp){fig-alt="A zoomed-in vizarr view of glowing green nuclei under a Contrast ceiling slider set to 255, with a nuclei channel panel at the top left"}
![Ceiling lowered to 150, camera reset](img/contrast_after.webp){fig-alt="The vizarr viewer after lowering the Contrast ceiling to 150, rebuilt with the camera reset to its default fit view"}

A contrast slider like this one has to rebuild the viewer, so the camera resets to the default fit view on
every change. Accept that reset for controls that must change an existing layer, rather than trying to restore
the camera yourself -- a reliable restore needs more timing-dependent machinery than it's worth.

## Large data

vizarr reads a multiscale OME-Zarr pyramid and fetches only the chunks the current pan/zoom level needs. The
practical limit is how those chunks reach the browser, not image size itself: a remote URL is fetched by the
browser directly and scales to gigapixel stores, while a local array is served through the Shiny session, which
is slower for anything large. Prefer a remote Zarr store over `add_image()` on a big local array when the image
is large.

## Layout and sizing

In a filling layout, the viewer grows or shrinks to fit its container; an explicit `output_widget(height=...)`
sizes it to that height instead. Otherwise vizarr's own `height` trait applies (default `"500px"`) -- setting
it yourself (`vizarr.Viewer(height="300px")`) opts out of filling, and an explicit output height still wins
over it.

## Learn more

- [vizarr on GitHub](https://github.com/hms-dbmi/vizarr)
- [Viv](https://github.com/hms-dbmi/viv) -- the GPU rendering layer vizarr builds on
- [OME-NGFF specification](https://ngff.openmicroscopy.org/) -- the `multiscales`/`omero` metadata convention
- [Image Data Resource](https://idr.openmicroscopy.org/) -- public OME-Zarr datasets for testing
- [pyvista](../pyvista/index.md), [k3d](../k3d/index.md) -- 3D meshes and volumes
- [lonboard](../lonboard/index.md), [maplibre](../maplibre/index.md) -- geospatial raster and vector data
- [ipyaladin](../ipyaladin/index.md) -- sky surveys
- [nglview](../nglview/index.md) -- molecular structures
