---
title: Rerun
pagetitle: "Rerun in Shiny for Python"
decorator: render_rerun
extra: shinywidgets[rerun]
category: Scientific
upstream: https://rerun.io/docs
hero: img/gallery_showcase_robot_patrol_selected.webp
tagline: Stream multimodal, time-indexed data (3D scenes, images, plots, text logs) from Python into a scrubbable viewer, live, inside a Shiny app.
accessors: [selected]
description: "Stream multimodal, time-indexed data (3D scenes, images, plots, text logs) from Python into a scrubbable viewer, live, inside a Shiny app."
image: "img/gallery_showcase_robot_patrol_selected.webp"
---

[Rerun](https://rerun.io) visualizes multimodal, time-indexed data -- 3D scenes, images, plots, text logs --
logged from Python under entity paths and scrubbed along a shared timeline. `@render_rerun` keeps each Shiny
session's data separate by building its own recording, and its `selected()` accessor reports what the user
clicked in the viewer, reactively.

![A 3D patrol-route viewer paused with the robot entity selected, showing its recent positions and telemetry in linked panels](img/gallery_showcase_robot_patrol_selected.webp)

*A streaming patrol route, paused with an obstacle selected. [See the showcase](gallery/showcase_robot_patrol.py).*

## Installation

```sh
pip install 'shinywidgets[rerun]'
```

This installs `rerun-sdk[notebook]` (rerun-sdk plus the `rerun-notebook` anywidget).

The viewer's JavaScript/Wasm bundle loads from rerun's CDN by default. Set the `RERUN_NOTEBOOK_ASSET`
environment variable to `serve-local` (serves it from the Shiny process over a loopback thread server -- local
development only, since the browser must reach the same host) or `inline` (embeds it in the comm-open message;
works for remote deployments too) to avoid the CDN. Every example below sets `serve-local` for that reason.

## Quick start

A recording built from a looping path, a moving point, and a scalar series. The recording is created *inside*
the render function (one per session), and the viewer is left at its default size, which shinywidgets expands
to fill the card:

```{.python file="examples/01_quickstart.py"}
from __future__ import annotations

import os

# Serve the viewer's JS/Wasm bundle from the Shiny process instead of rerun's
# CDN (see "Installation" in the guide for why). Shiny Express auto-displays
# any top-level expression's value, so this is an `if`, not `.setdefault()`
# (whose return value would otherwise render as page text).
if "RERUN_NOTEBOOK_ASSET" not in os.environ:
    os.environ["RERUN_NOTEBOOK_ASSET"] = "serve-local"

import numpy as np
import rerun as rr
from rerun.notebook import Viewer
from shiny.express import ui

from shinywidgets import render_rerun

ui.page_opts(title="rerun quickstart", fillable=True)

with ui.card(full_screen=True):

    @render_rerun
    def viewer():
        # Create the recording inside the render function so each session
        # gets its own -- never the global rr.init()/rr.log() pattern, which
        # would mix every session's data into one recording.
        rec = rr.RecordingStream(application_id="quickstart")

        rng = np.random.default_rng(0)
        t = np.linspace(0, 4 * np.pi, 120)
        path = np.column_stack([np.cos(t) * t, np.sin(t) * t, t * 0.1])
        rec.log("world/path", rr.LineStrips3D([path]), static=True)

        for i in range(0, len(path), 4):
            rec.set_time("step", sequence=i)
            rec.log("world/robot", rr.Points3D([path[i]], radii=0.3, colors=[(239, 71, 111)]))
            rec.log("robot/speed", rr.Scalars(1.0 + 0.4 * np.sin(i / 8) + rng.normal(0, 0.05)))

        return Viewer(width="auto", height="auto", recording=rec)
```

![A 3D spiral path with the robot's current position, next to a scrolling speed timeseries plot, auto-laid out from logged data](img/01_quickstart.webp)

Rerun auto-picks a layout from what you logged -- here, a 3D view next to a timeseries plot, with no blueprint
specified at all. `rec.set_time("step", sequence=i)` stamps each subsequent `log()` call on a timeline named
`step`, which the viewer's bottom panel turns into a scrubber.

A plain `@render_widget` also renders a `rerun.notebook.Viewer` -- use `@render_rerun` for the typed `.selected()`
accessor and a narrower `ImportError` message when the extra isn't installed.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_robot_patrol_selected.webp) A streaming patrol route, paused and inspected](gallery/showcase_robot_patrol.py)
[![](img/02_multimodal_scene.webp) A 3D scene, camera feed, and telemetry on one timeline](examples/02_multimodal_scene.py)
[![](img/08_selection_to_plotly_after.webp) Selection highlights a linked plot](examples/08_selection_to_plotly.py)
[![](img/05_selection_after.webp) Click an entity, read it back in Python](examples/05_selection.py)
[![](img/04_streaming_after.webp) The robot keeps moving after the viewer opens](examples/04_streaming.py)
[![](img/07_slider_scrub_after.webp) A Shiny slider scrubs the timeline](examples/07_slider_scrub.py)
[![](img/03_blueprint_layout.webp) A blueprint lays out views deliberately](examples/03_blueprint_layout.py)
[![](img/06_replay_after.webp) Log more data without rebuilding the viewer](examples/06_update_in_place.py)
[![](img/gallery_template_live_tracker_after.webp) A starting template for your own live tracker](gallery/template_live_tracker.py)
:::

## Reacting to interaction

Every `@render_rerun` output has one accessor, `viewer.selected()`, that reports what the user clicked in the
viewer -- an entity, a view, or a container. Call it from any reactive context, the same way you'd call
`input.my_slider()`.

### Click an entity for detail

The viewer reports *which* entity, view, or container is selected -- not what was logged there. Keep your own
history (keyed by entity path) if you want a detail panel showing the data behind the click:

```{.python file="examples/05_selection.py"}
@render_rerun
def viewer():
    rec = rr.RecordingStream(application_id="selection_demo")
    t = np.linspace(0, 4 * np.pi, N_STEPS)
    r = 1.5 + 0.12 * t
    path = np.column_stack([r * np.cos(t), r * np.sin(t), np.zeros(N_STEPS)])

    HISTORY["world/robot"] = []
    for i, p in enumerate(path):
        rec.set_time("step", sequence=i)
        rec.log("world/robot", rr.Points3D([p], radii=0.3, colors=[(239, 71, 111)]))
        HISTORY["world/robot"].append((i, *p))

    rec.log(
        "world/obstacles",
        rr.Boxes3D(centers=OBSTACLES, half_sizes=[(0.4, 0.4, 0.6)] * 2, colors=[(17, 138, 178)]),
        static=True,
    )
    HISTORY["world/obstacles"] = [
        (i, *center) for i, center in enumerate(OBSTACLES)
    ]

    return Viewer(width="auto", height="auto", recording=rec)
```

The detail card looks the clicked entity path up in that history
([`examples/05_selection.py`](examples/05_selection.py)):

```{.python file="examples/05_selection.py"}
@render.ui
def detail():
    evt = viewer.selected()
    if evt is None:
        return ui.p("(nothing selected yet -- click an entity in the 3D view or the stream tree)")
    if not evt.items:
        return ui.p("Nothing selected -- click an entity in the 3D view or the stream tree.")

    item = evt.items[0]
    if not isinstance(item, EntitySelectionItem):
        return ui.p(f"Selected a {type(item).__name__}, not an entity.")

    rows = HISTORY.get(item.entity_path, [])
    return ui.TagList(
        ui.h5(item.entity_path),
        ui.p(f"{len(rows)} logged value(s)"),
        ui.tags.table(
            ui.tags.thead(ui.tags.tr(ui.tags.th("#"), ui.tags.th("x"), ui.tags.th("y"), ui.tags.th("z"))),
            ui.tags.tbody(
                *[
                    ui.tags.tr(
                        ui.tags.td(str(i)),
                        ui.tags.td(f"{x:.2f}"),
                        ui.tags.td(f"{y:.2f}"),
                        ui.tags.td(f"{z:.2f}"),
                    )
                    for i, x, y, z in (rows[:3] + rows[-3:] if len(rows) > 6 else rows)
                ]
            ),
            class_="table table-sm",
        ),
    )
```

![Nothing selected yet](img/05_selection_before.webp){fig-alt="The 3D scene with no entity selected yet, so the detail panel prompts to click an entity in the view or stream tree"}
![world/robot selected](img/05_selection_after.webp){fig-alt="After selecting the world/robot entity, the detail panel lists 40 logged x, y, z positions for it"}

`selected()` returns `None` until the user selects something for the first time; after that it holds every
later selection event. A re-render keeps the previous selection instead of resetting it, and clicking the same
thing twice doesn't re-fire.

## Updating in place

`.widget` (what `render_rerun` exposes on the decorated function) is the low-level viewer; `update_panels()` and
`set_time_ctrl()` live on the high-level `rerun.notebook.Viewer` wrapper instead, so keep a reference to the
wrapper (and the `RecordingStream`) from inside the render function to call them later.

### Logging more data while streaming

Logging more data to an already-open recording streams straight to the viewer, with no re-render:

```{.python file="examples/04_streaming.py"}
# Holds the session's RecordingStream so the periodic effect below can log
# to the same recording the viewer is attached to (the render function
# itself runs once; new data streams in without a re-render).
recording_box: list[rr.RecordingStream] = []

@render_rerun
def viewer():
    rec = rr.RecordingStream(application_id="streaming")
    recording_box[:] = [rec]
    rec.log("world/path", rr.LineStrips3D([PATH]), static=True)
    return Viewer(width="auto", height="auto", recording=rec)

# A plain Python counter, not a reactive.Value: an effect that both reads
# and writes the same reactive.Value re-invalidates itself every tick,
# which can stall the session badly enough that no output ever flushes
# (see "Gotchas"). This effect depends on nothing
# reactive besides the timer, so a closure variable is simpler anyway.
step = [0]

@reactive.effect
def _stream() -> None:
    reactive.invalidate_later(0.1)
    if not recording_box:
        return
    rec = recording_box[0]
    i = step[0] % len(PATH)
    rec.set_time("step", sequence=step[0])
    rec.log("world/robot", rr.Points3D([PATH[i]], radii=0.3, colors=[(239, 71, 111)]))
    rec.log("robot/battery", rr.Scalars(100 - (step[0] % 200) * 0.5))
    step[0] += 1
```

Right after mount (just the path, battery full) and some time later (robot further along, battery drained,
more points logged, all in the same viewer instance):

![Just started: path only](img/04_streaming_before.webp){fig-alt="A Rerun viewer shortly after mounting, with a robot at the end of a short spiral path in a 3D view beside a robot/battery chart that has only just begun to fall"}
![Robot progressed, battery drained](img/04_streaming_after.webp){fig-alt="The same Rerun viewer later on, with the robot further along its path, more points logged, and the battery chart dropped much lower"}

### Buttons that update the viewer

```{.python file="examples/06_update_in_place.py"}
# `.widget` (what render_rerun exposes) is the low-level viewer; the
# high-level rerun.notebook.Viewer wrapper's update_panels() and
# set_time_ctrl() aren't on it. Keep the wrapper itself (and the
# RecordingStream) to call them later without re-rendering.
wrapper_box: list[Viewer] = []
recording_box: list[rr.RecordingStream] = []

@render_rerun
def viewer():
    rec = rr.RecordingStream(application_id="update_in_place")
    recording_box[:] = [rec]
    path = make_path()
    rec.log("world/path", rr.LineStrips3D([path]), static=True)
    for i, p in enumerate(path):
        rec.set_time("step", sequence=i)
        rec.log("world/robot", rr.Points3D([p], radii=0.3, colors=[(239, 71, 111)]))
    v = Viewer(width="auto", height="auto", recording=rec)
    wrapper_box[:] = [v]
    return v
```

The three buttons drive three effects -- append to the live recording, toggle a panel, rewind and play
([`examples/06_update_in_place.py`](examples/06_update_in_place.py)):

```{.python file="examples/06_update_in_place.py"}
extra_logged = [0]


@reactive.effect
@reactive.event(input.log_more)
def _log_more() -> None:
    # Appends to the live recording -- no re-render, so the viewer's camera
    # angle and selection are untouched.
    if not recording_box:
        return
    extra_logged[0] += 1
    rec = recording_box[0]
    rec.set_time("step", sequence=N_STEPS + extra_logged[0])
    rng = np.random.default_rng(extra_logged[0])
    point = rng.uniform(-4, 4, size=3) * [1, 1, 0]
    rec.log("world/detections", rr.Points3D([point], radii=0.25, colors=[(6, 214, 160)]))


panel_state = ["expanded"]


@reactive.effect
@reactive.event(input.toggle_panel)
def _toggle_panel() -> None:
    if not wrapper_box:
        return
    panel_state[0] = "collapsed" if panel_state[0] == "expanded" else "expanded"
    wrapper_box[0].update_panels(blueprint=panel_state[0])


@reactive.effect
@reactive.event(input.replay)
def _replay() -> None:
    if wrapper_box:
        wrapper_box[0].set_time_ctrl(sequence=0, play=True)
```

Logging a new detection point leaves the existing scene and camera angle untouched:

![Original scene](img/06_log_more_before.webp){fig-alt="The viewer showing the robot's path and current position, before clicking Log a new detection"}
![New detection point logged](img/06_log_more_after.webp){fig-alt="The same viewer after clicking Log a new detection, with a new detection point added to the scene and the existing path and camera angle unchanged"}

`update_panels()` toggles a panel's visibility from Python without touching the recording at all:

![Blueprint panel expanded](img/06_toggle_panel_before.webp){fig-alt="The viewer's blueprint-panel toolbar icon shown active, before clicking Toggle blueprint panel in the Controls sidebar"}
![Blueprint panel collapsed](img/06_toggle_panel_after.webp){fig-alt="The same viewer after clicking Toggle blueprint panel: the toolbar icon now shows inactive and the button is highlighted"}

`set_time_ctrl(sequence=0, play=True)` rewinds to the start and starts playback:

![Playback restarted from step 0](img/06_replay_after.webp)

### A slider scrubs the timeline

`Viewer.set_time_ctrl()` accepts a `sequence` (or `duration`/`timestamp`) directly, so any Shiny input can drive
what point in time the viewer shows:

```{.python file="examples/07_slider_scrub.py"}
ui.input_slider("step", "Step", min=0, max=N_STEPS - 1, value=0)
```

The effect that applies it is kept outside the render function so dragging the slider never rebuilds the
viewer ([`examples/07_slider_scrub.py`](examples/07_slider_scrub.py)):

```{.python file="examples/07_slider_scrub.py"}
@reactive.effect
def _scrub() -> None:
    # A Shiny slider stands in for the viewer's own timeline scrubber -- handy
    # when the rest of the page (other inputs, a linked table) should drive
    # "what point in time am I looking at" instead of the viewer's own UI.
    if wrapper_box:
        wrapper_box[0].set_time_ctrl(sequence=input.step())
```

Dragging the slider moves the robot and both chart cursors together, exactly as if the viewer's own timeline
had been scrubbed:

![Robot at step 0](img/07_slider_scrub_before.webp){fig-alt="A Step slider at 0 above a Rerun viewer showing the robot on its spiral path beside a robot/speed line chart with its timeline cursor"}
![Robot at a later step](img/07_slider_scrub_after.webp){fig-alt="The same viewer after dragging the Step slider to a later step, with the robot and the speed chart's timeline cursor both moved forward"}

Prefer logging more data (or a targeted trait/method call) over re-rendering whenever the scene's identity
hasn't changed: re-rendering tears down and reconstructs the viewer, replaying the whole recording and
resetting the user's camera angle and selection; in-place updates don't.

## Linking widgets

### Selection highlights a plotly chart

`viewer.selected()` naming a specific obstacle drives an in-place color update on a separate `go.FigureWidget`
-- a 3D viewer and a 2D plot, kept in sync, with the plot's zoom/pan state untouched by the update:

```{.python file="examples/08_selection_to_plotly.py"}
def _highlight_selected_obstacle() -> None:
    evt = viewer.selected()
    if evt is None or not evt.items:
        return
    item = evt.items[0]
    if not isinstance(item, EntitySelectionItem):
        return
    prefix = "world/obstacles/"
    if not item.entity_path.startswith(prefix):
        return
    selected = int(item.entity_path[len(prefix) :])

    with reactive.isolate():
        # In place: the scatter keeps its zoom/pan state, instead of
        # rebuilding the whole figure for a single color change.
        scatter.widget.data[0].marker.color = [
            SELECTED_COLOR if i == selected else DEFAULT_COLOR for i in range(len(OBSTACLES))
        ]
```

![No obstacle selected](img/08_selection_to_plotly_before.webp){fig-alt="A 3D scene of obstacle boxes next to a plotly scatter plot, with no obstacle selected and no points highlighted yet"}
![Obstacle highlighted in the scatter plot](img/08_selection_to_plotly_after.webp){fig-alt="The same 3D obstacle scene and plotly scatter plot after selecting an obstacle, with the matching point highlighted in the scatter plot"}

The same in-place-update pattern works with any renderer whose widget exposes a settable trait, e.g.
[ipyleaflet](../ipyleaflet/index.md) or [itables](../itables/index.md).

## Accessor reference

| Accessor | Returns | Before any interaction | Across a re-render | Default rate policy |
|---|---|---|---|---|
| `selected()` | `rerun.notebook.SelectionChangeEvent` (`.items`: a list of `EntitySelectionItem`, `ViewSelectionItem`, `ContainerSelectionItem`) | `None` until the user first selects something | kept (a new viewer's empty selection doesn't overwrite it) | not rate-limited -- every selection change publishes |

### `selected()`

`evt.items[0]` is the first selected item: an `EntitySelectionItem`, `ViewSelectionItem`, or
`ContainerSelectionItem`, depending on what the user clicked. Check `isinstance` before reading entity-specific
fields like `entity_path`, as the detail-card example above does.

### Beyond the accessor: `reactive_read`

There's nothing else worth reading reactively on this widget. Interactions other than selection -- play,
pause, scrubbing, opening a recording -- arrive as one-off events; use `Viewer.on_event()` for those, or
[`set_time_ctrl()`](#a-slider-scrubs-the-timeline) for the programmatic equivalent of scrubbing.

## Tuning accessors

### Reading on demand

`selected()` is live from the moment the viewer renders, not from the first read, so a selection made before
anything reads it is still there. That makes it safe to read from a reader that only runs after the user has
already interacted: a button, a download handler, or a chat tool call (see
[Read on demand](../../guide/reacting-to-widgets/index.md#read-on-demand)).
[`examples/09_read_on_demand.py`](examples/09_read_on_demand.py) gates the read behind a button -- click an
entity first, then click "Show current selection":

```{.python file="examples/09_read_on_demand.py"}
# Read on demand: nothing in this app reads `viewer.selected()` until the
# button's gated reader runs. Click an entity in the 3D view or the stream
# tree FIRST, then click "Show current selection": the selection you already
# made is there, because the accessor attached and started recording the
# moment the viewer rendered, not on its first read.
from __future__ import annotations

import os

if "RERUN_NOTEBOOK_ASSET" not in os.environ:
    os.environ["RERUN_NOTEBOOK_ASSET"] = "serve-local"

import rerun as rr
from rerun.notebook import Viewer
from shiny import reactive
from shiny.express import input, render, ui

from shinywidgets import render_rerun

ui.page_opts(title="Read the selection on demand", fillable=True)

with ui.layout_columns(col_widths=(8, 4)):
    with ui.card(full_screen=True):

        @render_rerun
        def viewer():
            rec = rr.RecordingStream(application_id="read_on_demand_demo")
            rec.log(
                "world/obstacles",
                rr.Boxes3D(
                    centers=[[2.4, 1.2, 0.3], [-1.6, -2.6, 0.3]],
                    half_sizes=[(0.4, 0.4, 0.6)] * 2,
                    colors=[(17, 138, 178)],
                ),
                static=True,
            )
            rec.log(
                "world/robot",
                rr.Points3D([[0, 0, 0]], radii=0.3, colors=[(239, 71, 111)]),
            )
            return Viewer(width="auto", height="auto", recording=rec)

    with ui.card():
        ui.card_header("Click an entity, THEN the button")
        ui.input_action_button("show", "Show current selection")

        @render.code
        @reactive.event(input.show)
        def selection_out():
            evt = viewer.selected()
            if evt is None or not evt.items:
                return "(nothing selected -- click an entity first)"
            return "\n".join(
                f"{type(item).__name__}: {getattr(item, 'entity_path', item)}"
                for item in evt.items
            )
```

### Rate limiting

`selected()` is not rate-limited and has no default `rate_policy`/`rate_delay` -- a user can only select so
fast, and every selection change is cheap to react to. The renderer's `rate_policy`/`rate_delay` kwargs still
apply to `reactive_read()` on the widget's other traits, just not to `selected()`.

## Large data

Rerun is built around "only send what's visible" over time: you log a continuous stream and the viewer scrubs
a timeline rather than re-rendering a static scene -- see
[Large data & performance's three approaches](../../guide/performance/index.md#three-approaches-to-large-data).
Rerun's web viewer caps recording memory at 2.5 GB by default and drops the oldest data once it's full; budget
a long-running stream's data rate against that ceiling, since the notebook `Viewer`/`RecordingStream` used here
has no `memory_limit` option of its own.

## Layout and sizing

In a filling layout, leave `width`/`height` at their Python defaults (both 640) or pass `"auto"` explicitly --
shinywidgets fills the output's card either way. An explicit integer height (e.g. `Viewer(height=300, ...)`)
opts out of filling. `output_widget(height=...)` on the Shiny side also sizes a default-sized viewer to the
output's height, independent of the viewer's own `height=` trait.

`full_screen=True` on the containing card works as expected -- the viewer re-measures and refills on resize or
maximize, independent of the viewer's own maximize button.

## Gotchas

- With rerun's usual `rr.init()` + `rr.log()`, every session sees every other session's data. Create a
  `rr.RecordingStream(application_id=...)` per session and pass it as `Viewer(recording=rec)`.
- `rr.notebook_show()` shows nothing in Shiny and discards the logged data. Return a `rerun.notebook.Viewer`
  instead.
- Sizing traits accept only `"auto"` or an integer pixel count; any other string (`"100%"`, `"50vh"`) silently
  falls back to the 640x480 default. Use `"auto"` for filling, an integer for a fixed size.

## Learn more

- [rerun.io/docs](https://rerun.io/docs)
- [rerun-notebook on PyPI](https://pypi.org/project/rerun-notebook/)
- Related guides: [pyvista](../pyvista/index.md) and [k3d](../k3d/index.md) for static 3D
  without a time axis; [plotly](../plotly/index.md) or [altair](../altair/index.md) for 2D charts alone.
