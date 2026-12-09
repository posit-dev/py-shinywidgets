---
title: MapLibre
pagetitle: "MapLibre in Shiny for Python"
decorator: render_maplibre
extra: shinywidgets[maplibre]
category: Maps & geospatial
upstream: https://eoda-dev.github.io/py-maplibregl/
hero: img/hero.webp
tagline: Styled vector-tile maps with 3D extrusions, live restyling, and deck.gl layers, all driven from Python.
accessors: [view_state, clicked, drawn_features]
description: "Styled vector-tile maps with 3D extrusions, live restyling, and deck.gl layers, all driven from Python."
image: "img/hero.webp"
---

[MapLibre](https://maplibre.org) draws smooth vector-tile maps with a declarative style language and native 3D:
pitch, bearing, extrusions, and a globe. With the [`maplibre`](https://eoda-dev.github.io/py-maplibregl/) package
and `@render_maplibre`, clicks, drawn shapes, and the view reach your app as reactive values.

![3D extruded choropleth map of the United States, states raised and shaded from pale yellow to deep red by value](img/hero.webp)

*A 3D choropleth of US population density, colored and extruded from one GeoJSON source. [Try the
app](examples/04_fill_extrusion_3d.py).*

## Installation

```sh
pip install 'shinywidgets[maplibre]'
```

This installs `maplibre[anywidget]`. To render `pydeck.Layer` objects on a MapLibre map, also install `pydeck`.

## Quick start

A `Map` fills its card by default. The default style (`Carto.DARK_MATTER`) needs no API key.

```{.python file="examples/01_quickstart.py"}
from maplibre import Map, MapOptions
from maplibre.basemaps import Carto
from shiny.express import ui
from shinywidgets import render_maplibre

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_maplibre
    def city():
        return Map(
            MapOptions(style=Carto.DARK_MATTER, center=(2.3522, 48.8566), zoom=11)
        )
```

![Dark-themed street map of Paris rendered with a few lines of maplibre code, no interactivity added yet](img/quickstart.webp)

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_after.webp) Hexagon bins restyled live over 140,000 points](gallery/showcase_uk_accidents.py)
[![](img/gallery_template.webp) A filter + click-to-detail template](gallery/template_quake_explorer.py)
[![](img/extrusion_3d.webp) A 3D choropleth with fill-extrusion](examples/04_fill_extrusion_3d.py)
[![](img/globe.webp) Spin the globe in 3D](examples/07_globe.py)
[![](img/heatmap.webp) Earthquake density as a heatmap](examples/05_heatmap.py)
[![](img/choropleth.webp) A GeoJSON choropleth with data-driven paint](examples/03_geojson_choropleth.py)
[![](img/click_detail_after.webp) Click the map for a detail card](examples/13_click_to_detail.py)
[![](img/viewport_chart_after.webp) Chart what's on screen](examples/14_viewport_to_chart.py)
[![](img/table_fly_after.webp) Click a table row to fly the camera](examples/16_table_to_fly_to.py)
[![](img/deck_after.webp) deck.gl hexagon bins, restyled in place](examples/08_deck_layers.py)
[![](img/draw_after.webp) Draw shapes with MapboxDraw](examples/10_mapbox_draw.py)
[![](img/popup.webp) Click or hover for a popup, client-side](examples/06_circle_popups.py)
:::

## Map features

Each of the following is a plain `maplibre`/MapLibre GL JS capability -- nothing Shiny-specific yet;
`render_maplibre` just displays whatever `Map` you build.

### Vector-tile basemaps

`maplibre.basemaps` ships ready-to-use style URLs for [Carto](https://carto.com/basemaps) (dark matter, positron,
voyager) and [OpenFreeMap](https://openfreemap.org) (liberty, positron, bright) -- all free, keyless vector tiles.
Switch styles in place with `add_call("setStyle", url)`; it's a MapLibre GL JS method with no dedicated Python
wrapper, so `add_call()` reaches it directly.

```{.python file="examples/02_basemap_styles.py"}
from maplibre import Map, MapOptions
from maplibre.basemaps import Basemap, Carto, OpenFreeMap
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_maplibre

STYLES = {
    "Carto Dark Matter": Basemap.carto_url(Carto.DARK_MATTER),
    "Carto Positron": Basemap.carto_url(Carto.POSITRON),
    "OpenFreeMap Liberty": Basemap.openfreemap_url(OpenFreeMap.LIBERTY),
}

ui.page_opts(fillable=True)
ui.input_radio_buttons("style", "Basemap style", list(STYLES), inline=True)

with ui.card(full_screen=True):

    @render_maplibre
    def city():
        return Map(MapOptions(style=STYLES["Carto Dark Matter"], center=(2.3522, 48.8566), zoom=11))


@reactive.effect
def _set_style():
    # setStyle is a MapLibre GL JS method with no dedicated Python wrapper;
    # add_call() reaches it directly. It swaps the basemap without re-rendering
    # the widget, so the camera position is kept.
    city.widget.add_call("setStyle", STYLES[input.style()])
```

![Dark Matter](img/basemap_before.webp){fig-alt="Paris shown on the dark Carto Dark Matter basemap, with a radio button group for switching styles"}
![OpenFreeMap Liberty](img/basemap_after.webp){fig-alt="Same Paris view switched to the light OpenFreeMap Liberty basemap, streets in yellow with green parks"}

`setStyle` replaces the whole style, including any custom sources and layers you've added -- re-add them after
switching if you need to keep them.

### GeoJSON choropleth

Point a `GeoJSONSource` at the data (a dict, or a URL the browser fetches directly) and use a MapLibre **paint
expression** to color each feature from a property. The expression runs in the browser, so pan and zoom never
touch Python.

```{.python file="examples/03_geojson_choropleth.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny.express import ui
from shinywidgets import render_maplibre

STATES = requests.get(
    "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
).json()

# A data-driven paint expression: color interpolates on each feature's
# `density` property (people per square mile), evaluated entirely in the
# browser -- no Python round trip as the map pans or zooms.
DENSITY_COLOR = [
    "interpolate", ["linear"], ["get", "density"],
    0, "#FFEDA0", 10, "#FED976", 20, "#FEB24C", 50, "#FD8D3C",
    100, "#FC4E2A", 200, "#E31A1C", 500, "#BD0026", 1000, "#800026",
]  # fmt: skip

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_maplibre
    def choropleth():
        m = Map(MapOptions(style=Carto.POSITRON, center=(-98.5, 39.8), zoom=3.3))
        m.add_source("states", GeoJSONSource(data=STATES))
        m.add_layer(
            Layer(
                id="states-fill",
                type=LayerType.FILL,
                source="states",
                paint={"fill-color": DENSITY_COLOR, "fill-opacity": 0.8},
            )
        )
        m.add_layer(
            Layer(
                id="states-outline",
                type=LayerType.LINE,
                source="states",
                paint={"line-color": "#ffffff", "line-width": 0.5},
            )
        )
        return m
```

![Flat US choropleth map shading each state from pale yellow to deep red by value, drawn with data-driven paint](img/choropleth.webp)

### 3D with `fill-extrusion`

The same `fill-extrusion` layer type and a `pitch`/`bearing` camera turn a GeoJSON polygon layer into a skyline --
no separate 3D library needed. `fill-extrusion-height` is just another paint expression. Same data as the
choropleth above, plus a height expression and a pitched camera:

```{.python file="examples/04_fill_extrusion_3d.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny.express import ui
from shinywidgets import render_maplibre

STATES = requests.get(
    "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
).json()

DENSITY_COLOR = [
    "interpolate", ["linear"], ["get", "density"],
    0, "#FFEDA0", 10, "#FED976", 20, "#FEB24C", 50, "#FD8D3C",
    100, "#FC4E2A", 200, "#E31A1C", 500, "#BD0026", 1000, "#800026",
]  # fmt: skip
# Same property drives extrusion height (meters), exaggerated for visibility
DENSITY_HEIGHT = [
    "interpolate", ["linear"], ["get", "density"],
    0, 0, 10, 20000, 100, 120000, 1000, 600000,
]  # fmt: skip

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_maplibre
    def extrusion():
        m = Map(
            MapOptions(
                style=Carto.DARK_MATTER,
                center=(-98.5, 39.8),
                zoom=3.3,
                pitch=55,
                bearing=-10,
            )
        )
        m.add_source("states", GeoJSONSource(data=STATES))
        m.add_layer(
            Layer(
                id="states-extrude",
                type=LayerType.FILL_EXTRUSION,
                source="states",
                paint={
                    "fill-extrusion-color": DENSITY_COLOR,
                    "fill-extrusion-height": DENSITY_HEIGHT,
                    "fill-extrusion-opacity": 0.9,
                },
            )
        )
        return m
```

![Dark-basemap US map with each state extruded into a 3D bar whose height and color encode its value](img/extrusion_3d.webp)

### Heatmaps

A `type="heatmap"` layer renders density straight from point data, with weight, radius, and color all as
expressions (here, weighted and colored by earthquake magnitude).

```{.python file="examples/05_heatmap.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny.express import ui
from shinywidgets import render_maplibre

# ~6,100 earthquakes (magnitude and location), maplibre's own heatmap-tutorial dataset
EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_maplibre
    def heatmap():
        m = Map(MapOptions(style=Carto.DARK_MATTER, center=(0, 20), zoom=1.3))
        m.add_source("quakes", GeoJSONSource(data=EARTHQUAKES))
        m.add_layer(
            Layer(
                id="quakes-heat",
                type=LayerType.HEATMAP,
                source="quakes",
                paint={
                    "heatmap-weight": ["interpolate", ["linear"], ["get", "mag"], 0, 0, 8, 1],
                    "heatmap-intensity": ["interpolate", ["linear"], ["zoom"], 0, 1, 9, 3],
                    "heatmap-color": [
                        "interpolate", ["linear"], ["heatmap-density"],
                        0, "rgba(33,102,172,0)", 0.2, "#67a9cf", 0.4, "#d1e5f0",
                        0.6, "#fddbc7", 0.8, "#ef8a62", 1, "#b2182b",
                    ],  # fmt: skip
                    "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 0, 2, 9, 25],
                },
            )
        )
        return m
```

![World map with a blue-to-white heatmap layer showing earthquake density concentrated along the Pacific coastlines](img/heatmap.webp)

### Popups and tooltips

`add_tooltip()` (hover) and `add_popup()` (click) render a mustache template -- or a single property, or every
property -- from the clicked/hovered feature, entirely in the browser.

```{.python file="examples/06_circle_popups.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny.express import ui
from shinywidgets import render_maplibre

EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_maplibre
    def quakes():
        # Centered on the 2017 Chiapas (Mexico) M8.1 earthquake, so there's a
        # large circle right away to click and hover
        m = Map(MapOptions(style=Carto.DARK_MATTER, center=(-93.9067, 15.0356), zoom=5))
        m.add_source("quakes", GeoJSONSource(data=EARTHQUAKES))
        m.add_layer(
            Layer(
                id="quakes-circle",
                type=LayerType.CIRCLE,
                source="quakes",
                # Only the strongest quakes, to keep the map readable
                filter=[">=", ["get", "mag"], 5],
                paint={
                    "circle-radius": ["interpolate", ["linear"], ["get", "mag"], 5, 4, 8, 16],
                    "circle-color": ["interpolate", ["linear"], ["get", "mag"], 5, "#fed976", 8, "#b10026"],
                    "circle-stroke-color": "white",
                    "circle-stroke-width": 1,
                },
            )
        )
        # Hover: client-side tooltip, no Python round trip
        m.add_tooltip("quakes-circle", template="Magnitude {{mag}}")
        # Click: client-side popup with the clicked feature's properties
        m.add_popup("quakes-circle", template="<b>M{{mag}}</b> earthquake")
        return m
```

![Hover tooltip](img/tooltip.webp){fig-alt="Map of Central America with a hover tooltip over one earthquake point reading its magnitude, 8.1"}
![Click popup](img/popup.webp){fig-alt="Same map with a clicked popup card pinned to the point, labeling it an M8.1 earthquake"}

### Globe projection

`Map.set_projection("vertical-perspective")` switches to a 3D globe. Add a `GlobeControl()` to let users toggle
it themselves.

```{.python file="examples/07_globe.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.controls import GlobeControl
from maplibre.sources import GeoJSONSource
from shiny.express import ui
from shinywidgets import render_maplibre

EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()

ui.page_opts(fillable=True)

with ui.card(full_screen=True):

    @render_maplibre
    def globe():
        m = Map(
            MapOptions(style=Carto.DARK_MATTER, center=(0, 20), zoom=1.2),
            controls=[GlobeControl()],  # lets the user toggle globe <-> flat map
        )
        # MapLibre's 3D globe projection is named "vertical-perspective"; pass
        # the string, not maplibre.projection.ProjectionType.GLOBE -- that
        # enum member isn't JSON-serializable and silently drops every other
        # queued call for this map (see the guide's Gotchas section)
        m.set_projection("vertical-perspective")
        m.add_source("quakes", GeoJSONSource(data=EARTHQUAKES))
        m.add_layer(
            Layer(
                id="quakes-circle",
                type=LayerType.CIRCLE,
                source="quakes",
                filter=[">=", ["get", "mag"], 5],
                paint={"circle-radius": 4, "circle-color": "#fd8d3c"},
            )
        )
        return m
```

![Earthquake points plotted on a rotatable 3D globe, currently showing Africa and the Atlantic in dark mode](img/globe.webp)

### Deck.GL layers

`pydeck.Layer` objects pass straight to `add_deck_layers()` / `set_deck_layers()`. This is the supported
replacement for `@render_pydeck`, which pydeck 0.9 broke by removing pydeck's own Jupyter widget. Updating the
layer list restyles in place and keeps the camera where it is, but each update sends the layer's data again.

```{.python file="examples/08_deck_layers.py"}
import pydeck as pdk
import requests
from maplibre import Map, MapOptions
from maplibre.basemaps import Carto
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_maplibre

EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()
POINTS = [f["geometry"]["coordinates"][:2] for f in EARTHQUAKES["features"]]

ui.page_opts(fillable=True)
ui.input_slider("radius", "Hexagon radius (km)", 50, 500, 200, step=50)

with ui.card(full_screen=True):

    @render_maplibre
    def deck():
        m = Map(MapOptions(style=Carto.DARK_MATTER, center=(0, 20), zoom=1.2))
        # pydeck.Layer objects pass straight to a maplibre Map -- this is the
        # migration path for @render_pydeck, which pydeck 0.9 removed support for.
        m.add_deck_layers([hexagon_layer()])
        return m


@reactive.effect
def _restyle():
    # set_deck_layers() restyles in place, keeping the camera where it is; each
    # call sends the layer's data again.
    deck.widget.set_deck_layers([hexagon_layer()])


def hexagon_layer() -> pdk.Layer:
    return pdk.Layer(
        "HexagonLayer",
        POINTS,
        id="quakes-hex",
        get_position="-",
        radius=input.radius() * 1000,
        extruded=True,
        elevation_scale=2000,
        pickable=True,
    )
```

![Radius 200 km](img/deck_before.webp){fig-alt="World map of earthquake hexagon bins with the radius slider set to 200 km, producing many small bins"}
![Radius 500 km](img/deck_after.webp){fig-alt="Same hexagon-binned map with the radius slider raised to 500 km, merging bins into fewer, larger hexagons"}

## Reacting to interaction

Read an accessor in a reactive function (a `@render.*` function, `@reactive.calc`, or `@reactive.effect`) and
the function re-runs whenever the user gestures, much like `input.my_slider()` reads an input.

### Click for feature detail

`clicked()` only gives a lng/lat, not a feature -- MapLibre doesn't report which feature was clicked, only where.
Find the nearest feature in Python and render its details:

```{.python file="examples/13_click_to_detail.py"}
import numpy as np
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny.express import render, ui
from shinywidgets import render_maplibre

EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()
QUAKES = [f for f in EARTHQUAKES["features"] if f["properties"]["mag"] >= 5]
LNG = np.array([f["geometry"]["coordinates"][0] for f in QUAKES])
LAT = np.array([f["geometry"]["coordinates"][1] for f in QUAKES])

ui.page_opts(fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_maplibre
        def quakes():
            # Centered on the 2017 Chiapas (Mexico) M8.1 earthquake
            m = Map(MapOptions(style=Carto.DARK_MATTER, center=(-93.9067, 15.0356), zoom=5))
            m.add_source("quakes", GeoJSONSource(data=EARTHQUAKES))
            m.add_layer(
                Layer(
                    id="quakes-circle",
                    type=LayerType.CIRCLE,
                    source="quakes",
                    filter=[">=", ["get", "mag"], 5],
                    paint={"circle-radius": 6, "circle-color": "#fd8d3c"},
                )
            )
            return m

    with ui.card():
        ui.card_header("Clicked earthquake")

        @render.ui
        def detail():
            # `clicked()` is a bare lng/lat -- maplibre doesn't report which
            # feature was clicked, so find the nearest one in Python.
            ll = quakes.clicked()
            if ll is None:
                return "Click a dot on the map."
            i = int(np.argmin((LNG - ll["lng"]) ** 2 + (LAT - ll["lat"]) ** 2))
            f = QUAKES[i]
            return ui.tags.ul(
                ui.tags.li(f"Magnitude: {f['properties']['mag']}"),
                ui.tags.li(f"Location: {LAT[i]:.2f}, {LNG[i]:.2f}"),
            )
```

![No quake clicked yet](img/click_detail_before.webp){fig-alt="A dark MapLibre map of southern Mexico and Central America beside a Clicked earthquake card reading Click a dot on the map."}
![Clicked the M8.1 dot](img/click_detail_after.webp){fig-alt="The same map after clicking the largest earthquake dot, with the card now showing details for the magnitude 8.1 quake."}

### Drawing shapes with MapboxDraw

`m.add_mapbox_draw()` adds drawing controls (point, line, polygon, trash); `drawn_features()` reports the current
shapes on every create/update/delete:

```{.python file="examples/10_mapbox_draw.py"}
from maplibre import Map, MapOptions
from maplibre.basemaps import Carto
from shiny.express import render, ui
from shinywidgets import render_maplibre

ui.page_opts(fillable=True)

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card(full_screen=True):

        @render_maplibre
        def city():
            m = Map(MapOptions(style=Carto.POSITRON, center=(2.3522, 48.8566), zoom=11))
            m.add_mapbox_draw()
            return m

    with ui.card():
        ui.card_header("Drawn features")

        @render.code
        def drawn():
            feats = city.drawn_features()
            return f"{len(feats)} feature(s) drawn\n\n{feats}"
```

![No shapes drawn](img/draw_before.webp){fig-alt="Paris map with the MapboxDraw toolbar open and the feature panel reporting zero shapes drawn"}
![Drew a polygon](img/draw_after.webp){fig-alt="Same map with a polygon drawn over part of Paris and its GeoJSON coordinates listed in the feature panel"}

## Updating in place

Treat the render function as one-time setup and restyle the live map from effects. Re-rendering rebuilds the map
from scratch -- the user's pan, zoom, and any selection state resets -- while `.widget` method calls
(`set_paint_property`, `set_filter`, `set_data`, `add_layer`, `fit_bounds`, `add_call`) are sent as commands to
the existing map and never touch the camera unless you ask them to.

### Restyling a choropleth

A color-ramp dropdown and a density-filter slider both restyle the same rendered choropleth. The render function
reads the *initial* ramp under `reactive.isolate()`, so changing the dropdown later never re-triggers it:

```{.python file="examples/12_update_in_place.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_maplibre

STATES = requests.get(
    "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
).json()
RAMPS = {
    "Sequential (orange-red)": ["interpolate", ["linear"], ["get", "density"], 0, "#ffffb2", 200, "#fd8d3c", 1000, "#bd0026"],
    "Diverging (blue-red)": ["interpolate", ["linear"], ["get", "density"], 0, "#2166ac", 200, "#f7f7f7", 1000, "#b2182b"],
}  # fmt: skip

ui.page_opts(fillable=True)
ui.input_select("ramp", "Color ramp", list(RAMPS))
ui.input_slider("min_density", "Minimum density shown", 0, 500, 0, step=25)

with ui.card(full_screen=True):

    @render_maplibre
    def choropleth():
        # Read once: the slider and dropdown restyle the existing map below,
        # so this function never needs to run again as the user adjusts them --
        # which also means the camera (pan/zoom) is never reset.
        with reactive.isolate():
            ramp = RAMPS[input.ramp()]
        m = Map(MapOptions(style=Carto.POSITRON, center=(-98.5, 39.8), zoom=3.3))
        m.add_source("states", GeoJSONSource(data=STATES))
        m.add_layer(
            Layer(id="states-fill", type=LayerType.FILL, source="states", paint={"fill-color": ramp})
        )
        return m


@reactive.effect
def _recolor():
    choropleth.widget.set_paint_property("states-fill", "fill-color", RAMPS[input.ramp()])


@reactive.effect
def _refilter():
    choropleth.widget.set_filter("states-fill", [">=", ["get", "density"], input.min_density()])
```

The map was panned and zoomed to the Northeast before either control was touched. Switching the ramp and raising
the filter restyles the same view, camera untouched:

![Panned to the Northeast](img/update_in_place_before.webp){fig-alt="A map panned and zoomed to the Northeast, with states shaded in an orange-red sequential ramp, below a Color ramp dropdown and a Minimum density slider set to 0."}
![Diverging ramp, high density only](img/update_in_place_after.webp){fig-alt="The same Northeast view with the diverging blue-red ramp and minimum density set to 200, leaving only the densest states shaded and the camera unchanged."}

### Filtering without losing the viewport

The same `set_filter()` call works from any input. Here a magnitude-threshold slider drives the filter on a
different map than the one above, to show the viewport survives untouched:

```{.python file="examples/15_filter_keep_viewport.py"}
import requests
from maplibre import Layer, LayerType, Map, MapOptions
from maplibre.basemaps import Carto
from maplibre.sources import GeoJSONSource
from shiny import reactive
from shiny.express import input, ui
from shinywidgets import render_maplibre

EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()

ui.page_opts(fillable=True)
ui.input_slider("min_mag", "Minimum magnitude", 0, 8, 0, step=0.5)

with ui.card(full_screen=True):

    @render_maplibre
    def quakes():
        m = Map(MapOptions(style=Carto.DARK_MATTER, center=(0, 20), zoom=1.2))
        m.add_source("quakes", GeoJSONSource(data=EARTHQUAKES))
        m.add_layer(
            Layer(
                id="quakes-circle",
                type=LayerType.CIRCLE,
                source="quakes",
                paint={"circle-radius": 3, "circle-color": "#fd8d3c", "circle-opacity": 0.7},
            )
        )
        return m


@reactive.effect
def _filter():
    # set_filter() restyles the existing layer; it never rebuilds the map, so
    # wherever the user has panned and zoomed to stays exactly where it was.
    quakes.widget.set_filter("quakes-circle", [">=", ["get", "mag"], input.min_mag()])
```

![Zoomed in, unfiltered](img/filter_viewport_before.webp){fig-alt="US map zoomed to the Northeast with the minimum-magnitude filter at 0, showing every earthquake point densely"}
![Filtered to higher magnitudes](img/filter_viewport_after.webp){fig-alt="The same US map after raising the minimum-magnitude slider, leaving only the higher-magnitude earthquake points."}

### Flying to a table selection

For camera moves you *do* want, `add_call("flyTo", {...})` (or `"easeTo"`, `"jumpTo"`) animates the view from
Python. A plain Shiny `@render.data_frame` drives it here: clicking a row flies the map to that earthquake.

```{.python file="examples/16_table_to_fly_to.py"}
import pandas as pd
import requests
from maplibre import Map, MapOptions
from maplibre.basemaps import Carto
from shiny import reactive, render
from shiny.express import ui
from shinywidgets import render_maplibre

EARTHQUAKES = requests.get(
    "https://maplibre.org/maplibre-gl-js/docs/assets/earthquakes.geojson"
).json()
TOP10 = (
    pd.DataFrame(
        {
            "mag": [f["properties"]["mag"] for f in EARTHQUAKES["features"]],
            "lng": [f["geometry"]["coordinates"][0] for f in EARTHQUAKES["features"]],
            "lat": [f["geometry"]["coordinates"][1] for f in EARTHQUAKES["features"]],
        }
    )
    .nlargest(10, "mag")
    .reset_index(drop=True)
)

ui.page_opts(fillable=True)

with ui.layout_columns(col_widths=[5, 7]):
    with ui.card():
        ui.card_header("10 strongest earthquakes")

        @render.data_frame
        def table():
            return render.DataGrid(TOP10[["mag"]], selection_mode="row")

    with ui.card(full_screen=True):

        @render_maplibre
        def quakes():
            return Map(MapOptions(style=Carto.DARK_MATTER, center=(0, 20), zoom=1.2))


@reactive.effect
def _fly_to():
    rows = table.cell_selection()["rows"]
    if not rows:
        return
    row = TOP10.iloc[rows[0]]
    quakes.widget.add_call("flyTo", {"center": [row["lng"], row["lat"]], "zoom": 5})
```

![Table, unselected](img/table_fly_before.webp){fig-alt="Table of the 10 strongest earthquakes by magnitude beside a world map with no row selected yet"}
![Clicked the M8.1 row, map mid-flight](img/table_fly_after.webp){fig-alt="The same table and world map after clicking the row for the magnitude 8.1 earthquake, with the map partway through its flight to that location."}

## Accessor reference

| accessor | returns | before any interaction | across re-render | default rate policy |
|---|---|---|---|---|
| `view_state()` | `{center, zoom, bounds, bearing, pitch}` | cancels (`req(False)`) until the browser's first report | kept until the new map reports, then re-seeded | none |
| `clicked()` | `{lng, lat}` of the last click | `None` | kept until the user clicks the new map | none |
| `drawn_features()` | list of drawn GeoJSON features | `[]` | re-seeded to the new map's own (empty) set | none |

The remaining MapboxDraw event traits have no accessor; read them with `.read()` (see the [reacting to widgets
article](../../guide/reacting-to-widgets/index.md#beyond-the-accessors-read-and-reactive_read) for how `.read()`
reaches a bare trait):

| Trait | Returns | Fires when |
|---|---|---|
| `draw_features_selected` | list of selected GeoJSON features | MapboxDraw `draw.selectionchange` |
| `draw_features_created` / `_updated` / `_deleted` | list of GeoJSON features | the matching MapboxDraw event |

### `view_state()`

Gives the center, zoom, bounds, bearing, and pitch together, updated on every drag, scroll-zoom, and click:

```{.python file="examples/09_reactive_read.py"}
import json

from maplibre import Map, MapOptions
from maplibre.basemaps import Carto
from shiny.express import render, ui
from shinywidgets import render_maplibre

ui.page_opts(fillable=True)

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):

        @render_maplibre
        def city():
            return Map(MapOptions(style=Carto.DARK_MATTER, center=(2.3522, 48.8566), zoom=11))

    with ui.card():
        ui.card_header("Map state (accessors)")

        @render.code
        def state():
            vs = city.view_state()
            clicked = city.clicked()
            return (
                f"view_state:\n{json.dumps(vs, indent=2)}\n\n"
                f"clicked:\n{json.dumps(clicked) if clicked else '(nothing clicked yet)'}"
            )
```

![Just loaded, nothing clicked](img/reactive_read_before.webp){fig-alt="A dark MapLibre map of Paris beside a Map state card listing view_state center, zoom 11, bounds, bearing, and pitch, with clicked reading nothing clicked yet."}
![Panned south, point clicked](img/reactive_read_after.webp){fig-alt="The same Map state card after panning the map south and clicking a point, with view_state updated and the clicked coordinates filled in."}

`view_state()["bounds"]` gives the visible viewport as `{_sw: {lng, lat}, _ne: {lng, lat}}` (note the underscores --
that's MapLibre GL JS's own `LngLatBounds` field naming). `clicked()` is the same bare lng/lat described under
[Click for feature detail](#click-for-feature-detail) above.

## Tuning accessors

### Rate limiting

Every `render_*` decorator accepts `rate_policy` (`"debounce"` or `"throttle"`) and `rate_delay` (seconds), which
rate-limit `reactive_read()` on that output's widget. They don't apply to the `view_state()` accessor, which
fires once per gesture rather than continuously, and `.read("view_state")` resolves to the accessor, so it isn't
rate-limited either. To debounce view-state reads, call `reactive_read(map.widget, "view_state")` instead -- reach
for this when rapid programmatic camera moves would otherwise invalidate a reactive context faster than you need.

The example below counts how many times an effect depending on `view_state` runs, with and without a debounce,
while the same burst of rapid view changes is applied to both maps:

```{.python file="examples/11_rate_limiting.py"}
from maplibre import Map, MapOptions
from maplibre.basemaps import Carto
from shiny import reactive
from shiny.express import render, ui
from shinywidgets import reactive_read, render_maplibre

ui.page_opts(fillable=True)

with ui.layout_columns():
    with ui.card():
        ui.card_header("Default: every view_state change")

        @render_maplibre
        def fast():
            return Map(MapOptions(style=Carto.DARK_MATTER, center=(2.3522, 48.8566), zoom=11))

        @render.text
        def fast_count():
            return f"{n_fast.get()} reads"

    with ui.card():
        ui.card_header("rate_delay=1 (debounced)")

        @render_maplibre(rate_policy="debounce", rate_delay=1)
        def slow():
            return Map(MapOptions(style=Carto.DARK_MATTER, center=(2.3522, 48.8566), zoom=11))

        @render.text
        def slow_count():
            return f"{n_slow.get()} reads"


n_fast = reactive.value(0)
n_slow = reactive.value(0)


@reactive.effect
def _count_fast():
    reactive_read(fast.widget, "view_state")
    # isolate(): reading n_fast here must not make this effect depend on
    # itself -- that would make .set() below re-trigger it forever
    with reactive.isolate():
        n_fast.set(n_fast.get() + 1)


@reactive.effect
def _count_slow():
    reactive_read(slow.widget, "view_state")
    with reactive.isolate():
        n_slow.set(n_slow.get() + 1)
```

![Partway through the burst](img/rate_before.webp){fig-alt="Two Paris maps partway through a burst of rapid view changes, with the unthrottled and debounced read counters still counting up."}
![Burst settled](img/rate_after.webp){fig-alt="Two Paris maps after a fast pan burst: the unthrottled reader logged 12 reads, the debounced one only 3"}

The default map's counter climbs with every change; the debounced map collapses the whole burst into a couple of
publishes. Reach for `rate_delay` when a `view_state`-driven computation (a viewport filter, a network request)
is too expensive to run on every report.

## Large data

MapLibre's basemap is already "only send what's visible": vector- and raster-tile sources page in only the
tiles the current viewport needs, however large the source data is. For your own point or polygon data at
scale, [`add_deck_layers()`](#deckgl-layers) hands rendering to deck.gl's WebGL pipeline instead -- the
GPU-in-browser approach. The [hexagon-bin showcase](gallery/showcase_uk_accidents.py) above renders UK road
accidents this way: it pans, zooms, and restyles smoothly, and restyling never re-sends the underlying point
data. GeoJSON sources added directly, not through deck.gl, have no large-data mode of their own and ship the
whole feature collection to the browser once, the same as ipyleaflet. See the
[Large data & performance article](../../guide/performance/index.md#three-approaches-to-large-data) for how
these approaches compare.

## Layout and sizing

A map fills its card by default, including following it into and out of `full_screen`. Give the renderer an
explicit height -- `@render_maplibre(height="250px")`, or `output_widget("id", height="250px")` in core Shiny --
and it keeps that height instead of growing. Both paths are exercised in
[`examples/17_layout_sizing.py`](examples/17_layout_sizing.py):

![Two cards side by side: one map fills its card's full height, the other stays fixed at 150 pixels](img/layout_sizing.webp)

This matches `MapWidget(height=...)` semantics too: an explicit widget height is respected inside a filling card,
and the default is treated as unset so the map still fills.

## Gotchas

- `m.set_projection()` with no argument leaves the map showing only its basemap. Always pass a string:
  `"vertical-perspective"` for the globe, `"mercator"` for flat.
- Hover is client-only: `add_tooltip()` works entirely in the browser, with no `hovered` trait to read in
  Python.
- `add_popup()`/`add_tooltip()` show property values as raw HTML unless you pass a `template=`, which escapes
  them. Use `template=` if properties can contain user-supplied text.
- Assigning traits after render does nothing: `widget.map_options = ...` or `widget.height = ...` once the map
  has rendered has no effect. Use `.widget` methods for anything after that.
- Shapes drawn with [MapboxDraw](#drawing-shapes-with-mapboxdraw) show their fill but not their outline.

## Learn more

- [py-maplibregl documentation](https://eoda-dev.github.io/py-maplibregl/)
- [MapLibre GL JS style spec](https://maplibre.org/maplibre-style-spec/)
- [MapLibre GL JS heatmap tutorial](https://maplibre.org/maplibre-gl-js/docs/examples/heatmap-layer/)
- Related guides: [lonboard](../lonboard/index.md) for millions of points or polygons; [ipyleaflet](../ipyleaflet/index.md)
  for per-feature click and hover callbacks in Python; [leafmap](../leafmap/index.md), which can also drive a
  MapLibre backend; [geolibre](../geolibre/index.md), another take on Python + MapLibre GL JS.
