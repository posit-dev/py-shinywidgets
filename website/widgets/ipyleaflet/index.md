---
title: ipyleaflet
decorator: render_ipyleaflet
extra: shinywidgets[ipyleaflet]
category: Maps & geospatial
upstream: https://ipyleaflet.readthedocs.io
hero: img/gallery_showcase_carshare_explorer_after.webp
tagline: A fully interactive Leaflet map in Shiny -- draw shapes, click features, and drag markers, all wired back to Python.
accessors: [bounds, zoom, center, clicked, drawn_features]
description: "A fully interactive Leaflet map in Shiny -- draw shapes, click features, and drag markers, all wired back to Python."
image: "img/gallery_showcase_carshare_explorer_after.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: ipyleaflet
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[ipyleaflet](https://ipyleaflet.readthedocs.io) is the Jupyter Widgets binding for [Leaflet](https://leafletjs.com),
giving you Leaflet's full toolbox as Python objects -- tile layers and basemaps, markers and marker clustering,
GeoJSON and choropleths, drawing tools, split-screen comparison, legends, and more -- each one a widget with synced
traits.

`@render_ipyleaflet` renders a function that returns an `ipyleaflet.Map` (or a subclass, such as
[leafmap](../leafmap/index.md)'s `leafmap.leafmap.Map`). It fills its container in a filling layout unless the map
has an explicit height, types `.widget` as a real `ipyleaflet.Map` so `.zoom`, `.add()`, and friends autocomplete
and type-check, and turns the map itself into a reactive input -- pans, zooms, clicks, and drawn shapes all come
back to Python as ordinary Shiny values.

![hero](img/gallery_showcase_carshare_explorer_after.webp)

*Draw a shape to filter and highlight the carshare pods inside it. [Try the app](gallery/showcase_carshare_explorer.py).*

## Installation

```sh
pip install 'shinywidgets[ipyleaflet]'
```

## Quick start

```{.python file="examples/01_quickstart.py"}
import ipywidgets
import ipyleaflet as L
from shiny.express import ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="ipyleaflet quickstart", fillable=True)

with ui.card():

    @render_ipyleaflet
    def map():
        m = L.Map(center=(40.73, -73.99), zoom=15)
        marker = L.Marker(location=(40.735, -73.991))
        marker.popup = ipywidgets.HTML("<b>Union Square</b><br>14th St &amp; Broadway")
        m.add(marker)
        return m
```

![quickstart](img/01_quickstart.webp)

A map is just an `ipyleaflet.Map` with layers added to it -- here a marker with a popup. Return any `ipyleaflet.Map`
(or subclass) and it fills its output; no height settings needed.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_carshare_explorer_before.webp) Draw a shape, filter and highlight pods](gallery/showcase_carshare_explorer.py)
[![](img/13_click_nearest_after.webp) Click for the nearest pod](examples/13_linked_click_nearest.py)
[![](img/11_spatial_filter_after.webp) Draw a region to filter a table](examples/11_linked_spatial_filter.py)
[![](img/05_draw_tool_after.webp) Draw shapes with a toolbar](examples/05_draw_tool.py)
[![](img/02_basemaps_satellite.webp) Switch basemaps from a legend](examples/02_basemaps.py)
[![](img/03_markers_clusters.webp) Cluster hundreds of markers](examples/03_markers_clusters.py)
[![](img/04_choropleth.webp) Color a GeoJSON choropleth](examples/04_choropleth.py)
[![](img/15_split_map.webp) Compare two layers side by side](examples/15_split_map.py)
[![](img/10_inplace_after_basemap.webp) Restyle and swap layers without redrawing](examples/10_inplace_updates.py)
[![](img/14_two_maps_after.webp) One map drives another](examples/14_linked_two_maps.py)
[![](img/12_viewport_summary_after.webp) Chart what's in view](examples/12_linked_viewport_summary.py)
[![](img/gallery_template_spatial_explorer_after.webp) A reusable spatial-explorer template](gallery/template_spatial_explorer.py)
:::

ipyleaflet's own layer API -- basemaps, marker clustering, GeoJSON choropleths, split-screen comparison -- works
the same as it does in Jupyter; see the [ipyleaflet documentation](https://ipyleaflet.readthedocs.io) for the full
catalog of layers and controls.

## Reacting to interaction

Every `@render_ipyleaflet` output has methods, called *accessors*, that report what the user did: `map.clicked()`,
`map.drawn_features()`, and [more](#accessor-reference). Call one from any reactive context, the same way you'd
call `input.my_slider()`, and that context re-runs whenever the user does it again. Unlike plotly's selection
accessors, none of these need a `listen_to=[...]` to turn on -- they're live the moment the map renders.

### Click for the nearest pod

`clicked()` plus a one-line distance calculation gives a "nearest neighbor" detail card -- useful any time a
dataset has too many points to label individually:

```{.python file="examples/13_linked_click_nearest.py"}
import plotly.express as px
import ipyleaflet as L
from shiny.express import render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Click for the nearest pod", fillable=True)

# plotly's carshare dataset: 249 real car2go pod locations around Montreal
pods = px.data.carshare()

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=(45.52, -73.59), zoom=11)
            markers = [L.Marker(location=(r.centroid_lat, r.centroid_lon)) for r in pods.itertuples()]
            m.add(L.MarkerCluster(markers=markers))
            return m

    with ui.card():
        ui.card_header("Nearest pod to your last click")

        @render.ui
        def nearest():
            c = map.clicked()
            if c is None:
                return "Click the map."
            lat, lng = c["coordinates"]
            d2 = (pods["centroid_lat"] - lat) ** 2 + (pods["centroid_lon"] - lng) ** 2
            row = pods.loc[d2.idxmin()]
            return ui.div(ui.h5(f"Pod #{row.name}"), f"{row['car_hours']:.0f} car-hours")
```

![Before clicking](img/13_click_nearest_before.webp)
![Nearest pod found](img/13_click_nearest_after.webp)

### Draw a shape to filter a table

`drawn_features()` returns GeoJSON; a few lines of `shapely` turn that into a spatial filter over any point
dataset:

```{.python file="examples/11_linked_spatial_filter.py"}
import ipyleaflet as L
import plotly.express as px
from shapely.geometry import Point, shape
from shiny.express import render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Draw a shape, filter the table", fillable=True)

# plotly's carshare dataset: 249 real car2go pod locations around Montreal
pods = px.data.carshare()

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=(45.52, -73.59), zoom=11)
            # rectangle={}: an empty dict disables the tool; give it a
            # (possibly empty) shapeOptions to enable it, like the other tools
            m.add(
                L.DrawControl(
                    polygon={"shapeOptions": {"color": "#2a7fff"}},
                    rectangle={"shapeOptions": {}},
                )
            )
            return m

    with ui.card(full_screen=True):
        ui.card_header("Pods inside the drawn shape(s)")

        @render.data_frame
        def inside():
            feats = map.drawn_features()  # [] until something is drawn
            if not feats:
                return pods.iloc[0:0]
            polys = [shape(f["geometry"]) for f in feats]
            mask = [
                any(poly.contains(Point(lon, lat)) for poly in polys)
                for lat, lon in zip(pods["centroid_lat"], pods["centroid_lon"])
            ]
            return render.DataGrid(pods[mask].reset_index(drop=True))
```

![Nothing drawn yet](img/11_spatial_filter_before.webp)
![Pods inside the shape](img/11_spatial_filter_after.webp)

## Updating in place

If the number or structure of layers changes substantially (a new dataset, a different set of markers), the
simplest thing is to let the render function re-run and build a fresh map. That's a clean slate, and the cost is
just the map's own JS bundle (already cached) plus its current layer data -- which can add up for many `Marker`
widgets.

For everything else -- toggling a layer, restyling it, swapping a basemap -- mutate `map.widget`'s layers and
traits from a `@reactive.effect` instead: the browser patches just what changed, the map keeps its current pan and
zoom (and any shapes the user has drawn), and nothing re-sends the base widget bundle. This example toggles a
layer's visibility, restyles it, and swaps the basemap, all in place:

```{.python file="examples/10_inplace_updates.py"}
import ipyleaflet as L
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="In-place layer updates", fillable=True)

OUTLINE = {
    "type": "Feature",
    "properties": {},
    "geometry": {
        "type": "Polygon",
        "coordinates": [
            [[-74.00, 40.72], [-73.98, 40.72], [-73.98, 40.74], [-74.00, 40.74], [-74.00, 40.72]]
        ],
    },
}

with ui.sidebar():
    ui.input_checkbox("show_outline", "Show outline", True)
    ui.input_radio_buttons("color", "Outline color", ["blue", "red", "green"])
    ui.input_checkbox("satellite", "Satellite basemap", False)

with ui.card():

    @render_ipyleaflet
    def map():
        m = L.Map(center=(40.73, -73.99), zoom=13)
        m.add(L.GeoJSON(data=OUTLINE, style={"color": "blue", "fillOpacity": 0.1}, name="outline"))
        return m


def outline():
    return next(lyr for lyr in map.widget.layers if lyr.name == "outline")


# Each effect mutates a trait on the already-rendered map, so the browser
# patches the one layer that changed instead of rebuilding the whole map --
# the pan/zoom the user has done is never disturbed.
@reactive.effect
def _toggle_outline():
    outline().visible = input.show_outline()


@reactive.effect
def _restyle_outline():
    outline().style = {**outline().style, "color": input.color()}


@reactive.effect
def _swap_basemap():
    m = map.widget
    old = next(lyr for lyr in m.layers if lyr.base)
    basemap = L.basemaps.Esri.WorldImagery if input.satellite() else L.basemaps.OpenStreetMap.Mapnik
    new = L.basemap_to_tiles(basemap)
    new.base = True
    m.substitute(old, new)
```

![Default](img/10_inplace_before.webp)
![Color changed](img/10_inplace_after_color.webp)
![Satellite basemap](img/10_inplace_after_basemap.webp)
![Outline hidden](img/10_inplace_after_hide.webp)

One easy-to-miss detail: `basemap_to_tiles()` does not set `base=True` on its result, so if you look up "the
current base layer" by `layer.base` after a swap and forget to set it on the replacement, the next swap's lookup
raises `StopIteration` -- an uncaught one kills the session. Always set `new.base = True` on the replacement
before substituting.

In-place updates aren't always free: a `visible` toggle is a tiny patch (a few hundred bytes), but a `style`
change on a `GeoJSON` layer re-sends the *entire* feature collection with the new style baked into every feature
-- for a single-feature outline like this example, a payload on the same order as just re-rendering the whole map
-- because ipyleaflet bakes `style` into each feature rather than syncing it as a separate trait. For a handful of
visibility toggles, in-place updates are both less code and imperceptibly fast; for frequent style changes on
data-heavy `GeoJSON` layers, re-rendering may cost about the same as updating in place.

## Linking widgets

Put the camera and clicks together and one map can drive another output.

### Viewport drives a chart

`bounds()` makes "what's on screen" a reactive value. Pairing it with a `render_plotly` output (pairs with:
plotly) gives a live summary of the visible subset as the user pans and zooms -- no manual event wiring:

```{.python file="examples/12_linked_viewport_summary.py"}
import pandas as pd
import plotly.express as px
import ipyleaflet as L
from shiny.express import ui
from shinywidgets import render_ipyleaflet, render_plotly

ui.page_opts(title="What's in view", fillable=True)

# plotly's carshare dataset: 249 real car2go pod locations around Montreal,
# labeled with when each pod sees its heaviest use
pods = px.data.carshare()
pods["period"] = pd.cut(
    pods["peak_hour"], bins=[-1, 5, 11, 17, 23], labels=["night", "morning", "afternoon", "evening"]
)

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=(45.52, -73.59), zoom=11)
            markers = [L.Marker(location=(r.centroid_lat, r.centroid_lon)) for r in pods.itertuples()]
            m.add(L.MarkerCluster(markers=markers))
            return m

    with ui.card():
        ui.card_header("Pods in the current viewport, by peak period")

        @render_plotly
        def in_view():
            (south, west), (north, east) = map.bounds()  # pairs with: plotly
            visible = pods[pods.centroid_lat.between(south, north) & pods.centroid_lon.between(west, east)]
            counts = visible["period"].value_counts().reindex(["night", "morning", "afternoon", "evening"]).reset_index()
            counts.columns = ["period", "count"]
            return px.bar(counts, x="period", y="count")
```

![Before panning](img/12_viewport_summary_before.webp)
![After panning](img/12_viewport_summary_after.webp)

### One map drives another

A second, smaller "overview" map stays synced to a detail map's camera -- a classic locator-map pattern. Reading
`center()`/`bounds()` on the detail map and assigning to the overview's own trait is enough; there's no feedback
loop because setting a trait to the value it already holds doesn't re-publish:

```{.python file="examples/14_linked_two_maps.py"}
import ipyleaflet as L
from shiny import reactive
from shiny.express import ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Overview map stays in sync", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet
        def main():
            return L.Map(center=(40.73, -73.99), zoom=14)

    with ui.card():

        @render_ipyleaflet
        def overview():
            m = L.Map(center=(40.73, -73.99), zoom=10)
            m.add(L.Rectangle(bounds=((40.72, -74.0), (40.74, -73.98)), name="extent"))
            return m


# The overview map never re-renders: panning or zooming the main map just
# moves its center and resizes its rectangle, so the overview keeps its own
# zoom level and any layers a user added to it.
@reactive.effect
def _sync_overview_center():
    overview.widget.center = main.center()


@reactive.effect
def _sync_extent_rectangle():
    extent = next(lyr for lyr in overview.widget.layers if lyr.name == "extent")
    extent.bounds = main.bounds()
```

![Before panning the main map](img/14_two_maps_before.webp)
![After panning the main map](img/14_two_maps_after.webp)

The overview's center and its extent rectangle both follow the main map, while the overview keeps its own, more
zoomed-out, view.

## Accessor reference

| Accessor | Returns | Before any interaction | Across a re-render | Default rate policy |
|---|---|---|---|---|
| `bounds()` | `((south, west), (north, east))`, `[lat, lng]` order | Cancels (like an unrendered output) until the browser's first report | Re-seeded; cancels again until the new map reports | none |
| `zoom()` | `float` | Seeded (the map's own `.zoom`) | Re-seeded from the new map | none |
| `center()` | `[lat, lng]` | Seeded (the map's own `.center`) | Re-seeded from the new map | none |
| `clicked()` | `dict` with `coordinates: [lat, lng]` (and other native `on_interaction` kwargs) | `None` until the first click | Kept until the user clicks the new map | none |
| `drawn_features()` | `List[dict]` of GeoJSON Features | `[]` until something is drawn | Re-seeded (`[]` for a fresh `DrawControl`) | none |

None of the five declares a default rate limit -- see [Rate limiting](#rate-limiting) for why, and for when you'd
add one yourself. Coordinates throughout are **`[lat, lng]`**, as ipyleaflet reports them; lonboard and maplibre
are `(lng, lat)`.

### `bounds()`, `zoom()`, `center()`

These three track the map's viewport. `bounds()` is the one with a catch: it's `()` in the browser until the very
first render completes, so reading it cancels (silently, like an output that hasn't rendered yet) rather than
returning an empty tuple -- no `req()` guard needed. This example also shows the two-way sync pattern: a slider
sets `.zoom` on the widget, and `zoom()` (which also fires on that Python-side set) mirrors it back, without a
feedback loop -- `update_slider()` to a value the slider already holds doesn't re-fire the input:

```{.python file="examples/06_camera_state.py"}
import ipyleaflet as L
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Camera accessors", fillable=True)

with ui.sidebar():
    ui.input_slider("zoom", "Zoom", value=12, min=4, max=18)

with ui.card():

    @render_ipyleaflet
    def map():
        return L.Map(center=(40.73, -73.99), zoom=12)


@reactive.effect
def _slider_to_map():
    map.widget.zoom = input.zoom()


@reactive.effect
def _map_to_slider():
    # zoom() also fires when Python sets .zoom (the line above), but the
    # slider ignores an update to the value it already holds, so this
    # doesn't loop
    ui.update_slider("zoom", value=map.zoom())


with ui.card(fill=False):

    @render.code
    def status():
        b = map.bounds()  # cancels (no output) until the browser first reports it
        return (
            f"zoom:   {map.zoom()}\n"
            f"center: {[round(c, 3) for c in map.center()]}\n"
            f"bounds: south={b[0][0]:.3f} west={b[0][1]:.3f} "
            f"north={b[1][0]:.3f} east={b[1][1]:.3f}"
        )
```

![camera state](img/06_camera_state_after.webp)

### `clicked()`

```{.python file="examples/07_clicked.py"}
import ipyleaflet as L
from shiny.express import render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Map clicks", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet
        def map():
            return L.Map(center=(40.73, -73.99), zoom=13)

    with ui.card():
        ui.card_header("map.clicked()")

        @render.code
        def click():
            c = map.clicked()
            if c is None:
                return "Click the map to see its coordinates."
            lat, lng = c["coordinates"]
            return f"lat={lat:.4f}\nlng={lng:.4f}"
```

![Before clicking](img/07_clicked_before.webp)
![After clicking](img/07_clicked_after.webp)

`clicked()` is kept across a re-render: click the map, trigger a re-render some other way (e.g. a sidebar input
the map doesn't depend on), and the previous click's coordinates are still there until the user clicks the new
map. Two more things worth knowing: a double-click sends two native `click` events plus a `dblclick` (which is
ignored), but because both clicks of a double-click land on the same coordinate and `clicked()` is deduplicated
like any other input (identical consecutive values don't re-publish), a reader only sees **one** update per
double-click in practice, not two. Second: marker clicks don't bubble up to `clicked()` -- use a layer's own
`on_click` (e.g. `GeoJSON.on_click`) for those.

### `drawn_features()`

`ipyleaflet.DrawControl` adds a toolbar for drawing polygons, rectangles, circles, and markers directly on the
map:

```{.python file="examples/05_draw_tool.py"}
import ipyleaflet as L
from shiny.express import render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Draw on the map", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=(40.73, -73.99), zoom=13)
            m.add(L.DrawControl(polygon={"shapeOptions": {"color": "#2a7fff"}}))
            return m

    with ui.card():
        ui.card_header("map.drawn_features()")

        @render.code
        def features():
            feats = map.drawn_features()
            kinds = [f["geometry"]["type"] for f in feats]
            return f"{len(feats)} shape(s)\n" + "\n".join(kinds)
```

![Before drawing](img/05_draw_tool_before.webp)
![After drawing](img/05_draw_tool_after.webp)

`drawn_features()` returns `[]` until something is drawn, then a list of GeoJSON Feature dicts that updates as
shapes are added, edited, or deleted. If the map has no `ipyleaflet.DrawControl`, reading it raises `TypeError`
(add one with `m.add(DrawControl())`).

### Across re-renders

`bounds()`, `zoom()`, `center()`, and `drawn_features()` describe the map's own state, so a re-render -- which
builds a fresh `Map` -- re-seeds them from the new map: `zoom()`/`center()` immediately reflect the new map's
constructor arguments, `bounds()` goes back to cancelling until the browser reports the new map's viewport, and
`drawn_features()` goes back to `[]` for the new map's own (empty) `DrawControl`. `clicked()` is different: a
click is something the *user* did, not something the map owns, so it survives a re-render and keeps reporting
the previous click until the user clicks the new map.

## Tuning accessors

### Reading on demand

Because every accessor attaches at render, a button, download handler, or chat/LLM tool callback can read one
with no warm-up: nothing else needs to have read `bounds()` or `drawn_features()` first to keep them live. A
"Save view" button is the simplest version of this pattern -- capture the camera and any drawn shapes the instant
the user asks, not continuously:

```{.python file="examples/16_read_on_demand.py"}
import ipyleaflet as L
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Save the current view on demand", fillable=True)

# Every accessor attaches when the map renders, so nothing needs to keep
# reading bounds()/drawn_features() for this button's reads to see the
# user's latest pan or shape -- they're there the moment the button is
# clicked, with no warm-up read required first.
saved = reactive.value([])

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():
        ui.input_action_button("save", "Save current view", class_="mb-2")

        @render_ipyleaflet
        def map():
            m = L.Map(center=(40.73, -73.99), zoom=13)
            m.add(L.DrawControl(polygon={"shapeOptions": {"color": "#2a7fff"}}))
            return m

    with ui.card():
        ui.card_header("Saved views")

        @render.ui
        def views():
            if not saved():
                return "Pan the map, maybe draw a shape, then click Save."
            items = [
                ui.tags.li(f"center={c} zoom={z:.0f} shapes={n}") for c, z, n in saved()
            ]
            return ui.tags.ol(*items)


@reactive.effect
@reactive.event(input.save)
def _save_view():
    saved.set([*saved(), (map.center(), map.zoom(), len(map.drawn_features()))])
```

![Not yet saved](img/16_read_on_demand_before.webp)
![After saving](img/16_read_on_demand_after.webp)

The saved entry captures the panned-to center, zoom level, and drawn-shape count at the moment Save is clicked,
read inside the button's own `@reactive.event` handler with nothing else subscribed to
`center()`/`zoom()`/`drawn_features()` elsewhere in the app.

### Beyond the accessors: `reactive_read()`

The accessors cover the map itself. For state on individual layers and controls -- a draggable marker's
position, a `GeoJSON` layer's hover state, anything not in the accessor table -- use
[`reactive_read()`](../../guide/any-widget/index.md) directly on the layer object. A layer or control isn't the
output's own `.widget`, so there's no `.read()` for it; `reactive_read()` is the tool for any child widget:

```{.python file="examples/08_reactive_read_marker_drag.py"}
import ipyleaflet as L
from shiny import req
from shiny.express import render, ui
from shinywidgets import reactive_read, render_ipyleaflet

ui.page_opts(title="Draggable marker (reactive_read)", fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=(40.73, -73.99), zoom=14)
            m.add(L.Marker(location=(40.73, -73.99), draggable=True, name="me"))
            return m

    with ui.card():
        ui.card_header("Drag the marker")

        @render.code
        def location():
            req(map.widget)
            marker = next(lyr for lyr in map.widget.layers if lyr.name == "me")
            lat, lng = reactive_read(marker, "location")
            return f"lat={lat:.4f}\nlng={lng:.4f}"
```

![Before dragging](img/08_marker_drag_before.webp)
![After dragging](img/08_marker_drag_after.webp)

Other useful traits to `reactive_read()`: a `GeoJSON` layer's `hover_style` interactions via `on_hover`, and any
`DrawControl`'s `last_action`/`last_draw` for more detail than `drawn_features()` exposes.

### Rate limiting

None of ipyleaflet's five accessors declare a default `rate_policy` -- each only fires once per user gesture
(one `bounds()`/`zoom()`/`center()` update per pan or zoom, one `clicked()` per click, one `drawn_features()`
update per edit), so there's nothing to smooth. The `rate_policy`/`rate_delay` parameters on `@render_ipyleaflet`
instead govern `reactive_read()` on the widget, which matters for traits that *do* stream many updates per
gesture -- a dragged marker's `location` fires continuously, not once at drop:

```{.python file="examples/09_rate_limiting.py"}
import ipyleaflet as L
from shiny import reactive, req
from shiny.express import render, ui
from shinywidgets import reactive_read, render_ipyleaflet

ui.page_opts(title="Rate-limited reactive_read", fillable=True)

# ipyleaflet's own accessors (bounds/zoom/center/clicked/drawn_features) only
# ever fire once per gesture, so rate_policy/rate_delay has nothing to smooth
# there. It matters for reactive_read() on a trait that streams many updates
# per gesture, like a dragged marker's "location".
with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet(rate_policy="throttle", rate_delay=0.5)
        def map():
            m = L.Map(center=(40.73, -73.99), zoom=14)
            m.add(L.Marker(location=(40.73, -73.99), draggable=True, name="me"))
            return m

    with ui.card():
        ui.card_header("Drag updates seen by Python (throttled to 2/s)")
        count = reactive.value(0)

        @reactive.effect
        def _count():
            req(map.widget)
            marker = next(lyr for lyr in map.widget.layers if lyr.name == "me")
            reactive_read(marker, "location")
            # isolate(): count() is both read and set here, so without
            # isolating the read this effect would depend on its own output
            # and loop forever instead of running once per throttled update
            with reactive.isolate():
                count.set(count() + 1)

        @render.code
        def n():
            return str(count())
```

![rate limiting](img/09_rate_limiting.webp)

The throttle caps how many effect runs a drag produces, no matter how many raw location updates it generates.
Note the `reactive.isolate()` around `count.set(count() + 1)` -- without it, this effect reads and writes the
same `reactive.Value` in one body, which makes it depend on its own output and re-run forever, freezing the whole
session (the map and every other output stop updating, with no error printed). This is a generic Shiny footgun,
not specific to ipyleaflet, but it's easy to hit the first time you wire up a counter like this.

### `.read()`

`map.read("bounds")` reads an accessor by name, the same value as `map.bounds()`; it's meant for code that
handles outputs generically. Unlike plotly, ipyleaflet's interaction surface isn't limited to these five
accessors -- reach for `reactive_read()` (above) for anything on a layer or control that isn't one of them.

## Large data

ipyleaflet has no large-data mode of its own: every marker and GeoJSON feature you add is sent to the browser in
full and drawn in the DOM/SVG, which is why marker clustering only helps into the low thousands of points, not
beyond. Its basemap tiles are the exception -- raster tile layers only ever load the tiles the current viewport
needs, "only send what's visible," but that applies to the basemap, not your data. For a real point cloud (tens
of thousands of rows or more), hand the same data to [lonboard](../lonboard/index.md#large-data) instead, which
draws it with the GPU rather than the DOM -- see this guide's introduction for the comparison. For local raster
files, pair ipyleaflet with [localtileserver](../localtileserver/index.md#large-data), which gives your own
raster data the same only-send-what's-visible treatment the basemap gets. See the
[Large data & performance article](../../guide/performance/index.md#three-approaches-to-large-data) for how
these approaches compare in general.

## Layout and sizing

- The map fills its container in a filling layout (card, `fillable=True` page) unless it has its own height,
  either via `output_widget(height=...)` or `Layout(height=...)` on the `Map`. A subclass's own default height
  (e.g., leafmap's 600px) is treated as unset -- see the [leafmap guide](../leafmap/index.md) for that renderer's
  specifics.
- Use `output_widget(height="300px")` (or `@render_ipyleaflet(height=...)` in Express) for a fixed size.
  `output_widget(height="auto")`/`"fit-content"` are handled correctly.
- `full_screen=True` cards work as expected; Leaflet resizes to fill the expanded card.
- A map in a hidden tab initializes at the correct size once the tab is shown (Shiny suspends the output while
  hidden), and resizing while hidden is tracked correctly.

## Gotchas

- **The basemap radio picker doesn't enforce exclusivity up front.** Every `base=True` layer stays visible in a
  `LayersControl` until the user clicks one; whichever was added last is what actually shows initially, so add
  your intended default layer last.
- **CARTO's basemaps** (`CartoDB.Positron`, etc.) **require an API key** and render "API KEY REQUIRED" tiles
  without one; Esri's `WorldImagery` and `OpenTopoMap` are free.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use ipyleaflet:

::: {#gallery-apps}
:::

## Learn more

- [ipyleaflet documentation](https://ipyleaflet.readthedocs.io)
- [Leaflet.js](https://leafletjs.com) (the underlying JS library) and
  [Leaflet.draw](https://github.com/Leaflet/Leaflet.draw) (the drawing toolbar)
- [`shinywidgets.reactive_read`](../../guide/any-widget/index.md) for reading any widget trait
- Related guides: [leafmap](../leafmap/index.md) for one high-level API across ipyleaflet, MapLibre, and
  kepler.gl, plus a ready-made toolbar and 100+ basemaps; [lonboard](../lonboard/index.md) for a
  GPU-accelerated point cloud of tens of thousands of rows or more; [maplibre](../maplibre/index.md) for vector
  tiles, 3D terrain, or a globe; [localtileserver](../localtileserver/index.md) for local raster files
  (GeoTIFF/COG)
