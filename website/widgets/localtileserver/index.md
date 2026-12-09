---
title: localtileserver
pagetitle: "localtileserver in Shiny for Python"
decorator: render_ipyleaflet / render_leafmap
extra: shinywidgets[ipyleaflet]
category: Maps & geospatial
upstream: https://localtileserver.banesullivan.com
hero: img/01_quickstart.webp
tagline: Turn a local GeoTIFF or COG into pan/zoom-able slippy-map tiles, served from your own Shiny process -- no tile service, no upload, and it works deployed.
accessors: []
description: "Turn a local GeoTIFF or COG into pan/zoom-able slippy-map tiles, served from your own Shiny process -- no tile service, no upload, and it works deployed."
image: "img/01_quickstart.webp"
---

[localtileserver](https://localtileserver.banesullivan.com) puts raster data -- elevation, imagery, a
scientific grid -- on a map, with band selection, colormaps, and value rescaling, and without converting it to
vector tiles. It builds an ordinary ipyleaflet tile layer, so it works with
[`@render_ipyleaflet`](../ipyleaflet/index.md) or [`@render_leafmap`](../leafmap/index.md) like any other layer.

![Aerial RGB survey of Exuma, Bahamas, rendered as a rotated rectangular raster of map tiles over open water and small islands](img/01_quickstart.webp)

*A 1999 aerial survey of Exuma, Bahamas, rendered from a sample raster bundled with the package.
[Try the app](examples/01_quickstart.py).*

## Installation

```sh
pip install 'shinywidgets[ipyleaflet]' 'localtileserver>=1.0.0'
```

localtileserver 1.0 or later is required for tiles to work in a deployed app.

## Quick start

A `TileClient` wraps a raster; `get_leaflet_tile_layer()` turns it into a layer you add to an ordinary
`ipyleaflet.Map`. This example uses `localtileserver.examples.get_bahamas()`, a 1999 aerial RGB survey of Exuma
shipped inside the package itself, so it needs no network and no sample data of your own:

```{.python file="examples/01_quickstart.py"}
# Bundled real RGB imagery (no network needed): a 1999 aerial survey of
# Exuma, Bahamas, shipped inside the localtileserver package itself.
import ipyleaflet as L
from localtileserver import TileClient, examples, get_leaflet_tile_layer
from shiny.express import ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="localtileserver quickstart", fillable=True)

# Create the TileClient at module scope, never inside a render: the first
# open takes a few seconds, later layers on the same server are fast.
client: TileClient = examples.get_bahamas()

with ui.card():

    @render_ipyleaflet
    def map():
        m = L.Map(center=client.center(), zoom=9)
        m.add(get_leaflet_tile_layer(client))
        return m
```

![Exuma, Bahamas aerial raster tiled onto an ipyleaflet map, its rotated rectangular footprint visible against the surrounding basemap](img/01_quickstart.webp)

For your own data, `TileClient("path/to/raster.tif")` and `TileClient("https://.../raster.tif")` work the same
way -- the latter streams over GDAL's `/vsicurl/`, so only the tiles your users actually view are fetched.
Create the client once at module scope, as above;
inside a render function it would re-open the file on every re-render. `localtileserver.examples` ships several more sample rasters (`get_san_francisco()`,
`get_co_elevation()`, `get_elevation()`, `get_landsat()`, `get_oam2()`, among others) if you want to try the
examples below with real data before pointing at your own.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_raster_explorer.webp) Click, draw, and restyle one raster](gallery/showcase_raster_explorer.py)
[![](img/gallery_template_raster_viewer.webp) A starting template for your own raster](gallery/template_raster_viewer.py)
[![](img/04_draw_after.webp) Draw a region for a live histogram](examples/04_draw_zonal_stats.py)
[![](img/03_click_after.webp) Click to sample elevation at a point](examples/03_click_sample.py)
[![](img/02_restyle_after.webp) Restyle band, colormap, and range in place](examples/02_restyle.py)
:::

## Reacting to interaction

localtileserver has no accessors of its own. Reactivity comes from
[ipyleaflet's accessors](../ipyleaflet/index.md#accessor-reference) on the renderer, combined with `TileClient`
methods that turn a click or a drawn shape into a question about the raster.

### Click to sample a point

`clicked()` gives you a coordinate; `client.point(lon, lat)` samples the raster there directly, server-side --
not the (possibly colormapped and rescaled) pixel the browser happens to be showing. This example samples a
USGS 1m elevation DEM over a slice of the Colorado Rockies:

```{.python file="examples/03_click_sample.py"}
# Public COG over the network: a USGS 1m DEM of a slice of the Colorado
# Rockies, served from a public bucket via /vsicurl/.
import ipyleaflet as L
from localtileserver import TileClient, examples, get_leaflet_tile_layer
from shiny.express import render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Click to sample the raster", fillable=True)

client: TileClient = examples.get_co_elevation()
STATS = client.statistics()["b1"]

with ui.layout_columns(col_widths=[8, 4]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=client.center(), zoom=14)
            m.add(get_leaflet_tile_layer(client, colormap="terrain", vmin=STATS["min"], vmax=STATS["max"]))
            return m

    with ui.card():
        ui.card_header("Elevation at your last click")

        @render.ui
        def elevation():
            c = map.clicked()
            if c is None:
                return "Click the map to sample the DEM there."
            lat, lng = c["coordinates"]
            # Sampled server-side, straight from the source raster -- not from
            # the (possibly rescaled/colormapped) tile the browser is showing
            value = client.point(lng, lat).array[0]
            return ui.div(
                ui.h5(f"{value:.0f} m"),
                f"at {lat:.4f}, {lng:.4f}",
            )
```

![Before clicking](img/03_click_before.webp){fig-alt="Map over a Colorado mountain area with the side panel prompting 'Click the map to sample the DEM there'"}
![Elevation at the clicked point](img/03_click_after.webp){fig-alt="The same map over the Colorado mountains after clicking a point, with the side panel now showing the elevation sampled at that spot"}

`client.point()` returns a `PointData`; `.array` is the per-band value at that coordinate -- index `[0]` for a
single-band DEM, or keep the whole array for an RGB raster.

ipyleaflet's `bounds()` is useful here too, for recomputing `client.statistics()` or a summary chart over
only the visible extent.

## Updating in place

Style lives in the tile URL, so restyling a layer is just reassigning its `url`. This example drives band, colormap, and a `vmin`/`vmax` range from sidebar inputs, over a public NAIP aerial COG of
San Francisco Bay served via `/vsicurl/`:

```{.python file="examples/02_restyle.py"}
# Public COG over the network: NAIP aerial imagery of San Francisco Bay,
# served from a public bucket via /vsicurl/ (first open takes a few seconds).
import ipyleaflet as L
from localtileserver import TileClient, examples, get_leaflet_tile_layer
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_ipyleaflet

ui.page_opts(title="Restyle in place", fillable=True)

client: TileClient = examples.get_san_francisco()
BANDS = {"Red (b1)": [1], "Green (b2)": [2], "Blue (b3)": [3], "True color": [1, 2, 3]}
COLORMAPS = ["greys", "viridis", "magma", "terrain"]

render_count = reactive.value(0)

with ui.sidebar():
    ui.input_select("band", "Band", list(BANDS), selected="True color")
    ui.input_select("colormap", "Colormap (single band only)", COLORMAPS)
    ui.input_slider("range", "Value range (vmin/vmax)", 0, 255, value=[0, 255])

    @render.code
    def renders():
        return f"map() has rendered {render_count()} time(s)"

with ui.card():

    @render_ipyleaflet
    def map():
        with reactive.isolate():
            render_count.set(render_count() + 1)
        m = L.Map(center=client.center(), zoom=13)
        m.add(get_leaflet_tile_layer(client, indexes=[1, 2, 3]))
        return m


@reactive.effect
def _restyle():
    indexes = BANDS[input.band()]
    kwargs = {} if len(indexes) > 1 else {"colormap": input.colormap()}
    url = client.get_tile_url(
        indexes=indexes,
        vmin=input.range()[0],
        vmax=input.range()[1],
        client=True,
        **kwargs,
    )
    map.widget.layers[1].url = url
```

![True color, full range](img/02_restyle_before.webp){fig-alt="An aerial true-color map of San Francisco beside a sidebar with Band set to True color, Colormap greys, and a Value range slider spanning 0 to 255"}
![One band, magma, narrowed range](img/02_restyle_after.webp){fig-alt="The same San Francisco map restyled to show a single band in the magma colormap with a narrowed value range, at the same pan and zoom"}

The sidebar counts calls to `map()`: changing the band, colormap, or range leaves it at 1, so the map keeps its
pan and zoom while the tiles change. Pass `client=True` to `get_tile_url()`; the default returns a URL only the
server can reach.

Colormap names are [rio-tiler colormaps](https://cogeotiff.github.io/rio-tiler/colormap/), lowercase
(`"terrain"`, `"magma"`), and apply to a single band only. An invalid name raises inside the effect and ends
the session, so validate user-facing choices against `rio_tiler.colormap.cmap.list()`.

Re-render instead when the number or structure of layers changes. See
[Updating in place](../../guide/updating-in-place/index.md) for the general pattern.

## Linking widgets

`drawn_features()` returns GeoJSON; `client.feature(geometry, indexes=..., encoding="npy")` crops the raster to
that geometry and returns a raw NumPy array -- the last band is always a 0/255 validity mask marking which
pixels actually fall inside the (possibly non-rectangular) shape, so mask it out before computing statistics.
Here, drawing a shape on the map recomputes a histogram in a second, separate widget:

```{.python file="examples/04_draw_zonal_stats.py"}
# Bundled real RGB imagery (no network needed): a 1999 aerial survey of
# Exuma, Bahamas, shipped inside the localtileserver package itself.
import io

import ipyleaflet as L
import numpy as np
import plotly.express as px
from localtileserver import TileClient, examples, get_leaflet_tile_layer
from shiny.express import render, ui
from shinywidgets import render_ipyleaflet, render_plotly

ui.page_opts(title="Draw a region, compute zonal stats", fillable=True)

client: TileClient = examples.get_bahamas()

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card():

        @render_ipyleaflet
        def map():
            m = L.Map(center=client.center(), zoom=11)
            m.add(get_leaflet_tile_layer(client))
            m.add(L.DrawControl(rectangle={"shapeOptions": {}}, polygon={}, circle={}, polyline={}, marker={}))
            return m

    with ui.card(full_screen=True):
        ui.card_header("Band 1 (red) histogram inside the drawn shape")

        @render_plotly
        def hist():
            feats = map.drawn_features()  # [] until something is drawn
            if not feats:
                return px.histogram()
            # client.feature() takes GeoJSON straight from drawn_features() --
            # no CRS conversion needed, unlike client.part()'s bbox (see Gotchas)
            raw = client.feature(feats[-1]["geometry"], indexes=[1], encoding="npy")
            band, mask = np.load(io.BytesIO(raw))
            values = band[mask > 0]  # drop pixels outside the (non-rectangular) shape
            return px.histogram(values, nbins=40, labels={"value": "pixel value (band 1)"})
```

![Before drawing](img/04_draw_before.webp){fig-alt="Bahamas raster map with drawing tools enabled and an empty band-1 histogram beside it, before anything is drawn"}
![Box drawn over the reef](img/04_draw_after.webp){fig-alt="The same Bahamas raster map with a box drawn over the reef, and the band-1 histogram beside it now filled in for the pixels inside the box"}

`hist` re-renders on purpose: each new shape holds a different number of pixels. Polygons and circles work
too; `client.feature()` crops to the shape itself, not its bounding box.

## Large data

Raster data never leaves the server: only the tiles the current view needs are read and sent, however large
the source, and a remote COG is never downloaded in full. The limit is how fast each tile is generated, which
COG overviews keep bounded even for country-scale rasters. See the
[Large data & performance article](../../guide/performance/index.md#three-approaches-to-large-data) for the
other two approaches, used by widgets that render discrete points or polygons rather than a continuous raster.

## Deployment

An app that shows localtileserver layers works when deployed, to Posit Connect, shinyapps.io, or any other
server, including under a sub-path, with no extra setup. That includes URLs your own code builds with
`client.get_tile_url()`. Requests through the app reach only the rasters your app has rendered; requests for any
other file or URL are refused. The tile server's own port has no such guard, so keep it private (it listens
only on `127.0.0.1` by default). Set `SHINYWIDGETS_LOOPBACK_PROXY_DISABLE=1` to opt out.

## Gotchas

- `client.part(bbox)` reads the bbox in the raster's own CRS unless you pass `bounds_crs="EPSG:4326"`, even
  though `client.bounds()` and `client.center()` return lon/lat. Without it, a lon/lat bbox silently returns a
  tiny, meaningless crop. `client.feature()` takes GeoJSON, which is always lon/lat, which is why the drawing
  example uses it.

## Learn more

- [localtileserver documentation](https://localtileserver.banesullivan.com)
- [rio-tiler colormap reference](https://cogeotiff.github.io/rio-tiler/colormap/) (names, all lowercase)
- [ipyleaflet](../ipyleaflet/index.md): the map and accessors this guide builds on.
- [leafmap](../leafmap/index.md): its `add_raster()` is localtileserver behind a one-line API.
- [lonboard](../lonboard/index.md): for vector data (points, lines, polygons).
