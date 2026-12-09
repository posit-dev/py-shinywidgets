---
title: ipysigma
pagetitle: "ipysigma in Shiny for Python"
decorator: render_ipysigma
extra: shinywidgets[ipysigma]
category: Networks
upstream: https://github.com/medialab/ipysigma
hero: img/gallery_showcase_before.webp
tagline: Render a networkx or igraph graph as a GPU-accelerated, clickable network explorer.
accessors: []
description: "Render a networkx or igraph graph as a GPU-accelerated, clickable network explorer."
image: "img/gallery_showcase_before.webp"
listing:
  id: gallery-apps
  contents: "../../gallery/*/*/index.md"
  include:
    widgets: ipysigma
  type: grid
  grid-columns: 3
  fields: [image, title]
  sort: false
  image-height: 160px
---

[ipysigma](https://github.com/medialab/ipysigma) renders a networkx or igraph graph as a GPU-accelerated,
clickable network explorer, with search, a clickable legend, and PNG/SVG/GEXF/JSON export built in.
`@render_ipysigma` accepts either a bare graph or a `Sigma(...)` you construct to control color, size, and labels
from attributes or metrics computed in the browser.

![Python's standard library drawn as an import graph, with a sidebar picker and detail panel showing asyncio's 27 direct imports](img/gallery_showcase_before.webp)

*Python's own standard library as an import graph, recolored around a clicked module. [Try the
app](gallery/showcase_stdlib_imports.py).*

## Installation

```sh
pip install 'shinywidgets[ipysigma]'
```

This installs `ipysigma` itself. Bring your own graph library -- `networkx` (used throughout this guide) or
`python-igraph`.

## Quick start

```{.python file="examples/01_quickstart.py"}
from __future__ import annotations

import networkx as nx
from shiny.express import ui
from shinywidgets import render_ipysigma

ui.page_opts(title="ipysigma quickstart", fillable=True)

with ui.card(full_screen=True):
    ui.card_header("Zachary's karate club (34 members, 78 friendships)")

    @render_ipysigma
    def graph():
        return nx.karate_club_graph()
```

![Zachary's karate club rendered as a bare graph of 34 members and 78 friendships, with search, zoom, and export buttons included for free](img/01_quickstart.webp)

Returning a bare graph gets you search, zoom controls, a legend placeholder, and export buttons for free. For
any visual encoding, construct a `Sigma(...)` instead, as every other example in this guide does.

## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/gallery_showcase_after.webp) Recolor an import graph around a clicked module](gallery/showcase_stdlib_imports.py)
[![](img/gallery_template_after.webp) Louvain-colored, PageRank-sized, any networkx graph](gallery/template_network_explorer.py)
[![](img/06_scale.webp) 20,000 nodes, smooth pan and zoom](examples/06_scale.py)
[![](img/02_encodings.webp) Color and size nodes from data attributes](examples/02_encodings.py)
[![](img/03_computed_metrics.webp) Louvain communities, computed in the browser](examples/03_computed_metrics.py)
[![](img/04_layout_forceatlas2.webp) Lay out a graph live with ForceAtlas2](examples/04_layout_forceatlas2.py)
[![](img/05_edges_and_weight.webp) Color and size edges by weight](examples/05_edges_and_weight.py)
[![](img/12_click_detail_after.webp) Click a node for a detail card](examples/12_click_to_detail_card.py)
[![](img/14_linked_views_after.webp) Two synced views, no Python in the loop](examples/14_linked_views_sync_key.py)
[![](img/09_snapshot_after.webp) Capture a PNG snapshot on demand](examples/09_snapshot.py)
[![](img/08_camera_layout_after.webp) Track camera position and layout convergence](examples/08_camera_and_layout.py)
[![](img/15_legend_filter_after.webp) Filter a table from the legend](examples/15_legend_filters_table.py)
:::

`Sigma()`'s full option reference -- far more encodings than fit here, including pictograms, halos, and borders --
is in [ipysigma's README](https://github.com/medialab/ipysigma).

## Reacting to interaction

`render_ipysigma` declares no reactive accessor methods -- there's no `graph.selected()`. Every interaction
instead goes through `graph.read("<trait>")`, the same way `reactive_read(graph.widget, "<trait>")` would (see
the [reacting to widgets article](../../guide/reacting-to-widgets/index.md#beyond-the-accessors-read-and-reactive_read)
for why). The full trait list is in [Reading widget state](#reading-widget-state).

### Click for details

```{.python file="examples/12_click_to_detail_card.py"}
        @render.ui
        def detail():
            raw = graph.read("selected_node")
            if raw is None:
                return ui.p("Click a node to see who they're friends with.")
            node = int(raw)  # selected_node is always a string
            friends = sorted(G.neighbors(node))
            return ui.TagList(
                ui.h5(f"Member {node}"),
                ui.p(f"Club: {G.nodes[node]['club']}"),
                ui.p(f"Friends ({len(friends)}): {', '.join(map(str, friends))}"),
            )
```

![Nothing clicked yet](img/12_click_detail_before.webp){fig-alt="The karate club graph with an empty detail card prompting to click a member to see their friends"}
![Member 8 clicked](img/12_click_detail_after.webp){fig-alt="After clicking node 8, the detail card lists member 8's club and their 5 friends by number"}

For an app that combines clicking, a sidebar picker kept in sync both ways, and recoloring around the focus, see
the [stdlib import graph showcase](gallery/showcase_stdlib_imports.py).

## Updating in place

ipysigma reads its constructor options once, when the graph is first drawn, and registers no listeners for later
trait changes: setting `graph.widget.selected_node = "5"` from an effect does reach the browser's copy of the
model (`graph.read("selected_node")` sees the new value), but nothing changes on screen. There's no in-place
update path here, unlike widgets that mirror trait changes into their view (plotly, itables' `.update()`).

The practical pattern is to re-render, carrying forward whatever state you don't want to lose -- typically
`camera_state` (and `layout`, if a layout has already converged) -- by mirroring it into a `reactive.value` with
an effect, then feeding it back into the next `Sigma(...)`:

```{.python file="examples/11_carry_state_rerender.py"}
    camera = reactive.value({"x": 0.5, "y": 0.5, "ratio": 1, "angle": 0})

    @reactive.effect
    def _track_camera():
        req(graph.widget)
        camera.set(graph.read("camera_state"))

    @render_ipysigma
    def graph():
        color_by = input.color_by()
        with reactive.isolate():
            # isolate(): reading .widget here (not just camera) would create a
            # circular dependency on this render's own previous output
            cam = camera.get()
        if color_by == "club":
            return Sigma(G, node_color="club", camera_state=cam)
        return Sigma(
            G,
            node_color=dict(G.degree()),
            node_color_gradient=("#dbe9f6", "#08306b"),
            camera_state=cam,
        )
```

Switching color schemes rebuilds the graph entirely, but the zoomed-in view from before the switch is preserved
exactly:

![Colored by club](img/11_carry_state_before.webp){fig-alt="The graph colored by club membership, zoomed into one cluster, with a radio button set to Club"}
![Colored by friend count, same zoom](img/11_carry_state_after.webp){fig-alt="The same zoomed-in cluster of the graph, now colored by friend count after switching the radio button, with the zoom exactly as before the switch"}

Don't read `graph.widget` inside `graph()` itself without `reactive.isolate()` -- before the first render, that
raises `req(False)` and cancels the output silently. Mirroring into a `reactive.value` via a separate effect (as
above) sidesteps this.

## Linking widgets

### Click to filter a table

Same read as the detail card above, different downstream view -- a selected node's neighbors as a data frame
instead of prose.

```{.python file="examples/13_click_to_neighbor_table.py"}
        @render.data_frame
        def neighbor_table():
            raw = graph.read("selected_node")
            req(raw)
            neighbors = sorted(G.neighbors(int(raw)))
            return members[members["member"].isin(neighbors)].reset_index(drop=True)
```

![Nothing clicked yet](img/13_click_table_before.webp){fig-alt="The karate club graph with an empty 'Their friends' table, since no member has been clicked yet"}
![Member 33's friends listed](img/13_click_table_after.webp){fig-alt="The karate club graph after clicking member 33, with the Their friends table now listing that member's neighbors instead of being empty"}

### Two synced views

Give two `Sigma`s the same `sync_key` and the browser keeps their camera, selection, and hover in sync directly
-- each still reports its own `selected_node` to Python, so both update together with no effect wiring at all.
This is the Shiny replacement for ipysigma's `SigmaGrid` (a Jupyter-only small-multiples helper that isn't a
widget and can't be returned from a render function).

```{.python file="examples/14_linked_views_sync_key.py"}
with ui.layout_columns(col_widths=[6, 6]):
    with ui.card(full_screen=True):
        ui.card_header("By club")

        @render_ipysigma
        def by_club():
            # sync_key links pan/zoom/selection/hover between every Sigma that
            # shares it, even across separate outputs
            return Sigma(G, node_color="club", sync_key="karate")

    with ui.card(full_screen=True):
        ui.card_header("By friend count")

        @render_ipysigma
        def by_degree():
            return Sigma(
                G,
                node_color=dict(G.degree()),
                node_color_gradient=("#dbe9f6", "#08306b"),
                sync_key="karate",
            )
```

Clicking node 33 in the left graph selects it in both, including the right graph's detail panel:

![Nothing selected](img/14_linked_views_before.webp){fig-alt="Two side-by-side graphs, colored by club and by friend count, both zoomed to the same view with nothing selected in either"}
![Node 33 selected in both](img/14_linked_views_after.webp){fig-alt="The two side-by-side graphs after clicking node 33 in the left one, with node 33 now selected in both and the right graph's detail panel filled in"}

### Legend click filters a table

`selected_node_category_values` isn't just for dimming the graph -- read it anywhere a category filter is
useful.

```{.python file="examples/15_legend_filters_table.py"}
        @render.data_frame
        def visible():
            # [] (nothing filtered) means "show everything", not "show nothing"
            categories = graph.read("selected_node_category_values")
            shown = members if not categories else members[members["club"].isin(categories)]
            return shown.reset_index(drop=True)
```

![All members shown](img/15_legend_filter_before.webp){fig-alt="The visible-members table lists all 34 karate club members before any legend swatch has been clicked to filter by club"}
![Filtered to Officer faction](img/15_legend_filter_after.webp){fig-alt="The visible-members table narrowed to the Officer faction after clicking its legend swatch, instead of listing all 34 karate club members"}

## Reading widget state

| Trait | returns | fires when | `None`/`[]` means | default rate policy |
|---|---|---|---|---|
| `selected_node` | `str \| None` | clicking a node, choosing one in the search box, or in-graph search | nothing selected (also clears when an edge or stage is clicked) | not rate-limited |
| `selected_edge` | `(str, str) \| None` | clicking an edge (requires `clickable_edges=True`) | nothing selected (also clears when a node is clicked) | not rate-limited |
| `selected_node_category_values` | `list \| None` | clicking a swatch in the legend | `[]`/`None`: no filter, every category shown | not rate-limited |
| `camera_state` | `dict` (`x`, `y`, `ratio`, `angle`) | panning or zooming | n/a -- always has a value | not rate-limited |
| `layout` | `dict[node, {"x", "y"}] \| None` | once at mount, and again whenever ForceAtlas2 (`start_layout`) stops | `None` until the first layout exists | not rate-limited |
| `snapshot` | `str` (PNG data URL) `\| None` | after you send `{"msg": "render_snapshot"}` (there's no browser gesture for it) | no snapshot captured yet | not rate-limited |

`selected_node` is always a `str`, even for integer node keys -- `int(graph.read("selected_node"))` converts it
back, or call `graph.widget.get_selected_node()`, which returns the original key type (only after a `.read()` on
the same widget has already established the reactive dependency, since `get_selected_node()` doesn't take one
itself). `graph.widget.trait_names()` lists many more traits, mostly write-only rendering options you pass to
`Sigma()` at construction instead.

### Node, edge, and legend selection

Node and edge selection are mutually exclusive (selecting one clears the other); the legend's category filter
is independent of both and persists across node/edge clicks.

```{.python file="examples/07_selection_node_edge_legend.py"}
        @render.code
        def state():
            node = graph.read("selected_node")
            edge = graph.read("selected_edge")
            categories = graph.read("selected_node_category_values")
            return (
                f"selected_node:  {node!r}\n"
                f"selected_edge:  {edge!r}\n"
                f"selected_node_category_values: {categories!r}"
            )
```

Before any interaction, and after clicking a legend swatch (filtering to one community) and then an edge
(which clears the node selection but keeps the filter):

![Nothing selected](img/07_selection_before.webp){fig-alt="A larger graph with the status panel reporting selected_node, selected_edge, and selected_node_category_values all as None"}
![Edge selected, filter kept](img/07_selection_after.webp){fig-alt="The larger graph after clicking a legend swatch and then an edge, with the status panel showing the selected edge, the node selection cleared and the category filter kept"}

### `camera_state` and `layout`

Panning, zooming, and a running `start_layout` all write back reactively. Positions in `layout` are keyed by
node and already match the coordinate space you'd pass back into a new `Sigma(..., layout=...)`.

```{.python file="examples/08_camera_and_layout.py"}
        @render.code
        def state():
            camera = graph.read("camera_state")
            layout = graph.read("layout")
            n_positioned = 0 if layout is None else len(layout)
            camera_lines = "\n".join(f"  {k}: {v:.3g}" for k, v in camera.items())
            return f"camera_state:\n{camera_lines}\nlayout: {n_positioned} node positions"
```

Before any interaction, and after panning, zooming, and letting `start_layout` finish:

![Default camera, centered](img/08_camera_layout_before.webp){fig-alt="The karate club graph at its default camera position, with the status panel reporting the initial ratio, x, y, angle, and node count"}
![Panned and zoomed in](img/08_camera_layout_after.webp){fig-alt="The karate club graph after panning, zooming in and letting the layout finish, with the status panel reporting updated camera values instead of the defaults"}

### Snapshot

ipysigma accepts exactly one command from Python: sending `{"msg": "render_snapshot"}` makes the browser render
a PNG and write it to the `snapshot` trait as a data URL, which `.read("snapshot")` picks up like any other
trait change.

```{.python file="examples/09_snapshot.py"}
        @reactive.effect
        @reactive.event(input.snap)
        def _request_snapshot():
            # The only Python -> browser command ipysigma exposes: it answers
            # by setting the `snapshot` trait to a PNG data URL.
            graph.widget.send({"msg": "render_snapshot"})

        @render.ui
        def png():
            data_url = graph.read("snapshot")
            if data_url is None:
                return ui.p("No snapshot yet -- click the button.")
            return ui.img(src=data_url, style="max-width: 100%;")
```

Before capturing, and after clicking "Capture PNG":

![No snapshot yet](img/09_snapshot_before.webp){fig-alt="The graph next to a Capture PNG button and a panel reading 'No snapshot yet -- click the button.'"}
![PNG captured](img/09_snapshot_after.webp){fig-alt="After clicking Capture PNG, the same graph's rendered snapshot appears as an image in the panel on the right"}

### Rate limiting

`rate_policy`/`rate_delay` on `@render_ipysigma` rate-limit `.read()`/`reactive_read()` for every trait on that
widget, not one at a time. A normal pan or zoom rarely needs it -- ipysigma's own camera updates are already
infrequent. It matters when something produces a rapid burst of changes, or when the computation a read triggers
is expensive enough that even ipysigma's own pace is too frequent.

```{.python file="examples/10_rate_limiting.py"}
with ui.layout_columns(col_widths=[6, 6]):
    with ui.card(full_screen=True):
        ui.card_header("Drag me -- not rate-limited")

        @render_ipysigma
        def unthrottled():
            return Sigma(G, sync_key="cam")

    with ui.card(full_screen=True):
        ui.card_header("Same camera, throttled to 1 read per 2 seconds")

        @render_ipysigma(rate_policy="throttle", rate_delay=2)
        def throttled():
            return Sigma(G, sync_key="cam")
```

A normal drag rarely changes the camera fast enough to show the difference, so these screenshots drive a rapid
burst of `camera_state` changes directly on the model, mirrored to both widgets by `sync_key`. The unthrottled
counter keeps pace; the throttled one, capped to one read per 2 seconds, falls behind during the burst and
catches up once it settles:

![Throttled counter behind](img/10_rate_limiting_during.webp){fig-alt="Mid-drag, the unthrottled counter already reads 21 while the throttled counter, capped to one read every two seconds, still reads 2"}
![Throttled counter caught up](img/10_rate_limiting_after.webp){fig-alt="The two camera counters after the burst has settled, with the throttled counter caught up to the unthrottled one"}

## Large data

ipysigma draws with the GPU (sigma.js/WebGL), the "draw it with the GPU in the browser" approach -- see
[Large data & performance's three approaches](../../guide/performance/index.md#three-approaches-to-large-data).
Passing precomputed `layout=` positions (rather than letting ipysigma lay the graph out) avoids both the
random-hairball first frame and a full position write-back to Python on first render:

```{.python file="examples/06_scale.py"}
    @render_ipysigma
    def graph():
        return Sigma(
            G,
            layout=layout,
            node_color="cluster",
            default_node_size=2,
            hide_edges_on_move=True,  # keeps panning smooth at this size
        )
```

![A force-directed layout of 20,000 nodes and 40,120 edges, colored by cluster, panning and zooming smoothly at this size](img/06_scale.webp)

20,000 nodes and their edges pan and zoom smoothly at this size. The legend caps categorical colors at 10 by
default (`max_categorical_colors`); clusters beyond that render gray, which is worth knowing before you wonder
where your colors went.

Past this scale, [ipycytoscape](../ipycytoscape/index.md#large-data) -- the sibling that renders one ipywidget
per element -- is the one that falls over first, not this renderer.

## Layout and sizing

In a filling layout, the graph fills its container -- unless the widget has an explicit `height`/`raw_height`
(a height of 500px, sigma's default, or one set globally with `Sigma.set_defaults(height=...)`, still counts as
"unset" and fills). `output_widget(..., fillable=False)` -- a container with no definite height -- falls back to
sigma's 500px default rather than collapsing to 0.

`full_screen=True` cards and ipysigma's own fullscreen button both work and restore the prior size on exit. The
250px info/legend panel eats into a narrow card's width -- pass `hide_info_panel=True` if you're embedding a
small graph. The info panel can also visually overlap the canvas in a narrow container (it's absolutely
positioned on top), which only matters if you're scripting clicks against it, not for normal use.

## Gotchas

- Setting a trait such as `graph.widget.selected_node` or `.camera_state` from Python doesn't change anything on
  screen. Re-render instead (see [Updating in place](#updating-in-place)).
- Node keys must be `int`, `str`, or `float`, and not mixed. See `selected_node` above for the string round-trip.
- `SigmaGrid` isn't supported: it's a Jupyter-only display helper, not a widget, so it can't be returned from
  `@render_ipysigma`. Use two outputs sharing a `sync_key` instead (see [Linking widgets](#linking-widgets)).

## In the gallery

Complete apps in the [gallery](../../gallery/index.qmd) that use ipysigma:

::: {#gallery-apps}
:::

## Learn more

- [ipysigma on GitHub](https://github.com/medialab/ipysigma) -- the full `Sigma()` option reference
- [sigma.js](https://www.sigmajs.org) -- the underlying WebGL rendering library
- [graphology](https://graphology.github.io) -- the underlying graph data structure library
- [ipycytoscape](../ipycytoscape/index.md) -- smaller graphs, richer styling
- [itables](../itables/index.md) -- a richer table for the linked-view patterns above
- [reactable](../reactable/index.md) -- a richer table for the linked-view patterns above
