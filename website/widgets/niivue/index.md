---
title: NiiVue
pagetitle: "NiiVue in Shiny for Python"
decorator: render_niivue
extra: shinywidgets[niivue]
category: Scientific
upstream: https://niivue.com
hero: img/02_slice_types_render.webp
tagline: A clinical-grade WebGL2 neuroimaging viewer -- volumes, overlays, and meshes -- as a reactive Shiny output.
accessors: [location]
description: "A clinical-grade WebGL2 neuroimaging viewer -- volumes, overlays, and meshes -- as a reactive Shiny output."
image: "img/02_slice_types_render.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: niivue
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[NiiVue](https://niivue.com) is a WebGL2 viewer for neuroimaging data -- NIfTI and DICOM volumes, statistical
overlays, and cortical surface meshes -- shown as 2D slices, a multiplanar grid, or a full 3D render, all in the
browser. With `@render_niivue`, the crosshair's position and the intensity under it reach your app through
`location()`, so a readout, plot, or table can follow wherever the user looks in the scan.

![A gray 3D surface render of the MNI152 brain template, one of NiiVue's five switchable slice-view layouts](img/02_slice_types_render.webp)

*A 3D volume render of an MNI152 template scan -- one of five slice-view layouts NiiVue switches between live.
[Try the app](examples/02_slice_types.py).*

## Installation

```sh
pip install 'shinywidgets[niivue]'
```

This installs `ipyniivue`. Some examples also use
[`nibabel`](https://nipy.org/nibabel/) (`pip install nibabel`) to read or build NIfTI files on the Python side --
it's not required for `render_niivue` itself.

## Quick start

A minimal viewer of a public MNI152 template scan. NiiVue's demo images are plain HTTPS files; passing a URL means
the *browser* fetches the volume directly, so nothing is downloaded to your machine or re-encoded by Python.

```{.python file="examples/01_quickstart.py"}
from ipyniivue import NiiVue, Volume
from shiny.express import ui
from shinywidgets import render_niivue

ui.page_opts(title="NiiVue quickstart", fillable=True)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(url="https://niivue.com/demos/images/mni152.nii.gz")])
    return nv
```

![Default multiplanar view of an MNI152 template scan: axial, coronal, and sagittal slices, each with a red crosshair](img/01_quickstart.webp)

With no explicit height, NiiVue's default multiplanar layout picks axial/coronal/sagittal panes (or adds a 3D
render pane too, if the container is roomy enough) and adapts to the container's aspect ratio automatically.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_atlas_explorer_jumped.webp) Atlas region lookup with a landmark dropdown](gallery/showcase_atlas_explorer.py)
[![](img/04_mesh.webp) A cortical surface mesh with a functional overlay](examples/04_mesh.py)
[![](img/03_stat_overlay_highthresh.webp) Threshold a statistical overlay live](examples/03_stat_overlay.py)
[![](img/10_timeseries_after.webp) Crosshair driving a 4D time-series plot](examples/10_timeseries_4d.py)
[![](img/09_atlas_label_after.webp) Click a region to identify it](examples/09_atlas_label.py)
[![](img/02_slice_types_render.webp) Every slice type, switched live](examples/02_slice_types.py)
[![](img/06_frame4d_8.webp) Scrub through a 4D scan](examples/06_frame4d.py)
[![](img/05_numpy_volume.webp) Your own numpy array as a volume](examples/05_numpy_volume.py)
[![](img/11_jump_after.webp) Jump the crosshair to a named landmark](examples/11_jump_crosshair.py)
[![](img/07_location_after.webp) The crosshair as a reactive input](examples/07_location_accessor.py)
[![](img/gallery_template_mri_viewer.webp) A starting template for your own viewer](gallery/template_mri_viewer.py)
:::

### Cortical surface mesh

Meshes (`.mz3`, `.gii`, `.obj`, and more) render alongside or instead of volumes. A `MeshLayer` drapes a scalar
map (here, a motor-task activation map) on top of the surface.

```{.python file="examples/04_mesh.py"}
from ipyniivue import Mesh, MeshLayer, NiiVue
from shiny.express import ui
from shinywidgets import render_niivue

ui.page_opts(title="Cortical surface mesh", fillable=True)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_meshes(
        [
            Mesh(
                url="https://niivue.com/demos/images/BrainMesh_ICBM152.lh.mz3",
                rgba255=[200, 200, 200, 255],
                layers=[
                    MeshLayer(
                        url="https://niivue.com/demos/images/BrainMesh_ICBM152.lh.motor.mz3",
                        colormap="warm",
                        opacity=0.7,
                    )
                ],
            )
        ]
    )
    return nv
```

![A gold cortical surface mesh draped with a warm-colored motor-task activation overlay](img/04_mesh.webp)

### Volume from a numpy array

Any 3D numpy array can become a volume: wrap it with `nibabel`, write it to an in-memory buffer, and hand the
bytes to `Volume(data=...)`. No file on disk, no server round trip beyond the initial render. `name=` is required
when using `data=` (NiiVue uses it to label the volume; there's no file path to infer one from).

```{.python file="examples/05_numpy_volume.py"}
from io import BytesIO

import nibabel as nib
import numpy as np
from ipyniivue import NiiVue, Volume
from shiny.express import ui
from shinywidgets import render_niivue

ui.page_opts(title="Volume from a numpy array", fillable=True)

# A smooth synthetic blob: a Gaussian bump off-center in a 64^3 volume.
grid = np.linspace(-1, 1, 64)
x, y, z = np.meshgrid(grid, grid, grid, indexing="ij")
data = np.exp(-(((x - 0.3) ** 2 + y**2 + (z + 0.2) ** 2) / 0.15)).astype(np.float32)

img = nib.Nifti1Image(data, affine=np.eye(4))
buffer = BytesIO()
img.to_file_map({"image": nib.FileHolder(fileobj=buffer)})


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes(
        [Volume(data=buffer.getvalue(), name="blob.nii", colormap="viridis")]
    )
    return nv
```

[`examples/05_numpy_volume.py`](examples/05_numpy_volume.py) (needs `nibabel`)

![A synthetic Gaussian-blob volume built from a numpy array, shown as three glowing patches across the multiplanar view](img/05_numpy_volume.webp)

## Reacting to interaction

Every `@render_niivue` output has one accessor, `brain.location()`, that reports where the crosshair is. Call it
from any reactive context, the same way you'd call `input.my_slider()`, and that context re-runs whenever the
user clicks or drags.

### Click to inspect a voxel

```{.python file="examples/07_location_accessor.py"}
from ipyniivue import NiiVue, Volume
from shiny.express import render, ui
from shinywidgets import render_niivue

ui.page_opts(title="Crosshair location", fillable=True)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(url="https://niivue.com/demos/images/mni152.nii.gz")])
    return nv


@render.code
def readout():
    loc = brain.location()
    if loc.get("seeded"):
        return "Click the brain to inspect a voxel"
    mm = loc["mm"][:3]
    value = loc["values"][0]["value"]
    return f"mm: ({mm[0]:.1f}, {mm[1]:.1f}, {mm[2]:.1f})\nintensity: {value:.1f}"
```

![Seeded at the volume center](img/07_location_before.webp){fig-alt="The same multiplanar brain view with the crosshair at the center of the volume, before any click, and the readout below showing that center location"}
![Clicked a voxel](img/07_location_after.webp){fig-alt="Multiplanar view with the crosshair moved off-center; the readout below prints its mm coordinates and intensity"}

`location()` is never `None`: it's seeded with the volume center until the first click or drag.

## Updating in place

Every `set_*` method on `.widget` (`set_colormap`, `set_opacity`, `set_gamma`, `set_slice_type`, and so on) and
every writable trait (`volumes[i].cal_min`, `volumes[i].frame_4d`, `scene.crosshair_pos`) applies live, in the
browser, without re-rendering the output. This matters more for NiiVue than most widgets: a re-render resends the
whole viewer and every loaded volume, where an in-place update sends only what changed (see [Large
data](#large-data)). Each of the following examples follows the same pattern: a `@reactive.effect` reading an
input and calling a `set_*` method or assigning a trait on `brain.widget`.

One wrinkle this widget *doesn't* have: most in-place-update patterns need `reactive.isolate()` to avoid a loop
when the effect also depends on the widget's own reported state. NiiVue never needs it, because programmatic
writes (like setting `scene.crosshair_pos`) don't echo back through `location()` -- only genuine browser clicks
and drags do. An effect that sets the crosshair from an input can't re-trigger itself.

### Switching slice types

`set_slice_type` changes the view -- 2D axial/coronal/sagittal, a multiplanar grid, or a ray-cast 3D render --
without re-sending the volume.

```{.python file="examples/02_slice_types.py"}
from ipyniivue import NiiVue, SliceType, Volume
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_niivue

SLICES = {
    "Axial": SliceType.AXIAL,
    "Coronal": SliceType.CORONAL,
    "Sagittal": SliceType.SAGITTAL,
    "Multiplanar": SliceType.MULTIPLANAR,
    "3D render": SliceType.RENDER,
}

ui.page_opts(title="Slice types", fillable=True)
ui.input_radio_buttons("view", "View", list(SLICES), selected="Multiplanar", inline=True)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(url="https://niivue.com/demos/images/mni152.nii.gz")])
    return nv


@reactive.effect
def _():
    brain.widget.set_slice_type(SLICES[input.view()])
```

![Multiplanar view](img/02_slice_types_multiplanar.webp){fig-alt="Axial, coronal, and sagittal panes shown together with the Multiplanar radio button selected"}
![3D render view](img/02_slice_types_render.webp){fig-alt="A gray 3D surface render of the brain with the 3D render radio button selected"}

### Live statistical thresholds

A second `Volume` layered on top of the structural scan becomes a statistical overlay. `cal_min`/`cal_max` are the
display thresholds (the classic "only show `|z| > 2.3`" slider); setting them on the `Volume` object re-maps the
color scale instantly, with no re-render. The data here is an unthresholded group-level z-map from the
[NARPS](https://www.narps.info/) reproducibility study.

```{.python file="examples/03_stat_overlay.py"}
from ipyniivue import NiiVue, Volume
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_niivue

ui.page_opts(title="Statistical overlay", fillable=True)
with ui.sidebar():
    ui.input_select("cmap", "Colormap", ["warm", "redyell", "winter", "actc"])
    ui.input_slider("thresh", "Threshold |z|", 0.0, 6.0, value=2.3, step=0.1)
    ui.input_slider("opacity", "Opacity", 0.0, 1.0, value=0.8, step=0.05)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes(
        [
            Volume(url="https://niivue.com/demos/images/mni152.nii.gz"),
            Volume(
                url="https://niivue.com/demos/images/narps-4735_50GV-hypo1_unthresh.nii.gz",
                colormap="warm",
                cal_min=2.3,
                cal_max=6.0,
                opacity=0.8,
            ),
        ]
    )
    return nv


@reactive.effect
def _():
    overlay = brain.widget.volumes[1]
    brain.widget.set_colormap(overlay.id, input.cmap())
    overlay.cal_min = input.thresh()
    brain.widget.set_opacity(1, input.opacity())
```

![Threshold |z| = 2.3](img/03_stat_overlay_default.webp){fig-alt="A multiplanar brain scan with orange statistical overlay patches, beside controls for Colormap warm, Threshold |z| set to 2.3 and Opacity 0.8"}
![Threshold |z| = 4.0](img/03_stat_overlay_highthresh.webp){fig-alt="The same brain scan and statistical overlay with the Threshold |z| slider raised to 4.0"}

### Scrubbing 4D frames

A 4D NIfTI (here, a perfusion MRI time series) carries a `frame_4d` trait on its `Volume`: set it to scrub through
frames in place.

```{.python file="examples/06_frame4d.py"}
from ipyniivue import NiiVue, Volume
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_niivue

ui.page_opts(title="4D volume frames", fillable=True)
ui.input_slider("frame", "Frame", 0, 9, value=0)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(url="https://niivue.com/demos/images/pcasl.nii.gz")])
    return nv


@reactive.effect
def _():
    brain.widget.volumes[0].frame_4d = input.frame()
```

![Frame 0](img/06_frame4d_0.webp){fig-alt="4D perfusion scan at frame 0, with the Frame slider near its left end"}
![Frame 8](img/06_frame4d_8.webp){fig-alt="Same scan scrubbed to frame 8, now noticeably brighter, with the slider near its right end"}

### Jumping to a landmark

`nv.frac2mm()`/`nv.mm2frac()` don't work server-side: calling `frac2mm` after loading a volume raises
`RuntimeError: Volume coordinate transformation matrices are not available` -- those matrices exist only in the
browser. To jump to a known millimeter coordinate, load the same file with `nibabel` locally and use its affine
to compute a voxel index, then divide by the volume's shape to get the `[0, 1]` fraction `scene.crosshair_pos`
expects.

```{.python file="examples/11_jump_crosshair.py"}
from pathlib import Path

import nibabel as nib
import numpy as np
from ipyniivue import NiiVue, Volume, download_dataset
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_niivue

ui.page_opts(title="Jump to a landmark", fillable=True)

LANDMARKS_MM = {
    "Left amygdala": (-23, -5, -18),
    "Right amygdala": (23, -5, -18),
    "Anterior cingulate": (0, 30, 20),
    "Left motor cortex (hand knob)": (-38, -22, 52),
}
ui.input_select("landmark", "Jump to", list(LANDMARKS_MM))

CACHE = Path.home() / ".cache" / "niivue-guide"
if not (CACHE / "mni152.nii.gz").exists():
    download_dataset(dest_folder=CACHE, files=["mni152.nii.gz"])
MNI = nib.load(CACHE / "mni152.nii.gz")
TO_VOX = np.linalg.inv(MNI.affine)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(path=CACHE / "mni152.nii.gz")])
    return nv


@reactive.effect
def _():
    mm = LANDMARKS_MM[input.landmark()]
    vox = (TO_VOX @ np.array([*mm, 1.0]))[:3]
    brain.widget.scene.crosshair_pos = list(vox / np.array(MNI.shape))
```

[`examples/11_jump_crosshair.py`](examples/11_jump_crosshair.py) (needs `nibabel`)

![Left amygdala](img/11_jump_before.webp){fig-alt="Crosshair jumped to the left amygdala after picking it from the landmark dropdown"}
![Left motor cortex (hand knob)](img/11_jump_after.webp){fig-alt="The same brain view after picking Left motor cortex (hand knob) from the landmark dropdown, with the crosshair jumped to that location"}

Setting `scene.crosshair_pos` moves the crosshair in the browser immediately; it does **not** trigger
`location()` or `on_location_change` (those only fire for events the browser itself originates), so a jump like
this won't show up in a `location()`-driven readout until the user clicks again.

## Linking widgets

### 4D time-series plot

`location()` reports the voxel under the crosshair, but only its intensity in whatever frame is currently
displayed. For the full time course, index into the same 4D array locally with `nibabel`, using `location()["vox"]`
to pick the voxel -- both the viewer and the local array come from the same file, so the indices line up.

```{.python file="examples/10_timeseries_4d.py"}
from pathlib import Path

import matplotlib.pyplot as plt
import nibabel as nib
from ipyniivue import NiiVue, Volume, download_dataset
from shiny.express import render, ui
from shinywidgets import render_niivue

ui.page_opts(title="4D intensity profile", fillable=True)

CACHE = Path.home() / ".cache" / "niivue-guide"
if not (CACHE / "pcasl.nii.gz").exists():
    download_dataset(dest_folder=CACHE, files=["pcasl.nii.gz"])
TIMESERIES = nib.load(CACHE / "pcasl.nii.gz").get_fdata()  # shape: (x, y, z, time)


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(path=CACHE / "pcasl.nii.gz")])
    return nv


@render.plot
def profile():
    loc = brain.location()
    fig, ax = plt.subplots()
    if loc.get("seeded"):
        ax.set_title("Click the scan to plot a voxel's time course")
        return fig
    i, j, k = loc["vox"]
    ax.plot(TIMESERIES[i, j, k, :], marker="o")
    ax.set(xlabel="frame", ylabel="signal", title=f"Voxel {(i, j, k)}")
    return fig
```

[`examples/10_timeseries_4d.py`](examples/10_timeseries_4d.py) (needs `nibabel`; downloads a demo scan on first
run)

![No voxel clicked yet](img/10_timeseries_before.webp){fig-alt="A grayscale 4D brain scan with its red crosshair at the default position above an empty plot titled Click the scan to plot a voxel's time course"}
![Time course for a clicked voxel](img/10_timeseries_after.webp){fig-alt="The same app after clicking a voxel, with the crosshair moved and a line plot of signal across frames below, titled Voxel (26, 22, 2)"}

The [atlas explorer](gallery/showcase_atlas_explorer.py) combines this pattern with the atlas-label lookup and
the landmark dropdown into one app.

## Accessor reference

| Accessor | Returns | Before any interaction | Across a re-render | Default rate policy |
|---|---|---|---|---|
| `location()` | `dict` (`ax_cor_sag`, `frac`, `mm`, `vox`, `values`, `string`, `xy`) | seeded value: `{"frac": [0.5, 0.5, 0.5], "seeded": True}` (the volume center) | re-seeded from the new viewer | debounce, 250 ms |

### `location()`

`location()` never returns `None` -- it's seeded at render with the volume center (`{"frac": [0.5, 0.5, 0.5],
"seeded": True}`), before the user has clicked anything, and a click or drag replaces it with the full payload.
Check `loc.get("seeded")` to tell "showing the center, nothing clicked yet" from a real crosshair report; a
re-render builds a new viewer and re-seeds back to the center, so a dashboard reset or a tab switch that
re-renders the output clears any prior click the same way.

The payload:

- **`mm`**: a 4-vector `[x, y, z, 1]` (the trailing `1` is a homogeneous-coordinate artifact; slice to `[:3]`).
- **`vox`**: integer voxel indices `[i, j, k]` into the *first* loaded volume's array.
- **`frac`**: the first volume's voxel position as a fraction of its dimensions (`0.0`-`1.0` per axis) -- this is
  the coordinate space `scene.crosshair_pos` uses (see [Jumping to a landmark](#jumping-to-a-landmark)).
- **`values`**: a list with one entry **per loaded volume**, in load order -- `{"name", "value", "id", "mm",
  "vox"}` -- each with its own `vox`/`mm`, since different volumes can have different voxel grids. `values[i]`
  does *not* round or format `value`; it's a raw float.
- **`string`**: NiiVue's own formatted summary (`"-46×-17×11×0 = 34.844   "`), handy for a quick label.
- **`ax_cor_sag`**: which of the three 2D views the event came from (`0` axial, `1` coronal, `2` sagittal).

Loading a label atlas (here, [AAL](https://www.gin.cnrs.fr/en/tools/aal/)) as a second volume turns
`location()["values"][1]["value"]` into a region index -- no coordinate math needed, since NiiVue already looked
up the intensity at the crosshair for *that* volume's own voxel grid. Match it against the atlas's label list
(fetched once from the same JSON NiiVue itself uses) for a human-readable name. This indexes the same way
`ipyniivue.LUT.labels` does -- both treat the label array as directly indexed by the intensity/palette value, with
index `0` reserved for background (`"Air"` in this LUT) -- so reading the plain JSON here gives the same mapping
you'd get by constructing a `LUT` from it and reading `.labels[region_index]`.

```{.python file="examples/09_atlas_label.py"}
import json
import urllib.request

from ipyniivue import NiiVue, Volume
from shiny import ui as core_ui
from shiny.express import render, ui
from shinywidgets import render_niivue

ui.page_opts(title="Atlas region lookup", fillable=True)

with urllib.request.urlopen("https://niivue.com/demos/images/aal.json") as resp:
    AAL_LABELS = json.load(resp)["labels"]


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes(
        [
            Volume(url="https://niivue.com/demos/images/mni152.nii.gz"),
            Volume(
                url="https://niivue.com/demos/images/aal.nii.gz",
                colormap="actc",
                opacity=0.5,
            ),
        ]
    )
    return nv


@render.ui
def region_card():
    loc = brain.location()
    if loc.get("seeded"):
        return ui.p("Click a region to identify it.")
    region_index = round(loc["values"][1]["value"])
    region = AAL_LABELS[region_index] if region_index else "none (background)"
    mm = loc["mm"][:3]
    return core_ui.card(
        ui.h5(region.replace("_", " ")),
        f"MNI (x, y, z): {mm[0]:.0f}, {mm[1]:.0f}, {mm[2]:.0f} mm",
    )
```

![Multiplanar view with an AAL atlas overlay; the panel below names the clicked region as Hippocampus R](img/09_atlas_label_after.webp)

Note the `shiny.ui.card`/`shiny.express.ui` split: inside a `@render.ui` function you build and *return* a value,
so you need the core `shiny.ui` constructors (which take children as positional arguments); `shiny.express.ui`'s
layout components like `card` are context managers for the page body, not value-returning functions.

### Beyond the accessor: `reactive_read`

`nv.widget.scene.crosshair_pos` only moves the crosshair when Python sets it; a click or drag in the browser
never changes it, so `reactive_read(nv.widget.scene, "crosshair_pos")` can't see those. Use `location()` for
anything the user does in the browser.

## Tuning accessors

### Reading on demand

Because `location()` is live from the moment the viewer renders and keeps reporting whether or not anything has
read it yet, it's safe to read from a button handler that doesn't run until well after the user clicked --
no warm-up read needed first. This button appends the crosshair's current position to a running list of
bookmarks each time it's pressed.

```{.python file="examples/12_save_location.py"}
from ipyniivue import NiiVue, Volume
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_niivue

ui.page_opts(title="Bookmark the crosshair", fillable=True)
ui.input_action_button("bookmark", "Bookmark this spot")

bookmarks = reactive.Value([])


@render_niivue
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(url="https://niivue.com/demos/images/mni152.nii.gz")])
    return nv


@reactive.effect
@reactive.event(input.bookmark)
def _():
    loc = brain.location()
    if loc.get("seeded"):
        return  # nothing clicked yet -- don't bookmark the volume center
    mm = loc["mm"][:3]
    bookmarks.set([*bookmarks(), f"({mm[0]:.0f}, {mm[1]:.0f}, {mm[2]:.0f}) mm"])


@render.ui
def saved():
    if not bookmarks():
        return ui.p("No bookmarks yet.")
    return ui.tags.ul(*[ui.tags.li(b) for b in bookmarks()])
```

![Multiplanar view with a bulleted list of two bookmarked crosshair coordinates below the Bookmark button](img/12_save_location_after.webp)

### Rate limiting

`location()` debounces at 250 ms by default, because a crosshair drag fires many events in quick succession --
without debouncing, every pixel of mouse movement would trigger a re-render of anything downstream. Pass
`rate_delay=0` to the decorator to see every event immediately (reasonable if your app only cares about discrete
clicks, not continuous dragging), or `rate_policy="throttle"` for a steady trickle of updates during a drag
instead of one value at the end.

```{.python file="examples/08_rate_limiting.py"}
from ipyniivue import NiiVue, Volume
from shiny.express import render, ui
from shinywidgets import render_niivue

ui.page_opts(title="No debounce", fillable=True)


@render_niivue(rate_delay=0)
def brain():
    nv = NiiVue()
    nv.load_volumes([Volume(url="https://niivue.com/demos/images/mni152.nii.gz")])
    return nv


@render.code
def readout():
    loc = brain.location()
    return "Click the brain to inspect a voxel" if loc.get("seeded") else loc["string"]
```

![Multiplanar view with rate_delay=0, printing the crosshair's raw coordinate-and-intensity string on every event](img/08_rate_limiting.webp)

## Large data

NiiVue draws volumes with WebGL2 (the "draw it with the GPU in the browser" approach -- see
[Large data & performance's three approaches](../../guide/performance/index.md#three-approaches-to-large-data)).
`Volume(url=...)` keeps remote data cheap by letting the browser fetch it directly (the closest thing here to
"only send what's visible"), and in-place `.widget` updates send only the changed trait instead of re-exporting
the whole scene -- prefer both over a re-render whenever the data itself hasn't changed.

## Layout and sizing

- Leave `height=` off of `NiiVue()` itself. It sets the **canvas's** pixel height, which then disagrees with the
  **output's** height (set via fill layout or `output_widget(height=...)`), causing clipping or dead space. Don't
  pass it in Shiny.
- With no explicit height, the canvas fills its container exactly, including through `full_screen` toggles and
  hidden-tab-then-shown sequences.
- An explicit `output_widget(height="400px")` is respected normally; just don't *also* set `NiiVue(height=...)`.
- NiiVue's `MultiplanarType.AUTO` (the default) picks the pane arrangement based on the container's aspect ratio
  -- a wide, short container gets three panes side by side; a more square one can fit a fourth (3D render) pane
  too. This is automatic and not something you need to configure for ordinary layouts.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use NiiVue:

::: {#gallery-apps}
:::

## Learn more

- [NiiVue documentation](https://niivue.com)
- [NiiVue live demos](https://niivue.com/demos/features/)
- [ipyniivue on GitHub](https://github.com/niivue/ipyniivue)
- [AAL atlas](https://www.gin.cnrs.fr/en/tools/aal/)
- [NARPS reproducibility dataset](https://www.narps.info/)
- Related guides in this roster: [k3d](../k3d/index.md), [ipyvolume](../ipyvolume/index.md),
  [pythreejs](../pythreejs/index.md) for non-medical 3D scenes; [itables](../itables/index.md) and
  [reactable](../reactable/index.md) for table-driven linked views
