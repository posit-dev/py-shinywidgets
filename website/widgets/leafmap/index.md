---
title: leafmap
pagetitle: "leafmap in Shiny for Python"
decorator: render_leafmap
extra: shinywidgets[leafmap]
category: Maps & geospatial
upstream: https://leafmap.org
hero: img/gallery_aoi_workbench_after.webp
tagline: One high-level Python API for basemaps, vector/raster layers, legends, and split-panel maps in Shiny, on top of ipyleaflet, MapLibre, or kepler.gl.
accessors: [bounds, zoom, center, clicked, drawn_features]
description: "One high-level Python API for basemaps, vector/raster layers, legends, and split-panel maps in Shiny, on top of ipyleaflet, MapLibre, or kepler.gl."
image: "img/gallery_aoi_workbench_after.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: leafmap
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[leafmap](https://leafmap.org) is a high-level mapping API: one-line basemaps, vector and raster loaders that
handle reprojection and styling, split-panel comparisons, legends, and a drawing toolbar. One `add_*` vocabulary
works across [ipyleaflet](../ipyleaflet/index.md) (the default), MapLibre, and kepler.gl maps, and
`@render_leafmap` renders any of them.

![Elevation raster with two drawn AOI polygons, a zonal-stats table per polygon, and a bar chart of mean elevation by AOI](img/gallery_aoi_workbench_after.webp)

*Draw one or more AOIs over a raster and get zonal stats and a chart per polygon, live. [Try the
app](gallery/showcase_aoi_workbench.py).*

## Installation

```sh
pip install 'shinywidgets[leafmap]'
```

This installs leafmap and a plotly version compatible with its (optional) plotly backend. Two capabilities need
one more package each, installed separately because they pull in a fair number of transitive dependencies:

- **Local rasters / COGs** (`add_raster`, `add_cog_layer` on local files): `pip install 'leafmap[raster]'`, which
  adds [localtileserver](https://github.com/banesullivan/localtileserver) -- see
  [localtileserver](../localtileserver/index.md) for how shinywidgets serves its tiles in a deployed app.
- **kepler.gl backend**: `pip install keplergl`. Use a current keplergl -- older 0.3.x releases need extra
  manual dependencies to import.

## Quick start

A map, a satellite basemap, and a marker -- `leafmap.Map()` is an `ipyleaflet.Map` subclass, so it fills its card
like any other shinywidgets map output:

```{.python file="examples/01_quickstart.py"}
import leafmap
from shiny.express import ui
from shinywidgets import render_leafmap

ui.page_opts(title="leafmap quick start", fillable=True)


@render_leafmap
def map():
    m = leafmap.Map(center=(47.62, -122.33), zoom=11)
    m.add_basemap("Esri.WorldImagery")
    m.add_marker(location=(47.6062, -122.3321), tooltip="Seattle")
    return m
```

![Satellite basemap of Seattle with a single marker pin at the specified coordinates](img/01_quickstart.webp)

Notice the toolbar (wrench icon, top right) and the drawing controls (left side) -- leafmap adds these by default,
and they work out of the box: the wrench opens a basemap gallery and other tools, and the drawing toolbar is what
powers `drawn_features()`.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_aoi_workbench_after.webp) Draw AOIs for live zonal stats](gallery/showcase_aoi_workbench.py)
[![](img/gallery_choropleth_explorer.webp) A choropleth explorer template](gallery/template_choropleth_explorer.py)
[![](img/10_drawn_after.webp) Draw a region for a live histogram](examples/10_drawn_features_zonal.py)
[![](img/04_choropleth.webp) A one-call choropleth with a legend](examples/04_choropleth.py)
[![](img/05_raster_cog.webp) A local raster, served as map tiles](examples/05_raster_cog.py)
[![](img/06_split_map.webp) Compare two basemaps side by side](examples/06_split_map.py)
[![](img/09_clicked_after.webp) Click the map for a nearest-city detail](examples/09_clicked_detail.py)
[![](img/07_bounds_after.webp) Chart the cities currently in view](examples/07_bounds_viewport_chart.py)
[![](img/03_vector_data.webp) Hover a country for its details](examples/03_vector_data.py)
[![](img/12_inplace_after.webp) Fly to a city without rebuilding the map](examples/12_in_place_updates.py)
[![](img/11_maplibre_before.webp) Switch backends to MapLibre vector tiles](examples/11_maplibre_reactive_read.py)
[![](img/02_basemaps.webp) Swap basemaps from a 100+ provider catalog](examples/02_basemaps.py)
:::

## Map features

Each of the following is a plain leafmap convenience method -- nothing Shiny-specific yet; `render_leafmap` just
displays whatever `leafmap.Map` you build.

### Basemap catalog

`add_basemap(name)` looks up a tile provider by name from `leafmap.basemaps` (Esri, CartoDB, USGS, Stadia, NASA
GIBS, and more -- see `list(leafmap.basemaps)`) and swaps it in with one call; no XYZ URL or attribution string
to track down yourself.

```{.python file="examples/02_basemaps.py"}
import leafmap
from shiny.express import input, ui
from shinywidgets import render_leafmap

ui.page_opts(title="leafmap basemaps", fillable=True)

with ui.sidebar():
    # leafmap.basemaps has 100+ names from the xyzservices registry (Esri,
    # CartoDB, USGS, NASA GIBS, ...) -- add_basemap() looks one up by name
    ui.input_select(
        "basemap",
        "Basemap",
        [
            "Esri.WorldImagery",
            "OpenTopoMap",
            "Stadia.AlidadeSmoothDark",
            "USGS.USImageryTopo",
        ],
    )


@render_leafmap
def map():
    m = leafmap.Map(center=(36.1, -112.1), zoom=10)  # Grand Canyon
    m.add_basemap(input.basemap())
    return m
```

![Grand Canyon shown on Esri World Imagery, selectable from a basemap dropdown](img/02_basemaps.webp)

### Vector data with hover details

`add_gdf()` (a GeoPandas `GeoDataFrame`) and `add_geojson()` (a dict or URL) both take a `style_callback` for
per-feature styling and `info_mode="on_hover"` for an automatic tooltip built from every property -- the feature
inspector you'd otherwise hand-build with an ipyleaflet `GeoJSON` layer and a popup callback.

```{.python file="examples/03_vector_data.py"}
import leafmap
from shiny.express import ui
from shinywidgets import render_leafmap

COUNTRIES = "https://raw.githubusercontent.com/opengeos/leafmap/master/examples/data/countries.geojson"

ui.page_opts(title="leafmap vector data", fillable=True)


@render_leafmap
def map():
    m = leafmap.Map(center=(20, 0), zoom=2)
    m.add_basemap("CartoDB.Positron")
    # add_geojson/add_gdf take a style dict, a per-feature style_callback, and a
    # hover tooltip built from every property -- no manual GeoJSON layer wiring
    m.add_geojson(
        COUNTRIES,
        layer_name="Countries",
        style_callback=lambda feat: {
            "fillColor": "#2a9d8f"
            if feat["properties"]["CONTINENT"] == "Africa"
            else "#264653",
            "color": "white",
            "weight": 0.5,
            "fillOpacity": 0.6,
        },
        hover_style={"fillOpacity": 0.9, "weight": 2},
        info_mode="on_hover",
    )
    return m
```

![World map of country polygons, with Africa highlighted teal to show hover-triggered details](img/03_vector_data.webp)

### Choropleths in one call

`add_data()` classifies a numeric column (Quantiles, Equal Interval, Natural Breaks, ...), colors the layer, and
adds the legend -- the one-liner version of a `geopandas.GeoDataFrame.plot(column=...)` choropleth. It needs
[`mapclassify`](https://pysal.org/mapclassify/) installed for the classification step.

```{.python file="examples/04_choropleth.py"}
# Needs mapclassify for the classification scheme: `uv run --with mapclassify shiny run
# 04_choropleth.py` (or pip install mapclassify).
import leafmap
from shiny.express import ui
from shinywidgets import render_leafmap

COUNTRIES = "https://raw.githubusercontent.com/opengeos/leafmap/master/examples/data/countries.geojson"

ui.page_opts(title="leafmap choropleth", fillable=True)


@render_leafmap
def map():
    m = leafmap.Map(center=(20, 0), zoom=2)
    # add_data classifies a numeric column (here, Natural Earth's estimated GDP),
    # colors the layer, and adds the legend -- the one-liner version of a
    # geopandas .plot(column=...) choropleth
    m.add_data(
        COUNTRIES,
        column="GDP_MD_EST",
        scheme="Quantiles",
        k=6,
        cmap="YlGnBu",
        legend_title="GDP (million USD)",
        layer_name="GDP",
    )
    return m
```

![World choropleth shaded by GDP in six color classes, with a legend in the corner](img/04_choropleth.webp)

### Local rasters and COGs

`add_raster()` serves a local GeoTIFF (ideally a Cloud-Optimized GeoTIFF) as slippy-map tiles via localtileserver,
with band selection, a colormap, and value rescaling, all without you running a tile server yourself. Pass a
`str` path -- a `pathlib.Path` raises. shinywidgets automatically mounts a reverse proxy for
localtileserver's tiles, so this also works once the app is deployed; see
[localtileserver](../localtileserver/index.md) for that mechanism and `add_cog_layer()` for
remote, already-tiled COGs via a titiler endpoint instead of a local file.

```{.python file="examples/05_raster_cog.py"}
# A synthetic elevation raster is written to a local Cloud-Optimized GeoTIFF at
# startup; leafmap's add_raster() serves it with localtileserver, and
# shinywidgets' loopback proxy makes the tile requests work even when the app
# is deployed (see ../../localtileserver/guide.md). Needs leafmap's raster
# extra (pip install 'leafmap[raster]') plus rioxarray and scipy to generate
# the sample data: `uv run --with rioxarray,scipy shiny run 05_raster_cog.py`.
import tempfile
from pathlib import Path

import leafmap
import numpy as np
import rioxarray  # noqa: F401  (registers the .rio accessor)
import xarray as xr
from scipy.ndimage import zoom
from shiny.express import ui
from shinywidgets import render_leafmap


def make_terrain_cog(path: Path, n: int = 600) -> None:
    rng = np.random.default_rng(7)
    elev = np.zeros((n, n), dtype=np.float32)
    for octave in range(6):  # fBm: stack smoothed noise at doubling frequencies
        k = 3 * 2**octave
        elev += zoom(rng.normal(0, 1, (k, k)).astype(np.float32), n / k, order=3)[
            :n, :n
        ] * (400 / 2**octave)
    elev = np.clip(elev - elev.min(), 0, None)
    ys = np.linspace(47.75, 47.45, n)
    xs = np.linspace(-122.5, -122.15, n)
    da = xr.DataArray(elev, dims=("y", "x"), coords={"y": ys, "x": xs})
    da.rio.set_spatial_dims(x_dim="x", y_dim="y", inplace=True)
    da.rio.write_crs("EPSG:4326", inplace=True)
    da.rio.to_raster(path, driver="COG", compress="deflate")


COG = Path(tempfile.gettempdir()) / "shinywidgets_leafmap_terrain.tif"
if not COG.exists():
    make_terrain_cog(COG)

ui.page_opts(title="leafmap local raster", fillable=True)


@render_leafmap
def map():
    m = leafmap.Map(center=(47.6, -122.33), zoom=12)
    # zoom_to_layer=False keeps the view above; True (the default) refits to
    # the raster's bounds, which is usually what you want for a first render
    m.add_raster(
        str(COG), colormap="terrain", layer_name="Elevation", zoom_to_layer=False
    )
    return m
```

![Local GeoTIFF elevation raster served as map tiles, colored with a green-to-blue terrain colormap](img/05_raster_cog.webp)

### Split-panel comparisons

`split_map()` divides the existing map into two synced, draggable panes -- before/after imagery, two basemaps, or
two time periods -- with no second widget to manage.

```{.python file="examples/06_split_map.py"}
import leafmap
from shiny.express import ui
from shinywidgets import render_leafmap

ui.page_opts(title="leafmap split map", fillable=True)


@render_leafmap
def map():
    m = leafmap.Map(center=(37.75, -119.58), zoom=11)  # Yosemite Valley
    # split_map() divides the existing map into two synced panes with a
    # draggable divider -- handy for before/after imagery or basemap compares
    m.split_map(
        left_layer="Esri.WorldImagery",
        right_layer="USGS.USTopo",
        left_label="Satellite",
        right_label="USGS Topo",
    )
    return m
```

![Split map comparing satellite imagery on the left to a USGS topo basemap on the right, with a draggable divider](img/06_split_map.webp)

leafmap also has `add_legend()`/`add_colorbar()` for bespoke (non-choropleth) legends, and `add_time_slider()`/
`add_gdf_time_slider()` for animating a sequence of layers.

## Reacting to interaction

Every `@render_leafmap` output has accessors -- methods that report what the user did to the live map, the same
way `input.my_slider()` reads a control. Call one from any reactive context, and that context re-runs whenever
the user does it again. These five exist only on leafmap's default (ipyleaflet) backend.

### Click for details

A click anywhere on the map (not on a marker -- marker clicks don't bubble up) updates `clicked()`, and the value
is kept across a re-render until the user clicks the new map -- so a detail card like the one below doesn't flash
back to empty just because something else on the page re-rendered the map. Pair it with your own nearest-neighbor
lookup for a "click the map, see the nearest thing" pattern:

```{.python file="examples/09_clicked_detail.py"}
# Needs pandas: `uv run --with pandas shiny run 09_clicked_detail.py`.
import leafmap
import numpy as np
import pandas as pd
from shiny import req
from shiny.express import render, ui
from shinywidgets import render_leafmap

CITIES = pd.read_csv(
    "https://raw.githubusercontent.com/opengeos/leafmap/master/examples/data/world_cities.csv"
)

ui.page_opts(title="Click a city", fillable=True)

with ui.layout_columns(col_widths=(9, 3)):

    @render_leafmap
    def map():
        m = leafmap.Map(center=(20, 0), zoom=2)
        m.add_points_from_xy(CITIES, x="longitude", y="latitude", layer_name="Cities")
        return m

    with ui.card():
        ui.card_header("Nearest city to your last click")

        @render.express
        def detail():
            clicked = map.clicked()
            # req() returns its argument, and render.express treats every bare
            # top-level expression as UI, so assign it rather than leave it bare
            clicked = req(clicked)  # None until the first click
            lat, lng = clicked["coordinates"]
            d2 = (CITIES.latitude - lat) ** 2 + (CITIES.longitude - lng) ** 2
            city = CITIES.loc[np.argmin(d2)]
            ui.markdown(f"**{city['name']}**")
            ui.div(f"Population: {city['pop_max']:,}")
            ui.div(f"({lat:.2f}, {lng:.2f})")
```

![Nothing clicked yet](img/09_clicked_before.webp){fig-alt="World map of cities as colored bubbles, with an empty detail panel before any click"}
![Thunder Bay selected](img/09_clicked_after.webp){fig-alt="Thunder Bay's name, population of 99,334, and coordinates shown in the detail panel after a click near it"}

## Updating in place

Setting traits on the live `.widget` -- rather than re-running the render function -- keeps the map's current
view, any shapes the user has drawn, and every other layer exactly as they were; a re-render builds a brand-new
JS map and resets all of that. Reach for in-place updates whenever an input should tweak the existing map rather
than replace it:

```{.python file="examples/12_in_place_updates.py"}
import leafmap
from shiny import reactive, req
from shiny.express import input, ui
from shinywidgets import render_leafmap

CITIES = {
    "Seattle": (47.6062, -122.3321),
    "Portland": (45.5152, -122.6784),
    "Vancouver": (49.2827, -123.1207),
}

ui.page_opts(title="Updating leafmap in place", fillable=True)

with ui.sidebar():
    ui.input_select("city", "Fly to", list(CITIES))
    ui.input_slider("opacity", "Basemap opacity", 0, 1, value=1, step=0.1)


@render_leafmap
def map():
    m = leafmap.Map(center=(47.6, -122.33), zoom=9)
    m.add_basemap("Esri.WorldImagery", show=True)
    return m


# Re-rendering here would rebuild the whole map (new JS widget, reset zoom and
# any user edits); setting traits on the live .widget instead keeps the
# camera, drawn shapes, and everything else the user already has on screen
@reactive.effect
def _fly_to():
    m = map.widget
    req(m)
    lat, lng = CITIES[input.city()]
    m.center = (lat, lng)
    m.zoom = 11


@reactive.effect
def _set_opacity():
    m = map.widget
    req(m)
    m.layers[-1].opacity = input.opacity()
```

![Seattle](img/12_inplace_before.webp){fig-alt="Satellite map centered on Seattle, with a 'Fly to' city dropdown and basemap opacity slider"}
![Flew to Vancouver](img/12_inplace_after.webp){fig-alt="Same map flown to Vancouver after selecting it from the dropdown, with the toolbar and opacity slider unchanged"}

Selecting a different city flies the *same* map there -- the draw toolbar, any drawn shapes, and layers are all
untouched, unlike a re-render which would hand the browser a fresh widget.

## Linking widgets

### Map viewport drives a chart

The map's visible area is reactive state: pan or zoom, and anything reading `bounds()` recomputes. Here, a bar
chart tracks the most populous cities currently on screen.

```{.python file="examples/07_bounds_viewport_chart.py"}
# Needs: pip install 'shinywidgets[leafmap,plotly]' pandas, or
# `uv run --with pandas,plotly shiny run 07_bounds_viewport_chart.py`.
import leafmap
import pandas as pd
import plotly.express as px
from shiny.express import ui
from shinywidgets import render_leafmap, render_plotly

CITIES = pd.read_csv(
    "https://raw.githubusercontent.com/opengeos/leafmap/master/examples/data/world_cities.csv"
)

ui.page_opts(title="Map viewport drives a chart", fillable=True)

with ui.layout_columns(col_widths=(7, 5)):

    @render_leafmap
    def map():
        m = leafmap.Map(center=(20, 0), zoom=2)
        m.add_points_from_xy(
            CITIES,
            x="longitude",
            y="latitude",
            layer_name="Cities",
            max_cluster_radius=40,
        )
        return m

    @render_plotly
    def top_cities():
        # map.bounds() is ((south, west), (north, east)); it cancels (renders
        # nothing) until the browser first reports a viewport
        (south, west), (north, east) = map.bounds()
        in_view = CITIES[
            CITIES.latitude.between(south, north) & CITIES.longitude.between(west, east)
        ].nlargest(10, "pop_max")
        return px.bar(
            in_view.sort_values("pop_max"),
            x="pop_max",
            y="name",
            orientation="h",
            title=f"Largest cities in view ({len(in_view)} shown)",
        )
```

Zoomed out, the world's biggest cities lead the chart; zoom into a region and the chart narrows to what's visible:

![World view](img/07_bounds_before.webp){fig-alt="World map of cities zoomed out, with a bar chart of the 10 largest cities currently in view led by New York and Mexico City"}
![Zoomed to Northern Europe](img/07_bounds_after.webp){fig-alt="The same map zoomed into Northern Europe, with the bar chart now showing the largest cities visible in that region."}

### AOI zonal stats

This is where leafmap's default `DrawControl` (on every map, no setup) becomes a real tool: draw an AOI, clip a
raster to it, and report zonal statistics -- a common step in GIS analyst work.

```{.python file="examples/10_drawn_features_zonal.py"}
# Needs leafmap's raster extra (pip install 'leafmap[raster]') plus rioxarray,
# scipy, and shapely for the synthetic raster and the AOI clip: `uv run --with
# rioxarray,scipy,shapely,plotly shiny run 10_drawn_features_zonal.py`.
import tempfile
from pathlib import Path

import leafmap
import numpy as np
import plotly.express as px
import rioxarray  # noqa: F401  (registers the .rio accessor)
import shapely.geometry
import xarray as xr
from scipy.ndimage import zoom
from shiny import reactive, req
from shiny.express import render, ui
from shinywidgets import render_leafmap, render_plotly


def make_terrain_cog(path: Path, n: int = 600) -> None:
    rng = np.random.default_rng(7)
    elev = np.zeros((n, n), dtype=np.float32)
    for octave in range(6):
        k = 3 * 2**octave
        elev += zoom(rng.normal(0, 1, (k, k)).astype(np.float32), n / k, order=3)[
            :n, :n
        ] * (400 / 2**octave)
    elev = np.clip(elev - elev.min(), 0, None)
    ys = np.linspace(47.75, 47.45, n)
    xs = np.linspace(-122.5, -122.15, n)
    da = xr.DataArray(elev, dims=("y", "x"), coords={"y": ys, "x": xs})
    da.rio.set_spatial_dims(x_dim="x", y_dim="y", inplace=True)
    da.rio.write_crs("EPSG:4326", inplace=True)
    da.rio.to_raster(path, driver="COG", compress="deflate")


COG = Path(tempfile.gettempdir()) / "shinywidgets_leafmap_terrain.tif"
if not COG.exists():
    make_terrain_cog(COG)
ELEVATION = rioxarray.open_rasterio(COG).squeeze("band", drop=True)

ui.page_opts(title="Draw an AOI, see zonal stats", fillable=True)

with ui.layout_columns(col_widths=(8, 4)):

    @render_leafmap
    def map():
        m = leafmap.Map(center=(47.6, -122.33), zoom=12)
        m.add_raster(
            str(COG), colormap="terrain", layer_name="Elevation", zoom_to_layer=False
        )
        return m

    with ui.card():
        ui.card_header("Elevation inside the drawn area")

        @reactive.calc
        def clipped():
            # drawn_features() is a list of GeoJSON Features: the AOI to clip to
            features = map.drawn_features()
            req(features)
            geom = shapely.geometry.shape(features[-1]["geometry"])
            return ELEVATION.rio.clip([geom.__geo_interface__], "EPSG:4326")

        @render.express
        def stats():
            data = clipped()
            ui.div(f"mean: {float(data.mean()):.0f} m")
            ui.div(f"min: {float(data.min()):.0f} m -- max: {float(data.max()):.0f} m")
            ui.div(f"{data.size} pixels in the drawn area")

        @render_plotly
        def hist():
            return px.histogram(
                clipped().values.ravel(), nbins=30, labels={"value": "elevation (m)"}
            )
```

![No AOI drawn yet](img/10_drawn_before.webp){fig-alt="A map of a colored elevation raster in greens, yellows, and browns with a drawing toolbar, beside an empty 'Elevation inside the drawn area' card."}
![AOI drawn, stats computed](img/10_drawn_after.webp){fig-alt="The same map after drawing an area of interest, with the card now reporting zonal elevation statistics for the drawn area."}

A polished version of this workbench, extended to multiple AOIs and raster bands, is in the
[gallery](../../gallery/showcases/aoi-workbench/index.md).

## Accessor reference

These five accessors exist on the **ipyleaflet backend only** (`leafmap.Map()`, the default) -- the exact same
code [ipyleaflet](../ipyleaflet/index.md) documents, since leafmap's default backend *is* an `ipyleaflet.Map`.
Every accessor attaches the moment the map renders and records what the user does whether or not anything has
read it yet -- a click, pan, or drawn shape that happens before the first read still shows up in it.

| Accessor | Returns | Before any interaction | Across re-render | Rate policy |
|---|---|---|---|---|
| `bounds()` | `((south, west), (north, east))` | Cancels (no output) until the browser's first report | Re-seeded; cancels again until the new map reports | Not rate-limited |
| `zoom()` | `float` | Seeded (the map's own `.zoom`) | Re-seeded from the new map | Not rate-limited |
| `center()` | `[lat, lng]` | Seeded (the map's own `.center`) | Re-seeded from the new map | Not rate-limited |
| `clicked()` | `{"coordinates": [lat, lng], ...}` or `None` | `None` until the first click | Kept until the user clicks the new map | Not rate-limited |
| `drawn_features()` | `list[GeoJSON Feature]` | `[]` until something is drawn | Re-seeded (`[]` for a fresh `DrawControl`) | Not rate-limited |

Coordinates are `[lat, lng]` throughout, matching ipyleaflet (lonboard and the maplibre backend below use
`(lng, lat)`). None of the five accessors are rate-limited by default, and none benefit from `rate_policy`/
`rate_delay` either -- each only fires once per completed gesture. You would still reach for `rate_policy`/
`rate_delay` on a `reactive_read()` of a trait that streams many updates per gesture, such as a raw marker's
`location` while it's being dragged -- see [ipyleaflet](../ipyleaflet/index.md) for that example. `bounds()`/
`zoom()`/`center()`/`drawn_features()` describe the map's own state, so a re-render re-seeds them from the fresh
map; `clicked()` is something the *user* did, not something the map owns, so it's kept until the user clicks the
new map.

### `zoom()` and `center()`

Both read instantly and update on every pan/zoom gesture, or whenever Python sets `.zoom`/`.center` on `.widget`:

```{.python file="examples/08_zoom_center.py"}
import leafmap
from shiny.express import render, ui
from shinywidgets import render_leafmap

ui.page_opts(title="leafmap zoom() and center()", fillable=True)

with ui.layout_columns(col_widths=(9, 3)):

    @render_leafmap
    def map():
        m = leafmap.Map(center=(47.62, -122.33), zoom=11)
        m.add_basemap("OpenTopoMap")
        return m

    with ui.card():
        ui.card_header("Live camera")

        @render.code
        def camera():
            # Both fire on every pan/zoom gesture and whenever Python sets
            # map.widget.zoom/center; neither is rate-limited
            lat, lng = map.center()
            return f"zoom:   {map.zoom():.1f}\ncenter: ({lat:.3f}, {lng:.3f})"
```

![Map of Seattle with a live camera panel reporting the current zoom level and center coordinates](img/08_zoom_center.webp)

### Other backends

On `leafmap.maplibregl.Map`, read `view_state` (center/zoom/bounds/bearing/pitch) and `clicked`
(`{"lng": ..., "lat": ...}`) with `map.read(...)` instead of the five accessors above, which raise a `TypeError`
naming the right trait if you call them on this backend (the same error `drawn_features()` raises on a map with
no `DrawControl`). `map.read("view_state")` is preferred over `reactive_read(map.widget, "view_state")` here:
`map.widget` *is* this output's own rendered widget, so `read()` applies the renderer's rate-limit kwargs the
same way and needs no import of `reactive_read`:

```{.python file="examples/11_maplibre_reactive_read.py"}
import leafmap.maplibregl as lmgl
from shiny import req
from shiny.express import render, ui
from shinywidgets import render_leafmap

ui.page_opts(title="leafmap's maplibre backend", fillable=True)

with ui.layout_columns(col_widths=(9, 3)):

    @render_leafmap
    def map():
        return lmgl.Map(center=(-122.42, 37.77), zoom=11, style="positron")

    with ui.card():
        ui.card_header("map.read(), not accessors")

        @render.code
        def view_state():
            # This backend isn't an ipyleaflet.Map, so map.zoom()/map.bounds()/etc.
            # raise TypeError; read maplibre's own traits with map.read()
            vs = map.read("view_state")
            req(vs)  # {} until the browser's first moveend/zoomend
            c = vs["center"]
            return (
                f"center: ({c['lng']:.3f}, {c['lat']:.3f})\n"
                f"zoom:   {vs['zoom']:.1f}\n"
                f"bearing/pitch: {vs['bearing']:.0f}, {vs['pitch']:.0f}"
            )

        @render.code
        def accessor_error():
            try:
                map.zoom()
            except TypeError as e:
                return f"map.zoom() raises:\n{e}"
```

![San Francisco on leafmap's MapLibre backend, with a panel reading view state via map.read() and showing map.zoom() raising a TypeError](img/11_maplibre_before.webp)

On the kepler.gl backend (`leafmap.kepler.Map`), read `map.read("config")` -- but note leafmap nests kepler's
own config one level down (`config["config"]["mapState"]`, not `config["mapState"]`). The plotly backend
(`leafmap.plotlymap.Map`) is already a `go.FigureWidget`; read its state the way [plotly](../plotly/index.md)
describes (e.g., `layout.mapbox.center`).

## Tuning accessors

### Reading on demand

Because every accessor attaches at render, a button (or a download handler, or a chat/LLM tool callback) can
read `center()`/`zoom()`/`drawn_features()` with no warm-up -- nothing else in the app needs to keep reading them
to keep them live:

```{.python file="examples/14_read_on_demand.py"}
import leafmap
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_leafmap

ui.page_opts(title="Save the current view on demand", fillable=True)

# Every accessor attaches when the map renders, so this button's reads see
# the user's latest pan or drawn shape with no warm-up read elsewhere in
# the app keeping bounds()/drawn_features() "live" first.
saved = reactive.value([])

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():
        ui.input_action_button("save", "Save current view", class_="mb-2")

        @render_leafmap
        def map():
            m = leafmap.Map(center=(47.62, -122.33), zoom=11)
            m.add_basemap("Esri.WorldImagery")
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

![No views saved yet](img/14_read_on_demand_before.webp){fig-alt="A satellite map of a coastal city with a drawing toolbar, under a 'Save current view' button and beside a 'Saved views' card prompting you to pan, draw a shape, and save."}
![View saved after drawing a shape](img/14_read_on_demand_after.webp){fig-alt="The same app after panning, drawing a triangle, and clicking Save, with the 'Saved views' card now listing an entry with the map's center, zoom, and one shape."}

Pan the map, draw a triangle with the default toolbar's polygon tool, click Save once -- the saved
entry has the panned-to center, the current zoom, and `shapes=1`, with nothing else in the app subscribed to
`center()`/`zoom()`/`drawn_features()`.

### Rate limiting

None of the five ipyleaflet-backend accessors need `rate_policy`/`rate_delay` -- each fires once per completed
gesture, not continuously during one. You would reach for them on a `reactive_read()` of a trait that streams
many updates per gesture instead (a dragged marker's `location`, for example); see
[ipyleaflet](../ipyleaflet/index.md) for that pattern, which carries over unchanged to leafmap's ipyleaflet
backend.

### `.read()`

`map.read(...)` reads any trait by name, applying the renderer's rate-limit kwargs the same way the five
accessors do. On the ipyleaflet backend, prefer the accessors above; `.read()` is how you read state on the
other three backends, as [Other backends](#other-backends) shows.

## Large data

leafmap's large-data story depends entirely on which backend `Map()` builds, since leafmap itself adds no
rendering of its own on top. The default ipyleaflet backend inherits
[ipyleaflet's limits](../ipyleaflet/index.md) -- no large-data mode beyond marker clustering, full data
sent to the browser otherwise. Switching to `leafmap.maplibregl.Map` gets MapLibre's vector tiles and deck.gl
layers, the GPU-in-browser approach -- see [maplibre](../maplibre/index.md). For rasters,
[`add_raster()`/`add_cog_layer()`](#local-rasters-and-cogs) (shown above) serve only the tiles
the viewport actually requests via localtileserver, the "only send what's visible" approach -- see
[localtileserver](../localtileserver/index.md) for how that's verified. See the
[Large data & performance article](../../guide/performance/index.md#three-approaches-to-large-data) for the
general picture.

## Layout and sizing

leafmap's 600px default height, on whichever backend sets it (`Layout.height` for ipyleaflet, `height` for
maplibre, `layout.height` for plotly), is treated as unset: the map fills its card by default, in both a
`fillable=True` page and inside a non-filling one. An explicit height -- `leafmap.Map(height=400)`,
`Layout(height="300px")`, or `render_leafmap(height="220px")` -- is respected instead.

```{.python file="examples/13_layout_sizing.py"}
import leafmap
from shiny.express import ui
from shinywidgets import render_leafmap

ui.page_opts(title="leafmap layout and sizing", fillable=True)

with ui.layout_columns(col_widths=(6, 6)):
    with ui.card(full_screen=True):
        ui.card_header("Default: fills the card")

        @render_leafmap
        def fills():
            # leafmap.Map() defaults to a 600px Layout.height; render_leafmap
            # treats that default as unset and fills the card instead
            return leafmap.Map(center=(47.6, -122.33), zoom=10)

    with ui.card():
        ui.card_header('render_leafmap(height="220px")')

        @render_leafmap(height="220px")
        def fixed():
            return leafmap.Map(center=(47.6, -122.33), zoom=10)
```

![Two Seattle maps side by side: one filling its card by default, the other fixed to a 220px height](img/13_layout_sizing.webp)

A short explicit height clips leafmap's own draw toolbar if it's shorter than the toolbar's full button stack
(visible on the right map above, which only shows a few tools) -- a tradeoff of a very small fixed height, not a
bug. This fill/explicit-height behavior is identical across all four widget backends and matches
[ipyleaflet](../ipyleaflet/index.md)'s own layout section.

## Gotchas

- `add_data()`'s choropleth classification needs `mapclassify` installed separately -- it's not pulled in by
  `shinywidgets[leafmap]` or leafmap's base install, and the import error only appears at render time.
- Stacking two "fill" outputs (a `@render.data_frame` and a `@render_plotly`/`@render_leafmap`, say) in one
  `ui.card()` without giving one an explicit height can leave the second permanently invisible. Give the
  non-growing element a fixed height (`render.DataGrid(..., height="200px")`) so the other has room to fill; see
  the AOI workbench gallery app for a worked fix.
- kepler.gl and maplibre can't share one page: each bundles its own copy of luma.gl, and the two clash, leaving
  the kepler map blank. Keep them on separate pages.

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use leafmap:

::: {#gallery-apps}
:::

## Learn more

- [leafmap documentation](https://leafmap.org) and its [example notebooks](https://leafmap.org/notebooks/intro/)
- [leafmap API reference](https://leafmap.org/leafmap/) (per-backend method docs)
- Related guides: [ipyleaflet](../ipyleaflet/index.md) for the default backend's own layer/control API with no
  leafmap wrapper; [maplibre](../maplibre/index.md) for vector tiles, globe projection, and deck.gl layers via
  `leafmap.maplibregl.Map.add_deck_layers()`, without the wrapper; [localtileserver](../localtileserver/index.md)
  for how local raster tiles reach a deployed app; [plotly](../plotly/index.md) for the plotly backend's own
  accessors and `reactive_read()` traits.
