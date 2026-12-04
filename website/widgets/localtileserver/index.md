---
title: localtileserver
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

[localtileserver](https://localtileserver.banesullivan.com) turns a local raster -- a GeoTIFF, a
Cloud-Optimized GeoTIFF (COG), or a remote one reachable by URL -- into an XYZ tile server running in your own
process. Give it a file, get back a `TileClient` that hands any Leaflet-style map a `{z}/{x}/{y}` tile URL,
with band selection, colormaps, value rescaling, and band math expressed as query parameters. There's no
dedicated `@render_localtileserver`: the client builds an ordinary `ipyleaflet.TileLayer`, so it rides on
[`@render_ipyleaflet`](../ipyleaflet/index.md) or [`@render_leafmap`](../leafmap/index.md) like any other layer.

![hero](img/01_quickstart.webp)

*A 1999 aerial survey of Exuma, Bahamas, rendered from a sample raster bundled with the package.
[Try the app](examples/01_quickstart.py).*

## Installation

```sh
pip install 'shinywidgets[ipyleaflet]' 'localtileserver>=1.0.0'
```

Pin `>=1.0.0`: that's the first release where `get_leaflet_tile_layer()` always attaches the `tile_server`
attribute shinywidgets' auto-wiring looks for (earlier versions only set it in some construction paths). Also
install `rasterio` support for your raster format if it isn't already pulled in (GeoTIFF/COG support ships by
default).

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

![quickstart](img/01_quickstart.webp)

For your own data, `TileClient("path/to/raster.tif")` and `TileClient("https://.../raster.tif")` work the same
way -- the latter streams over GDAL's `/vsicurl/`, so only the tiles your users actually view are fetched.
Create the client once at module scope: constructing it inside a render function re-opens the file on every
re-render, and the first open of any raster takes a few seconds (longer for a remote source, while GDAL reads
its overviews). `localtileserver.examples` ships several more sample rasters (`get_san_francisco()`,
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

## Deployment and security

In Jupyter, or running `shiny run` on your laptop, a localtileserver layer's tile URL defaults to
`http://127.0.0.1:{port}/...`, and it works because the browser and the tile server share a host. Deploy that
same app to Posit Connect, shinyapps.io, or any other server, and the *browser's* loopback is not the
*server's* loopback -- the overlay silently vanishes with no error anywhere obvious. Separately, the tile API
reads its raster source from a plain `filename` (or `url`, for remote sources) query parameter with no
authentication, so the moment anything makes that port reachable, it's also readable by anyone who can reach
the app.

shinywidgets handles both problems automatically, with no API to call. The moment a layer built from a
`TileClient` renders, its tiles are served through the Shiny app itself -- same-origin, so they work wherever
the app is served, including under a sub-path of the public URL the way Posit Connect and shinyapps.io serve
apps. URLs your own restyling code produces with `client.get_tile_url()` get the same treatment.

The tile server is guarded deny-by-default: it serves only the rasters your app actually rendered, and only
the tile route the feature uses -- a request for an unregistered file, an arbitrary path like `/etc/passwd`,
or a remote `url=` is refused outright. `SHINYWIDGETS_LOOPBACK_PROXY_DISABLE=1` is the only knob, for the rare
case you want to opt out entirely.

## Reacting to interaction

localtileserver itself has no accessors or reactive API -- a `TileClient` is a plain Python object, and the
map it feeds is an ordinary `ipyleaflet.Map`. All reactivity comes from
[ipyleaflet's five accessors](../ipyleaflet/index.md#accessor-reference) (`bounds()`, `zoom()`, `center()`,
`clicked()`, `drawn_features()`) on the renderer, combined with plain `TileClient` method calls that turn a
click or a drawn shape into a question about the raster.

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

![Before clicking](img/03_click_before.webp)
![Elevation at the clicked point](img/03_click_after.webp)

`client.point()` returns a `PointData`; `.array` is the per-band value at that coordinate -- index `[0]` for a
single-band DEM, or keep the whole array for an RGB raster.

The other three ipyleaflet accessors -- `bounds()`, `zoom()`, `center()` -- work exactly as documented in the
[ipyleaflet guide](../ipyleaflet/index.md#camera-state-bounds-zoom-center). `bounds()` is the one most useful
here, for recomputing `client.statistics()` or a summary chart over only the visible extent rather than the
whole raster.

## Updating in place

Style lives entirely in the tile URL, so a Shiny input just needs to reassign `layer.url` -- there is no
dedicated accessor for this, it's the same in-place-update pattern as any other ipyleaflet layer trait. This
example drives band, colormap, and a `vmin`/`vmax` range from sidebar inputs, over a public NAIP aerial COG of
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

![True color, full range](img/02_restyle_before.webp)
![Single band, magma colormap, narrowed range](img/02_restyle_after.webp)

**Restyling never re-renders.** The sidebar counts calls to `map()`; switching band, colormap, or dragging
either range handle leaves that count at 1. Only the layer's `url` trait changes, so the browser swaps the
visible tiles for the new style without the server rebuilding the map, re-sending the widget bundle, or
losing pan/zoom. `client=True` is required on `get_tile_url()` here --
`client=False` (the default) returns a server-side URL, meaningless for a browser-rendered layer.

Colormap names are a [rio-tiler colormap](https://cogeotiff.github.io/rio-tiler/colormap/), lowercase
(`"terrain"`, `"magma"`) and applied to a single band only; see Gotchas for what happens with an invalid name.

Every example in this guide already follows the general
[ipyleaflet in-place update story](../ipyleaflet/index.md#updating-the-widget-from-python): mutate `map.widget`
from a `@reactive.effect` rather than re-reading an input in the render function. Reach for a full re-render
instead when the number or structure of layers actually changes.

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

![Before drawing](img/04_draw_before.webp)
![Histogram after drawing a box over the reef](img/04_draw_after.webp)

`hist` re-renders on purpose: each new shape can hold a different number of pixels, so there's no fixed trace
to restyle in place, the way the quick start's `map` layer is restyled above. The same pattern works for any
`drawn_features()` shape (polygon, circle), not just rectangles -- `client.feature()` handles the geometry, not
just its bounding box.

## Large data

localtileserver's large-data mode is the only one it has: raster data never leaves the server. `TileClient`
serves `{z}/{x}/{y}` tiles on demand, so only the tiles the current viewport actually requests are read and
sent, however large the source GeoTIFF/COG is -- the same `/vsicurl/` streaming from Quick start applies here
too, so a remote COG never has to be downloaded in full. There's no practical pixel-count ceiling the way
there is for point data; the limit is tile-generation latency per request (GDAL decode plus resample), and COG
overviews keep that bounded even at country-scale rasters. See the
[Large data & performance article](../../guide/performance/index.md#three-approaches-to-large-data) for the
other two approaches, used by widgets that render discrete points or polygons rather than a continuous raster.

## Gotchas

- **`client.part(bbox)`'s `bounds_crs` defaults to the dataset's native CRS, not WGS84 -- and failing silently
  is worse than it sounds.** `client.bounds()`/`center()` return WGS84 lon/lat by default, so it's natural to
  assume a bbox built from them (or from a drawn rectangle's corners) can go straight into `part()`. It can't:
  without `bounds_crs="EPSG:4326"`, `part()` interprets those numbers in the raster's own CRS (UTM, for the
  Bahamas sample) and returns a degenerate ~1x1-pixel crop instead of raising an error. `client.feature()` does
  not have this problem -- it takes GeoJSON, which is always WGS84 by spec, and reprojects internally -- which
  is why the draw/zonal-stats example above uses `feature()` rather than `part()` with `drawn_features()`'s
  geometry.
- **An invalid colormap name raises inside the restyling effect**, which Shiny reports as an unhandled error
  and tears down the session. Validate any user-facing colormap choices against
  `rio_tiler.colormap.cmap.list()`.
- **No accessors of its own.** All reactivity comes from the host renderer (ipyleaflet's `clicked()`,
  `drawn_features()`, `bounds()`, `zoom()`, `center()`); localtileserver doesn't add any new reactive surface on
  top.

## Learn more

- [localtileserver documentation](https://localtileserver.banesullivan.com)
- [rio-tiler colormap reference](https://cogeotiff.github.io/rio-tiler/colormap/) (names, all lowercase)
- Related guides: [ipyleaflet](../ipyleaflet/index.md) (the accessors this guide builds on) or
  [lonboard](../lonboard/index.md) for vector data (points, lines, polygons);
  [leafmap](../leafmap/index.md)'s `add_raster()` is the same machinery behind a friendlier one-line API.
