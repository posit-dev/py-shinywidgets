---
title: pythreejs
pagetitle: "pythreejs in Shiny for Python"
decorator: render_pythreejs
extra: shinywidgets[pythreejs]
category: 3D
upstream: https://pythreejs.readthedocs.io
hero: img/hero.webp
tagline: Build a custom three.js scene graph in Python -- meshes, lights, cameras -- that orbits, picks, and animates live.
accessors: [camera]
description: "Build a custom three.js scene graph in Python -- meshes, lights, cameras -- that orbits, picks, and animates live."
image: "img/hero.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: pythreejs
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[pythreejs](https://pythreejs.readthedocs.io) is a full Python binding to [three.js](https://threejs.org/), the
WebGL scene-graph library: `Scene`, `Camera`, `Mesh`, `Geometry`, `Material`, and lights are all separate Python
objects you wire together yourself. `@render_pythreejs` renders a `pythreejs.Renderer` (a scene plus a camera) as
a Shiny output, filling its container by default. One accessor, `camera()`, reads the live camera the same way
`input.x()` reads an input, turning the viewport itself into reactive state.

![3D scene with a single red cube lit from above, rendered as an interactive pythreejs widget on a dark background](img/hero.webp)

*A scene graph built from three Python objects: one `Mesh`, one `DirectionalLight`, one `PerspectiveCamera`.*

## Installation

```
pip install 'shinywidgets[pythreejs]'
```

## Quick start

A scene is a `Scene` (holding meshes and lights), a `Camera`, and the `Renderer` that draws them together. Two
upstream defaults are worth setting explicitly from the start: `Scene.background` is white, and a
`DirectionalLight` left without an explicit `target`/`shadow` has pythreejs create them in the browser instead.

```{.python file="examples/01_quickstart.py"}
import pythreejs as p3
from shiny.express import ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_pythreejs
    def scene():
        cube = p3.Mesh(p3.BoxGeometry(1, 1, 1), p3.MeshStandardMaterial(color="#d62728"))

        # Give the light an explicit target (added to the scene) and shadow
        # (with a camera): pythreejs creates both in the browser otherwise,
        # which logs a harmless console error on every re-render (see
        # Gotchas)
        light = p3.DirectionalLight(position=[3, 5, 2])
        light.target = p3.Object3D()
        light.shadow = p3.DirectionalLightShadow(camera=p3.OrthographicCamera())

        # Scene.background defaults to white and paints over the renderer's
        # clear color, so set it here for a dark viewport
        sc = p3.Scene(
            background="#101014",
            children=[cube, light, light.target, p3.AmbientLight(intensity=0.5)],
        )
        camera = p3.PerspectiveCamera(position=[0, 0, 3.5], fov=50)
        controls = p3.OrbitControls(controlling=camera)
        return p3.Renderer(scene=sc, camera=camera, controls=[controls])
```

![A red cube viewed nearly head-on, built from a pythreejs mesh, camera, and light in a few lines of Python](img/01_quickstart.webp)

`OrbitControls` is what makes the canvas draggable and scrollable -- attach it to the camera and dragging/
scrolling just works, no event wiring required.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_orrery_pick.webp) An animated multi-body scene, click to identify](gallery/showcase_orrery.py)
[![](img/gallery_template.webp) A reusable shape/color/wireframe scene template](gallery/template_scene_explorer.py)
[![](img/02_scene_graph.webp) Swap shape, color, and material live](examples/02_scene_graph.py)
[![](img/03_parametric_surface.webp) A rippled surface built from numpy](examples/03_parametric_surface.py)
[![](img/04_camera_after.webp) Read the camera as the user orbits](examples/04_camera_accessor.py)
[![](img/05_picker_after.webp) Click a shape, read the hit point](examples/05_picker_reactive_read.py)
[![](img/06_material_after.webp) Restyle material without rebuilding](examples/06_inplace_material.py)
[![](img/07_animation_t1.webp) A continuous Python-driven spin](examples/07_inplace_animation.py)
[![](img/08_click_history.webp) Every click, logged to a table](examples/08_link_click_history.py)
[![](img/09_bookmarks_restored.webp) Save and restore a viewpoint](examples/09_link_viewpoint_bookmarks.py)
[![](img/10_marker_after.webp) Click to drop a marker](examples/10_link_picked_marker.py)
[![](img/12_geometry_after.webp) Deform a mesh's vertices in place](examples/12_inplace_geometry.py)
:::

## The scene graph

Every piece -- mesh, geometry, material, light, camera, controls -- is its own widget. Construct them inside the
render function (so each session gets its own instances), add meshes and lights to a `Scene`, and swap any of
them independently; a shape or color change here only touches the one mesh, not the whole graph.

### Swap shape, color, and material

```{.python file="examples/02_scene_graph.py"}
import pythreejs as p3
from shiny.express import input, render, ui
from shinywidgets import reactive_read, render_pythreejs

GEOMETRIES = {
    "Box": lambda: p3.BoxGeometry(1, 1, 1),
    "Sphere": lambda: p3.SphereGeometry(0.8, widthSegments=32, heightSegments=16),
    "Torus knot": lambda: p3.TorusKnotGeometry(0.6, 0.2, 128, 16),
}
COLORS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd"]

ui.page_opts(fillable=True)

with ui.layout_sidebar():
    with ui.sidebar():
        ui.input_select("shape", "Shape", list(GEOMETRIES))
        ui.input_select("color", "Color", COLORS)

        @render.text
        def camera_txt():
            pos = reactive_read(scene.widget.camera, "position")
            return f"Camera: ({pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f})"

    with ui.card(full_screen=True):
        ui.card_header("Drag to orbit, scroll to zoom")

        @render_pythreejs
        def scene():
            # Each piece of the scene graph -- mesh, geometry, material,
            # light, camera, controls -- is its own widget; build them inside
            # the render function so each session gets its own instances
            light = p3.DirectionalLight(position=[3, 5, 2])
            light.target = p3.Object3D()
            light.shadow = p3.DirectionalLightShadow(camera=p3.OrthographicCamera())

            mesh = p3.Mesh(
                GEOMETRIES[input.shape()](),
                p3.MeshStandardMaterial(color=input.color(), roughness=0.4),
            )
            sc = p3.Scene(
                background="#101014",
                children=[mesh, light, light.target, p3.AmbientLight(intensity=0.5)],
            )
            camera = p3.PerspectiveCamera(position=[0, 0, 3.5], fov=50)
            controls = p3.OrbitControls(controlling=camera)
            return p3.Renderer(scene=sc, camera=camera, controls=[controls])
```

![scene graph box](img/02_scene_graph_box.webp){fig-alt="Scene with a red box selected from Shape and Color dropdowns, the camera position readout updating as it's dragged to orbit"} ![scene graph torus knot](img/02_scene_graph.webp){fig-alt="The same scene after switching the Shape dropdown to a torus knot, with the camera position readout beside it"}

### Custom geometry from numpy

`BufferGeometry` takes raw vertex arrays -- build any surface a few lines of numpy can produce. This example
triangulates a ripple surface, computes one color per vertex from its height, and turns on `vertexColors` on the
material. No index buffer is needed: each grid cell contributes its own 6 vertices (2 triangles), so the position
and color arrays line up one-to-one.

```{.python file="examples/03_parametric_surface.py"}
import numpy as np
import pythreejs as p3
from shiny.express import input, ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)
ui.input_slider("freq", "Ripple frequency", 1, 6, 2, step=0.5)


def surface_geometry(freq: float, n: int = 60) -> p3.BufferGeometry:
    x, y = np.meshgrid(np.linspace(-3, 3, n), np.linspace(-3, 3, n))
    r = np.sqrt(x**2 + y**2)
    z = np.sin(freq * r) / (1 + r)
    zmin, zmax = z.min(), z.max()

    # One triangle pair (6 vertices) per grid cell -- a non-indexed
    # BufferGeometry, so there's no separate index buffer to build
    verts, colors = [], []
    for i in range(n - 1):
        for j in range(n - 1):
            for ii, jj in [(i, j), (i + 1, j), (i, j + 1), (i + 1, j), (i + 1, j + 1), (i, j + 1)]:
                verts.append([x[ii, jj], y[ii, jj], z[ii, jj]])
                t = (z[ii, jj] - zmin) / (zmax - zmin)
                colors.append([0.15 + 0.7 * t, 0.25 + 0.3 * (1 - t), 0.85 - 0.6 * t])

    geometry = p3.BufferGeometry(
        attributes={
            "position": p3.BufferAttribute(np.array(verts, dtype=np.float32)),
            "color": p3.BufferAttribute(np.array(colors, dtype=np.float32)),
        }
    )
    geometry.exec_three_obj_method("computeVertexNormals")
    return geometry


with ui.card(full_screen=True):

    @render_pythreejs
    def scene():
        mesh = p3.Mesh(
            surface_geometry(input.freq()),
            p3.MeshStandardMaterial(vertexColors="VertexColors", side="DoubleSide"),
        )
        sc = p3.Scene(background="#101014", children=[mesh, p3.AmbientLight(intensity=0.8)])
        camera = p3.PerspectiveCamera(position=[4, 4, 4], up=[0, 0, 1])
        controls = p3.OrbitControls(controlling=camera)
        return p3.Renderer(scene=sc, camera=camera, controls=[controls])
```

![A rippled parametric surface shaded red at its peak and blue in its troughs, with a ripple-frequency slider above it](img/03_parametric_surface.webp)

pythreejs also has a `ParametricGeometry`, but its surface function is a **JavaScript** source string evaluated
in the browser, not a Python callable -- for anything numpy can compute, `BufferGeometry` is the straightforward
path. `SurfaceGeometry`/`SurfaceGrid` (a height field with a `z` trait) are a lighter-weight option when your
surface is a regular grid of heights and you don't need per-vertex colors.

## Reacting to interaction

pythreejs has no `clicked()` accessor, but its `Picker` control raycasts against whatever mesh you attach it to
and syncs the hit back to Python -- read it with `reactive_read(picker, ...)`, not `scene.read(...)`: a `Picker`
is a child widget in the `Renderer`'s `controls` list, not the `Renderer` itself.

### Click reads the hit point

```{.python file="examples/05_picker_reactive_read.py"}
import pythreejs as p3
from shiny.express import render, ui
from shinywidgets import reactive_read, render_pythreejs

ui.page_opts(fillable=True)

mesh = p3.Mesh(p3.TorusKnotGeometry(0.6, 0.2, 128, 16), p3.MeshStandardMaterial(color="#2ca02c"))
# `Picker.object` resolves to the live Mesh widget it hit, since the mesh was
# built in Python (unlike a light's auto-created target/shadow, which only
# exist in the browser -- see Gotchas)
picker = p3.Picker(controlling=mesh, event="click")

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):
        ui.card_header("Click the shape")

        @render_pythreejs
        def scene():
            sc = p3.Scene(background="#101014", children=[mesh, p3.AmbientLight(intensity=0.9)])
            camera = p3.PerspectiveCamera(position=[0, 0, 3.5], fov=50)
            controls = p3.OrbitControls(controlling=camera)
            return p3.Renderer(scene=sc, camera=camera, controls=[controls, picker])

    with ui.card():
        ui.card_header("Pick detail")

        @render.code
        def pick_detail():
            # pythreejs has no "clicked" accessor; reactive_read() on the
            # Picker's traits is the way to read interaction here. `distance`
            # is None until the first click (and again whenever the last
            # raycast misses, e.g. right after an orbit moves the shape away
            # from the cursor) -- use it as the readiness sentinel.
            distance = reactive_read(picker, "distance")
            if distance is None:
                return "click the shape"
            point = picker.point
            return f"distance: {distance:.3f}\npoint: ({point[0]:.2f}, {point[1]:.2f}, {point[2]:.2f})"
```

![Waiting for a click](img/05_picker_before.webp){fig-alt="A green torus knot on a dark canvas beside an empty Pick detail panel, before any click on the shape"} ![Hit point and distance shown](img/05_picker_after.webp){fig-alt="The same green torus knot after a click, with the Pick detail panel showing the hit distance, 3.266, and the hit point's coordinates"}

`Picker.picked` stays empty regardless of clicks; use `distance` as the "has anything been clicked" sentinel, and
`point`/`object` for the hit location and the mesh that was hit. Because the mesh is a Python-built widget (not
browser-created), `picker.object` resolves to the exact live `Mesh` instance you constructed -- useful for
identifying *which* shape was clicked when one `Picker` covers several meshes.

A `Picker`'s raycast re-fires on scene changes too (an orbit, a material swap), not just clicks -- if the cursor
has drifted off the mesh since the last click, `distance` resets to `None`. Treat it as "where the last raycast
landed," not a persistent "last clicked" flag.

### Click history

A single `Picker` can cover a whole `Scene` -- `picker.object` tells you which mesh it hit on each click. Storing
hits in a `reactive.value` (rather than reading the `Picker` directly from the table's render function) keeps the
table's dependency on settled state, not on the same event the recording effect is reacting to.

```{.python file="examples/08_link_click_history.py"}
import pandas as pd
import pythreejs as p3
from shiny import reactive
from shiny.express import render, ui
from shinywidgets import reactive_read, render_pythreejs

ui.page_opts(fillable=True)

box = p3.Mesh(p3.BoxGeometry(1, 1, 1), p3.MeshStandardMaterial(color="#d62728"))
box.position = (-1.2, 0, 0)
sphere = p3.Mesh(p3.SphereGeometry(0.6, 32, 16), p3.MeshStandardMaterial(color="#1f77b4"))
sphere.position = (1.2, 0, 0)
names = {id(box): "box", id(sphere): "sphere"}

scene_group = p3.Scene(background="#101014", children=[box, sphere, p3.AmbientLight(intensity=0.9)])
picker = p3.Picker(controlling=scene_group, event="click")
rows = reactive.value(pd.DataFrame(columns=["object", "x", "y", "z"]))

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):
        ui.card_header("Click either shape")

        @render_pythreejs
        def scene():
            camera = p3.PerspectiveCamera(position=[0, 0, 5], fov=50)
            controls = p3.OrbitControls(controlling=camera)
            return p3.Renderer(scene=scene_group, camera=camera, controls=[controls, picker])

    with ui.card():
        ui.card_header("Click history")

        @render.data_frame
        def history():
            return render.DataGrid(rows.get())


# Appends to `rows` whenever the Picker reports a new hit; `history()` above
# depends on `rows` (a reactive.value), not on the Picker directly, so the
# table always sees a settled list rather than racing the effect that builds it
@reactive.effect
def _record_pick():
    distance = reactive_read(picker, "distance")
    if distance is None:
        return
    point, obj = picker.point, picker.object
    row = {"object": names.get(id(obj), "?"), "x": round(point[0], 2), "y": round(point[1], 2), "z": round(point[2], 2)}
    with reactive.isolate():
        rows.set(pd.concat([rows.get(), pd.DataFrame([row])], ignore_index=True))
```

![Two picks recorded in the table](img/08_click_history.webp)

## Updating in place

Reading `scene.widget` gives you the live `Renderer`, and any trait on any object reachable from it can be
written directly -- the browser updates in place, with no re-render, no re-sent JS bundle, and the user's
camera/orbit position untouched. This is the normal way to restyle or animate a pythreejs scene; only reach for a
full re-render when the scene's *structure* changes (a different number of meshes, a swapped geometry type).

Material properties are the simplest case:

```{.python file="examples/06_inplace_material.py"}
import pythreejs as p3
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)

with ui.layout_sidebar():
    with ui.sidebar():
        ui.input_select("color", "Color", ["#d62728", "#1f77b4", "#2ca02c", "#ff7f0e"])
        ui.input_slider("metalness", "Metalness", 0.0, 1.0, 0.2)
        ui.input_slider("roughness", "Roughness", 0.0, 1.0, 0.6)

    with ui.card(full_screen=True):

        @render_pythreejs
        def scene():
            mesh = p3.Mesh(p3.SphereGeometry(0.9, 48, 32), p3.MeshStandardMaterial())
            sc = p3.Scene(background="#101014", children=[mesh, p3.AmbientLight(intensity=0.9)])
            camera = p3.PerspectiveCamera(position=[0, 0, 3])
            controls = p3.OrbitControls(controlling=camera)
            return p3.Renderer(scene=sc, camera=camera, controls=[controls])

        # Material restyling, assigned straight onto the live widget: no
        # re-render, so the orbit/zoom the user left the camera at is kept.
        # reactive.isolate() reads .widget without tying this effect to the
        # render function above (which doesn't depend on these inputs anyway,
        # but isolating is the safe habit once a render function might).
        @reactive.effect
        def _():
            color = input.color()
            metalness = input.metalness()
            roughness = input.roughness()
            with reactive.isolate():
                material = scene.widget.scene.children[0].material
            material.color = color
            material.metalness = metalness
            material.roughness = roughness
```

![Red, default metalness](img/06_material_before.webp){fig-alt="A red sphere with its Metalness slider at a low default value and Roughness unchanged"} ![Green, metalness raised](img/06_material_after.webp){fig-alt="The same sphere recolored green with its Metalness slider raised, restyled in place without rebuilding the mesh"}

Geometry *data* can be updated in place too, not just re-sent: reassigning an existing `BufferAttribute`'s
`array` updates the mesh without rebuilding the `BufferGeometry` or losing the camera's position -- useful for a
live-updating surface (a streaming simulation, a per-frame deformation) where only the vertex positions change,
not the triangulation.

```{.python file="examples/12_inplace_geometry.py"}
import numpy as np
import pythreejs as p3
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)
ui.input_action_button("bump", "Randomize amplitude")

N = 30
x, y = np.meshgrid(np.linspace(-3, 3, N), np.linspace(-3, 3, N))


def positions(amplitude: float) -> np.ndarray:
    r = np.sqrt(x**2 + y**2)
    z = amplitude * np.sin(r) / (1 + r)
    verts = []
    for i in range(N - 1):
        for j in range(N - 1):
            for ii, jj in [(i, j), (i + 1, j), (i, j + 1), (i + 1, j), (i + 1, j + 1), (i, j + 1)]:
                verts.append([x[ii, jj], y[ii, jj], z[ii, jj]])
    return np.array(verts, dtype=np.float32)


position_attr = p3.BufferAttribute(positions(1.0))

with ui.card(full_screen=True):

    @render_pythreejs
    def scene():
        geometry = p3.BufferGeometry(attributes={"position": position_attr})
        mesh = p3.Mesh(geometry, p3.MeshStandardMaterial(color="#2ca02c", side="DoubleSide"))
        sc = p3.Scene(background="#101014", children=[mesh, p3.AmbientLight(intensity=0.9)])
        camera = p3.PerspectiveCamera(position=[4, 4, 4], up=[0, 0, 1])
        controls = p3.OrbitControls(controlling=camera)
        return p3.Renderer(scene=sc, camera=camera, controls=[controls])


# Reassigning the existing BufferAttribute's array updates the mesh in place:
# no re-render, so the orbit position above is preserved
@reactive.effect
@reactive.event(input.bump)
def _():
    position_attr.array = positions(np.random.uniform(0.3, 2.5))
```

![Initial ripple amplitude](img/12_geometry_before.webp){fig-alt="A green ripple-shaped mesh at its initial amplitude, with a Randomize amplitude button above it"} ![New, randomized amplitude](img/12_geometry_after.webp){fig-alt="The same mesh reshaped to a new randomized amplitude after clicking Randomize amplitude, its vertex positions updated in place"}

Because the scene graph is just widgets, a `@reactive.effect` with `reactive.invalidate_later()` can drive a
smooth animation the same way -- no custom JavaScript, no `requestAnimationFrame` loop to manage yourself. Animate
`mesh.quaternion`, not `mesh.rotation`:

```{.python file="examples/07_inplace_animation.py"}
import math

import pythreejs as p3
from shiny import reactive
from shiny.express import ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)


def quat_mul(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, float, float, float]:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


with ui.card(full_screen=True):

    @render_pythreejs
    def scene():
        mesh = p3.Mesh(
            p3.TorusKnotGeometry(0.6, 0.2, 128, 16), p3.MeshStandardMaterial(color="#ff7f0e")
        )
        sc = p3.Scene(background="#101014", children=[mesh, p3.AmbientLight(intensity=0.9)])
        camera = p3.PerspectiveCamera(position=[0, 0, 3.5])
        controls = p3.OrbitControls(controlling=camera)
        return p3.Renderer(scene=sc, camera=camera, controls=[controls])

    # pythreejs's `rotation` (Euler) trait doesn't render (an upstream bug --
    # see Gotchas); animate the `quaternion` instead.
    # OrbitControls(autoRotate=True) is also inert upstream, so a Python timer
    # is the only way to get a continuous spin.
    @reactive.effect
    def _():
        reactive.invalidate_later(1 / 30)
        with reactive.isolate():
            mesh = scene.widget.scene.children[0]
        dq = (0.0, math.sin(0.01), 0.0, math.cos(0.01))
        mesh.quaternion = quat_mul(dq, mesh.quaternion)
```

![Torus knot facing the camera](img/07_animation_t0.webp){fig-alt="An orange torus knot on a dark canvas, facing the camera at the start of its timer-driven rotation"} ![Torus knot rotated to its side](img/07_animation_t1.webp){fig-alt="The same orange torus knot a moment later, rotated onto its side by the reactive effect"}

### Click highlights a point

A `Picker` reading into Python and an in-place update writing back out can target the same scene: clicking a
mesh drops a marker at the exact hit point, a 3D analog of "table row selection highlights a point in a plot."

```{.python file="examples/10_link_picked_marker.py"}
import pythreejs as p3
from shiny import reactive
from shiny.express import ui
from shinywidgets import reactive_read, render_pythreejs

ui.page_opts(fillable=True)

terrain = p3.Mesh(p3.SphereGeometry(1.2, 48, 32), p3.MeshStandardMaterial(color="#1f77b4", roughness=0.6))
marker = p3.Mesh(p3.SphereGeometry(0.06, 16, 16), p3.MeshBasicMaterial(color="#ffdd00"))
marker.visible = False
picker = p3.Picker(controlling=terrain, event="click")

with ui.card(full_screen=True):
    ui.card_header("Click the sphere to drop a marker")

    @render_pythreejs
    def scene():
        sc = p3.Scene(background="#101014", children=[terrain, marker, p3.AmbientLight(intensity=0.9)])
        camera = p3.PerspectiveCamera(position=[0, 0, 4], fov=50)
        controls = p3.OrbitControls(controlling=camera)
        return p3.Renderer(scene=sc, camera=camera, controls=[controls, picker])


# The Picker (an input into Python) and the marker (an in-place update back
# into the same scene) are two independent widgets -- this is the 3D
# equivalent of "table row selection highlights a point in a plot"
@reactive.effect
def _place_marker():
    distance = reactive_read(picker, "distance")
    if distance is None:
        return
    point = picker.point
    marker.position = point
    marker.visible = True
```

![No marker yet](img/10_marker_before.webp){fig-alt="A plain blue sphere mesh with no marker dropped on it yet, before any click has landed a hit point"} ![Marker dropped at clicked point](img/10_marker_after.webp){fig-alt="The same blue sphere after a click, with a marker placed at the clicked point on its surface"}

## Accessor reference

| Accessor | Returns | Before any interaction | Across a re-render | Default rate policy |
|---|---|---|---|---|
| `camera()` | the live `pythreejs.Camera` (usually a `PerspectiveCamera`) | seeded value: the camera as constructed in Python (pythreejs doesn't sync it at mount, so this never returns `None`) | re-seeded to the new scene's camera | not rate-limited |

`camera()` fires on `position`, `quaternion`, or `zoom` changes -- once per `OrbitControls` drag, on mouse-up.
Call it before any orbit and it reports the Python-constructed camera's starting pose, not an empty value; after a re-render it re-seeds to the *new* scene's camera the same way, since the camera is
inherent widget state, not a one-off interaction to preserve. The object it returns is the same mutable `Camera`
instance across reads -- copy out the fields you want to keep, don't hold onto the object itself across a session.
(`scene.read("camera")` is *not* a substitute: it returns the raw synced value, not the live `Camera` object
`camera()` gives you -- use the named method.)

### `camera()`

```{.python file="examples/04_camera_accessor.py"}
import pythreejs as p3
from shiny.express import render, ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):
        ui.card_header("Drag to orbit")

        @render_pythreejs
        def scene():
            cube = p3.Mesh(p3.BoxGeometry(1, 1, 1), p3.MeshStandardMaterial(color="#1f77b4"))
            sc = p3.Scene(background="#101014", children=[cube, p3.AmbientLight(intensity=0.9)])
            camera = p3.PerspectiveCamera(position=[0, 0, 3.5], fov=50)
            controls = p3.OrbitControls(controlling=camera)
            return p3.Renderer(scene=sc, camera=camera, controls=[controls])

    with ui.card():
        ui.card_header("scene.camera()")

        @render.code
        def camera_state():
            # Re-runs every time the user finishes an orbit drag. Before the
            # first orbit this reports the camera as constructed in Python
            # (pythreejs doesn't sync it at mount).
            cam = scene.camera()
            pos = ", ".join(f"{v:.2f}" for v in cam.position)
            quat = ", ".join(f"{v:.2f}" for v in cam.quaternion)
            return f"position: ({pos})\nquaternion: ({quat})\nzoom: {cam.zoom:.2f}"
```

![Initial camera pose](img/04_camera_before.webp){fig-alt="A blue cube beside a readout panel showing scene.camera()'s starting position, quaternion, and zoom before any orbiting"} ![Orbited to a new pose](img/04_camera_after.webp){fig-alt="The same blue cube after orbiting, with the readout panel showing the camera's new position, quaternion, and zoom"}

### Save and restore a viewpoint

`camera()` makes "return to this exact view" a few lines: snapshot `position`/`quaternion`/`zoom` on demand, then
write them back onto the live camera later. Because the restore is an in-place assignment, `OrbitControls` keeps
working from the restored pose immediately.

```{.python file="examples/09_link_viewpoint_bookmarks.py"}
import pythreejs as p3
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):
        ui.card_header("Orbit, then save a viewpoint")

        @render_pythreejs
        def scene():
            cube = p3.Mesh(p3.BoxGeometry(1, 1, 1), p3.MeshStandardMaterial(color="#9467bd"))
            sc = p3.Scene(background="#101014", children=[cube, p3.AmbientLight(intensity=0.9)])
            camera = p3.PerspectiveCamera(position=[0, 0, 3.5], fov=50)
            controls = p3.OrbitControls(controlling=camera)
            return p3.Renderer(scene=sc, camera=camera, controls=[controls])

    with ui.card():
        ui.input_action_button("save", "Save viewpoint")
        ui.input_action_button("restore", "Restore viewpoint")

        @render.code
        def saved_txt():
            snap = saved.get()
            if snap is None:
                return "no saved viewpoint yet"
            pos, _quat, _zoom = snap
            return f"saved position: ({pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f})"


saved = reactive.value(None)


@reactive.effect
@reactive.event(input.save)
def _save():
    # camera() returns the live Camera; snapshot the pieces we want to
    # restore later rather than keeping the object itself
    cam = scene.camera()
    saved.set((tuple(cam.position), tuple(cam.quaternion), cam.zoom))


@reactive.effect
@reactive.event(input.restore)
def _restore():
    snap = saved.get()
    if snap is None:
        return
    pos, quat, zoom = snap
    with reactive.isolate():
        camera = scene.widget.camera
    # In-place assignment, not a re-render: OrbitControls keeps working from
    # the restored pose
    camera.position = pos
    camera.quaternion = quat
    camera.zoom = zoom
```

![Viewpoint just saved](img/09_bookmarks_saved.webp){fig-alt="A purple cube viewed from an orbited angle, beside Save/Restore viewpoint buttons and a readout showing the just-saved camera position"} ![Orbited away from the saved viewpoint](img/09_bookmarks_moved.webp){fig-alt="The same purple cube orbited away from the saved viewpoint to a different angle"} ![Restored to the saved viewpoint](img/09_bookmarks_restored.webp){fig-alt="The same purple cube back at the saved viewpoint after clicking Restore viewpoint"}

## Tuning accessors

### Rate limiting

`camera()` has no default rate policy because it doesn't need one: `OrbitControls` only syncs `position`/
`quaternion`/`zoom` back to Python once per drag, on mouse-up, not continuously while dragging. A `Picker`'s
`distance`/`point` likewise only change on discrete events (clicks, or a scene update), not a continuous stream.
Neither case produces the rapid-fire updates that `rate_policy`/`rate_delay` exist to smooth out; pass them to
`@render_pythreejs` only if you add your own continuous `reactive_read()` source (e.g., polling a mesh's
`position` during a drag-to-move interaction you build yourself).

## Large data

pythreejs has no large-data mode of its own: every `Mesh`, `Geometry`, and `Material` is a separate synced
ipywidget, so a scene's cost scales with object *count*, not point count the way a single k3d or ipyvolume
figure's does. A handful of meshes with thousands of vertices each is no problem (every example in this guide is
that shape); thousands of *individual* objects gets expensive fast, because each one pays its own widget
overhead. For a point cloud, volume, or isosurface at real scale, reach for
[k3d](../k3d/index.md#large-data) or [ipyvolume](../ipyvolume/index.md#large-data) instead -- both build on
pythreejs's own three.js renderer underneath, so `camera()` still works the same way.

## Layout and sizing

By default, `@render_pythreejs` fills its container: the canvas and `camera.aspect` both track the output's size,
including on `full_screen` enter/exit and window resizes (every quick start above relies on this, inside a
`full_screen` card). A pythreejs `Renderer` defaults to a 200x200 pixel canvas, and shinywidgets can't tell that
apart from an explicit `Renderer(width=200, height=200)` -- so the untouched default is treated as "fill," and
any *other* explicit size is treated as a request to opt out of filling:

```{.python file="examples/11_fixed_size.py"}
import pythreejs as p3
from shiny.express import ui
from shinywidgets import render_pythreejs

ui.page_opts(fillable=True)

with ui.card(height="450px"):

    @render_pythreejs
    def scene():
        cube = p3.Mesh(p3.BoxGeometry(1, 1, 1), p3.MeshStandardMaterial(color="#ff7f0e"))
        sc = p3.Scene(background="#101014", children=[cube, p3.AmbientLight(intensity=0.9)])
        camera = p3.PerspectiveCamera(position=[0, 0, 3.5], aspect=1)
        controls = p3.OrbitControls(controlling=camera)
        # An explicit width/height opts out of fill: the canvas keeps this
        # pixel size regardless of the surrounding card
        return p3.Renderer(scene=sc, camera=camera, controls=[controls], width=300, height=300)
```

![A small orange shape rendered in a fixed 300-by-300-pixel canvas that keeps its size regardless of the surrounding card](img/11_fixed_size.webp)

A `output_widget(..., height="250px")` with no explicit `Renderer` size also opts out, sizing the canvas to that
height instead of the 200px default. `OrthographicCamera` fills the canvas the same way, but fill only manages
`aspect` on cameras that have it -- an `OrthographicCamera`'s `left`/`right`/`top`/`bottom` frustum stays fixed,
so a non-square container stretches the image (set the frustum to the container's aspect yourself if that
matters).

## Gotchas

- A `DirectionalLight` left without an explicit `target`/`shadow` logs a console error on every re-render. Always
  construct both explicitly, as this guide's examples do.
- Animating `mesh.rotation` doesn't render and raises a `TraitError`; `OrbitControls(autoRotate=True)` doesn't
  work either. Animate `mesh.quaternion` instead, driven by a `@reactive.effect` with
  `reactive.invalidate_later()`.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use pythreejs:

::: {#gallery-apps}
:::

## Learn more

- [pythreejs documentation](https://pythreejs.readthedocs.io)
- [pythreejs examples](https://github.com/jupyter-widgets/pythreejs/tree/master/examples) (Jupyter notebooks; the API mirrors three.js closely)
- [three.js documentation](https://threejs.org/docs/) for the underlying scene graph concepts
- [k3d](../k3d/index.md) for a higher-level scientific 3D API that shares this guide's `camera()` accessor
- [ipyvolume](../ipyvolume/index.md) for point clouds and volumes, also sharing `camera()`
- [pyvista](../pyvista/index.md) for ready-made scientific mesh/volume visualization
