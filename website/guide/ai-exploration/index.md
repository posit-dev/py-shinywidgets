---
title: AI-assisted exploration with widgets
summary: >
  Pairing querychat or shinychat (LLM chat in Shiny) with shinywidgets renderers so the
  user and the model work on the same view: the model can filter, restyle, or fly a
  widget, and read back what the user just did in it through the same reactive
  accessors a human-built app would use.
audience: >
  Shiny for Python developers who have rendered at least one ipywidget, read the
  accessor reference, and now want an LLM chat (querychat, shinychat + chatlas) to
  drive it or read from it.
widgets: [plotly, itables, ipyleaflet]
hero: img/04_combined_after_flyto.webp
description: "Pairing querychat or shinychat (LLM chat in Shiny) with shinywidgets renderers so the user and the model work on the same view: the model can filter, restyle, or fly a widget, and read back what the user just did in it through the same reactive accessors a human-built app would use."
shinylive-requirements: [chatlas, ipyleaflet, pandas, plotly, querychat, shinychat, shinywidgets]
---

A chat panel next to a plot is not new. What reactive accessors add is that the *model*
can read what the user just did to a widget -- a lasso, a click, a pan -- and change the
widget through an ordinary Python tool. The user and the model work on the same view.

This article builds that up in four steps: querychat's filtered data driving a widget,
a widget's selection becoming chat context, a tool that moves a widget, and all of it
combined into one app. Every example relies on accessors recording the user's gestures
from the moment the widget renders, so a tool can read them later, whenever the model
calls it -- see ["Read on demand"](../reacting-to-widgets/index.md#read-on-demand) if
that's new.

## Installation

Three packages beyond `shinywidgets`:

```
pip install querychat shinychat chatlas anthropic
```

`shinychat` provides the chat UI, `chatlas` the LLM client, and `querychat` (used only in
the first example) natural-language filtering of a data frame. The examples use
Anthropic's `claude-haiku-5-5` through `chatlas.ChatAnthropic`, so set
`ANTHROPIC_API_KEY` to run them.

## 1. querychat's filtered frame drives a chart and a table

**The idea**: querychat filters your data frame from a plain-English request and exposes
the result as `qc.df()`, an ordinary reactive value that any renderer can read.

```{.python file="examples/01_querychat_to_widgets.py"}
# Ask querychat to filter the data in plain English; the same filtered
# frame drives a plotly scatter plot (updated IN PLACE, so zoom/pan survive)
# and an itables table (re-rendered -- a table has no camera state worth
# preserving). Try: "just the countries in the Americas with gdp per capita
# over 20000".
import chatlas
import plotly.graph_objects as go
import plotly.express as px
from shiny import reactive
from shiny.express import ui
from querychat.express import QueryChat

from shinywidgets import render_itables, render_plotly

gapminder = px.data.gapminder().query("year == 2007").reset_index(drop=True)

qc = QueryChat(
    gapminder,
    "gapminder",
    client=chatlas.ChatAnthropic(model="claude-haiku-5-5"),
    tools=("filter", "query"),  # skip querychat's own chart tool; we have our own
    greeting="Ask me to filter the 2007 gapminder countries, e.g. "
    "\"just the Americas with gdp per capita over 20000\".",
)

ui.page_opts(title="querychat drives a chart and a table", fillable=True)

with ui.sidebar(width=380):
    qc.ui()

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):
        ui.card_header("All countries; querychat's matches lit up")

        @render_plotly
        def scatter():
            return go.FigureWidget(
                go.Scatter(
                    x=gapminder["gdpPercap"],
                    y=gapminder["lifeExp"],
                    mode="markers",
                    marker={"color": "#ccc", "size": 8},
                    text=gapminder["country"],
                )
            ).update_xaxes(type="log", title="GDP per capita").update_yaxes(
                title="Life expectancy"
            )

        @reactive.effect
        def _highlight_matches():
            matched = set(qc.df()["country"])
            all_matched = len(matched) == len(gapminder)  # no filter applied yet
            with reactive.isolate():
                scatter.widget.data[0].marker.color = [
                    "#ccc" if all_matched or c not in matched else "#e41a1c"
                    for c in gapminder["country"]
                ]

    with ui.card(full_screen=True):
        ui.card_header("querychat's current result set")

        @render_itables
        def table():
            cols = ["country", "continent", "lifeExp", "gdpPercap", "pop"]
            return qc.df()[cols]
```

Asking "just the countries in the Americas with gdp per capita over 20000":

![before](img/01_querychat_before.webp)
![after](img/01_querychat_after.webp)

The scatter plot updates [in place](../updating-in-place/index.md), so the user's zoom
or pan survives each new question; the table just re-renders.

## 2. A widget's selection becomes chat context

**The idea**: the reverse direction. A tool can read any accessor -- a lasso, a click, a
brush -- so a question like "why are these below the curve?" is about the countries the
user just lassoed. The model then adds what the data doesn't contain: its own knowledge
of those countries.

```{.python file="examples/02_selection_to_chat_context.py"}
# Lasso some points, then ask the chat why they stand out. The
# get_selection tool hands the model the selected rows, and the model brings
# its own knowledge of those countries. Sending every selected row is fine
# here because 2007 gapminder has only 142 countries; cap or aggregate a
# bigger selection (see Pitfalls).
import chatlas
import plotly.express as px
from shiny import reactive
from shiny.express import ui
from shinychat.express import Chat

from shinywidgets import render_plotly

df = px.data.gapminder().query("year == 2007").reset_index(drop=True)

ui.page_opts(title="Selection as chat context", fillable=True)

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):
        ui.card_header("Lasso some countries")

        @render_plotly(listen_to=["selected_rows"])
        def plot():
            fig = px.scatter(
                df, x="gdpPercap", y="lifeExp", color="continent",
                custom_data=[df.index],
            )
            return fig.update_xaxes(type="log").update_layout(dragmode="lasso")

    with ui.card(full_screen=True):
        ui.card_header("Ask about your selection")

        def get_selection() -> str:
            """The countries the user lassoed on the scatter plot, with their
            GDP per capita and life expectancy."""
            # Currently required to read reactive values from a chat tool.
            with reactive.isolate():
                rows = plot.selected_rows(df)
            return rows[["country", "continent", "gdpPercap", "lifeExp"]].to_csv(
                index=False
            )

        chat_client = chatlas.ChatAnthropic(
            model="claude-haiku-5-5",
            system_prompt="You analyze a lasso selection from a gapminder scatter "
            "plot (gdp per capita vs. life expectancy, 2007). Call get_selection to "
            "see exactly which countries are selected before answering.",
        )
        chat_client.register_tool(get_selection)

        chat = Chat(
            "chat",
            client=chat_client,
            greeting="Lasso some points, then ask me about them.",
        )
        chat.ui()
```

Lasso the four African countries sitting well below the trend (high GDP per capita for
their life expectancy -- Botswana, Equatorial Guinea, Gabon, South Africa), then ask "Why
are these below the curve?":

![lasso drawn](img/02_selection_lasso.webp)
![chat answers using world knowledge the data doesn't contain](img/02_selection_after.webp)

The model's answer points to HIV/AIDS and to oil and diamond wealth -- none of which is
in the four rows `get_selection()` returned.

Nothing reads `plot.selected_rows()` until the model calls `get_selection()`. Plotly's
selection accessors are opt-in, so `listen_to=["selected_rows"]` on the decorator turns
recording on; the lasso is then waiting whenever the tool reads it.

## 3. A tool that moves a widget

**The idea**: `register_tool()` turns a plain Python function into a tool (its type
hints and docstring describe it to the model), and the model decides when to call it.
The tool validates its argument, then writes to the widget through `.widget`, the same
[in-place update](../updating-in-place/index.md) any other code would use.

```{.python file="examples/03_llm_tool_drives_map.py"}
# Register a tool the model can call to move the map. The tool checks
# `city` against a fixed allow-list before touching the widget, since the
# model can pass any string.
import chatlas
from ipyleaflet import Map
from shiny.express import ui
from shinychat.express import Chat

from shinywidgets import render_ipyleaflet

CITIES = {
    "paris": (48.8566, 2.3522, 11),
    "tokyo": (35.6762, 139.6503, 10),
    "nairobi": (-1.2921, 36.8219, 11),
    "san francisco": (37.7749, -122.4194, 11),
}

ui.page_opts(title="A tool that moves the map", fillable=True)

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):
        ui.card_header("fly_to() moves this map in place")

        @render_ipyleaflet
        def map():
            return Map(center=(20, 0), zoom=2)

    with ui.card(full_screen=True):
        ui.card_header("Ask it to fly somewhere")

        def fly_to(city: str) -> str:
            """
            Move the map to a named city.

            Parameters
            ----------
            city : str
                One of: paris, tokyo, nairobi, san francisco.
            """
            key = city.strip().lower()
            if key not in CITIES:
                return f"Unknown city {city!r}. Valid cities: {', '.join(CITIES)}."
            lat, lng, zoom = CITIES[key]
            map.widget.center = (lat, lng)
            map.widget.zoom = zoom
            return f"Map moved to {city} (zoom {zoom})."

        chat_client = chatlas.ChatAnthropic(
            model="claude-haiku-5-5",
            system_prompt="You control a map via the fly_to tool. "
            "Only call it with one of its supported cities.",
        )
        chat_client.register_tool(fly_to)

        chat = Chat(
            "chat",
            client=chat_client,
            greeting="Ask me to fly to paris, tokyo, nairobi, or san francisco.",
        )
        chat.ui()
```

"fly to nairobi please" moves the existing map without re-rendering it:

![before](img/03_tool_before.webp)
![after: the model called fly_to and the map moved](img/03_tool_after.webp)

## 4. A combined app: map, chart, and chat agree

**The idea**: a map, a chart summarizing the map's current viewport
([Linking widgets, pattern 3](../linked-views/index.md#3-viewport--whats-visible-summary)),
and a chat with two tools -- one that *reads* the viewport, one that *moves* the map.
The chart and the chat always agree, because both read `map.bounds()`.

```{.python file="examples/04_map_chart_chat_combined.py"}
# A realistic combination: pan/zoom the map, read a plotly bar chart of
# what's visible, or just ask the chat -- "summarize_view" reads the SAME
# map.bounds() accessor the chart uses, so the chat's answer and the chart
# always agree. "fly_to" is a second tool, validated against a fixed
# allow-list, that moves the map. Real data: 249 car2go pod locations
# around Montreal (plotly's carshare dataset).
import chatlas
import ipyleaflet as L
import pandas as pd
import plotly.express as px
from shiny import reactive
from shiny.express import ui
from shinychat.express import Chat

from shinywidgets import render_ipyleaflet, render_plotly

pods = px.data.carshare()
pods["period"] = pd.cut(
    pods["peak_hour"], bins=[-1, 5, 11, 17, 23],
    labels=["night", "morning", "afternoon", "evening"],
)
PERIODS = ["night", "morning", "afternoon", "evening"]

PLACES = {
    "downtown": (45.5017, -73.5673, 13),
    "old port": (45.5075, -73.5540, 15),
    "plateau": (45.5234, -73.5825, 14),
    "west island": (45.4443, -73.8275, 12),
    "overview": (45.52, -73.59, 11),
}

ui.page_opts(title="Map + chart + chat", fillable=True)

with ui.layout_columns(col_widths=[7, 5]):
    with ui.card(full_screen=True):
        ui.card_header("Pan or zoom; fly_to() moves this map in place")

        @render_ipyleaflet
        def map():
            m = L.Map(center=(45.52, -73.59), zoom=11)
            markers = [L.Marker(location=(r.centroid_lat, r.centroid_lon)) for r in pods.itertuples()]
            m.add(L.MarkerCluster(markers=markers))
            return m

    with ui.div(class_="d-flex flex-column gap-3", style="height: 100%;"):
        with ui.card(full_screen=True):
            ui.card_header("Visible pods, by time of day")

            @render_plotly
            def chart():
                (south, west), (north, east) = map.bounds()
                visible = pods[pods.centroid_lat.between(south, north) & pods.centroid_lon.between(west, east)]
                counts = visible["period"].value_counts().reindex(PERIODS).reset_index()
                counts.columns = ["period", "count"]
                return px.bar(counts, x="period", y="count")

        with ui.card(full_screen=True):
            ui.card_header("Ask about the map")

            def summarize_view() -> str:
                """Summarize the car-share pods currently visible on the map, by time of day."""
                with reactive.isolate():
                    (south, west), (north, east) = map.bounds()
                visible = pods[pods.centroid_lat.between(south, north) & pods.centroid_lon.between(west, east)]
                counts = visible["period"].value_counts().reindex(PERIODS, fill_value=0)
                parts = ", ".join(f"{p}: {n}" for p, n in counts.items())
                return f"{len(visible)} pods visible ({parts})."

            def fly_to(place: str) -> str:
                """
                Move the map to a named place.

                Parameters
                ----------
                place : str
                    One of: downtown, old port, plateau, west island, overview.
                """
                key = place.strip().lower()
                if key not in PLACES:
                    return f"Unknown place {place!r}. Valid places: {', '.join(PLACES)}."
                lat, lng, zoom = PLACES[key]
                map.widget.center = (lat, lng)
                map.widget.zoom = zoom
                return f"Map moved to {place} (zoom {zoom})."

            chat_client = chatlas.ChatAnthropic(
                model="claude-haiku-5-5",
                system_prompt="You help explore a map of Montreal car-share pods. "
                "Use summarize_view to describe what's currently visible, and "
                "fly_to to move the map to one of its supported places.",
            )
            chat_client.register_tool(summarize_view)
            chat_client.register_tool(fly_to)

            chat = Chat(
                "chat",
                client=chat_client,
                greeting="Pan the map, or ask what's visible. "
                "I can also fly to downtown, old port, plateau, or west island.",
            )
            chat.ui()
```

Loaded over the whole region (249 pods, all visible), asking "what's visible on the
map right now?" and then "fly to the west island":

![all 249 pods, chart matches the chat's answer](img/04_combined_before.webp)
![after flying: 1 pod, chart and chat agree again](img/04_combined_after_flyto.webp)

After `fly_to` moves the map, the chart updates on its own: the browser reports the new
viewport, `bounds()` changes, and everything reading it follows. The same app is also in
the gallery as the [map-chart-chat showcase](../../gallery/showcases/map-chart-chat/index.md).

## Pitfalls

**Keep what a tool returns small.** Example 2 returns every selected row only because
2007 gapminder has 142 of them. For a selection that could be large, return a capped
sample (`.head(n)`) or a summary (`value_counts()`, a mean) instead.

**Validate tool arguments before they touch a widget.** The model can pass anything the
tool's signature allows, whatever the system prompt says. `fly_to`'s allow-list check
(example 3) is what keeps the map on known cities; anything that ends up in a file path,
URL, or SQL string needs the same care.

## Where to go next

- [Reacting to widgets](../reacting-to-widgets/index.md) for how accessors work.
- [Linking widgets](../linked-views/index.md) for more ways to connect widgets, each of
  which can be turned into a chat tool.
- The [plotly](../../widgets/plotly/index.md), [itables](../../widgets/itables/index.md), and
  [ipyleaflet](../../widgets/ipyleaflet/index.md) guides for the full accessor reference on each
  widget used above.
