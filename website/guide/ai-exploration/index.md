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

A chat panel next to a plot is not new. What reactive accessors change is that the
*model* can now read exactly what the user just did to a widget -- a lasso, a click, a
pan -- in the same typed, rate-limited way a human-written `@reactive.effect` would, and
can write back to that widget's live state through an ordinary Python tool call. The
user and the model end up looking at, and changing, the same view: not two separate
conversations that happen to share a browser tab.

This article is a short progression through the four things that make that possible:
querychat's filtered data driving a plain shinywidgets renderer, a widget's own
selection becoming chat context, a registered tool that moves a widget, and all of it
combined into one app. Each example is small and independently verified; the combined
one is the shape a real exploration tool takes. Every example below leans on **read on
demand**: an accessor attaches the moment its output renders and records the user's
gesture whether or not anything has read it yet (a few, like plotly's selection
accessors, must first be switched on with the renderer's `listen_to` -- a declaration,
not a read), so a registered tool can read it for the first time long after the gesture
happened, with nothing lost in between. Read [Reacting to widgets](../reacting-to-widgets/index.md)
first -- in particular ["Read on
demand"](../reacting-to-widgets/index.md#read-on-demand) -- if that's new; this
article is that pattern's main worked example. [Linking widgets](../linked-views/index.md)'s
patterns (viewport &rarr; summary, table &rarr; map in place) are the same shapes used here,
with an LLM standing in for one side of the link.

## Installation

Three packages beyond `shinywidgets`, none of which are shinywidgets extras:

```
pip install querychat shinychat chatlas anthropic
```

`shinychat` ships the chat UI and the `Chat` server class; `chatlas` is the LLM client
every example below uses (`chatlas.ChatAnthropic`); `querychat` is a separate
natural-language-to-SQL layer used only in the first example. All four examples use
`anthropic`'s `claude-haiku-5-5` -- small, fast, and inexpensive enough to call on every
keystroke's worth of chat traffic in a demo app. Every example was written and verified against Claude via
`chatlas.ChatAnthropic`; the patterns are provider-agnostic in principle (any `chatlas` provider should drop
in), but no other provider has been verified here.

Every example below makes real LLM calls and needs a live API key (`ANTHROPIC_API_KEY` in
the environment for the `chatlas.ChatAnthropic` client used here). Without one, each app
still renders -- only the chat turns fail.

## 1. querychat's filtered frame drives a chart and a table

**The idea**: querychat turns a typed question into SQL against your data frame and
exposes the result as `qc.df()`, a reactive read exactly like any other Shiny reactive
value. Anything already built to read a data frame reactively -- a renderer, a plain
`@render.data_frame`, a `@reactive.calc` -- can read it too, with no querychat-specific
code on that side at all.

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

Use `querychat.express.QueryChat` (not the plain `querychat.QueryChat`) in a Shiny
Express app: it calls `.server()` for you and gives `qc.df()` directly, instead of the
`qc.server(...)` / `ServerValues.df()` two-step the core class needs. `tools=("filter",
"query")` opts out of querychat's own charting tool, since this app already has a
chart of its own.

Real gapminder data (142 countries, 2007), a real `claude-haiku-5-5` call, asking "just
the countries in the Americas with gdp per capita over 20000":

![before](img/01_querychat_before.webp)
![after](img/01_querychat_after.webp)

The two widgets diverge on purpose: the scatter plot updates **in place**
(`scatter.widget.data[0].marker.color = [...]`, guarded by `reactive.isolate()` per
[Writing back](../updating-in-place/index.md#writing-back)) so a user's zoom or pan
survives every new question; the table just re-renders, because a table has no camera
state worth preserving and `render_itables` already handles the common case cleanly.
Every `querychat` question is a real SQL query against a locked-down DuckDB connection
-- see [Pitfalls](#pitfalls) below for what that lockdown does and does not cover.

## 2. A widget's selection becomes chat context

**The idea**: the reverse direction. A lasso, a click, a brush -- any accessor -- can be
read by a tool the model calls on its own schedule, so a question like "why are these
below the curve?" is actually about the specific countries the user just lassoed. The
tool hands back the selected rows themselves, not a pre-digested summary -- there's
nothing left to compute once you already have the numbers, so a summary would only give
the model less to reason with. World knowledge the data doesn't contain (what happened
in a given country in 2007) is exactly what a plain `@render.text` can't contribute; a
registered tool on `Chat(id, client=...)` can, since `client=` lets the model call tools
before it replies, same as examples 3 and 4:

```{.python file="examples/02_selection_to_chat_context.py"}
# Lasso some points, THEN ask the chat why they stand out -- the question
# goes straight to the model via `Chat(client=...)`; a registered tool reads
# `plot.selected_rows(df)` and hands back the selected countries' own
# numbers, not a pre-digested summary, so the model has to bring its own
# knowledge of those countries to answer. The whole selection fits in the
# prompt unshrunk because 2007 gapminder only has 142 countries -- a bigger
# or unbounded selection would need a capped row count or an aggregate
# instead (see Pitfalls).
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
            # Required here -- see Pitfalls, "Tool calls run outside the
            # reactive graph".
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

`claude-haiku-5-5` answered: *"All four selected countries are in Africa, with GDP per
capita between about \$9,300 and \$13,200 and life expectancy between about 49 and 57
years. That's a lot of income for that level of life expectancy. The data alone doesn't
explain it, but the usual explanations for this pattern in 2007 are: HIV/AIDS: Botswana
and South Africa had some of the world's highest adult HIV prevalence then [...] AIDS
deaths were concentrated among working-age adults, which pulled life expectancy down
sharply even where incomes were rising. Resource-driven income: Botswana (diamonds),
Equatorial Guinea and Gabon (oil) have high GDP per capita largely from mineral exports.
That income often doesn't reach health systems or the broader population [...]"* -- none
of that is in `get_selection()`'s CSV (just country, continent, gdp per capita, and life
expectancy); it's the model's own knowledge of these countries, which is exactly what a
`@render.text` built from the same four rows could never produce.

Nothing in this app reads `plot.selected_rows()` before `get_selection()` is called, and
that is the point: `listen_to=["selected_rows"]` opts the app into the selection stream once,
on the decorator, and from then on the accessor records every lasso from the moment
`plot` renders -- long before the user typed a word -- so the gesture is still there
when the tool finally reads it.

## 3. A registered tool that moves a widget

**The idea**: `chatlas.Chat.register_tool()` takes a plain Python function -- type hints
and a docstring become the tool's schema -- and the model decides when to call it. The
tool body is ordinary Python: read the argument, validate it, then write to the
widget's live state through `.widget`, the same in-place idiom every linked-view example
in this roster uses.

```{.python file="examples/03_llm_tool_drives_map.py"}
# Register a tool the model can call to move the map. The tool validates
# `city` against a fixed allow-list before touching the widget -- the model's
# argument is untrusted text, so never pass it straight into widget state
# (or, worse, a file path, a URL, or a SQL string) without checking it first.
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

"fly to nairobi please" moves the *same* `Map` instance (no re-render, so any other
in-progress state would survive too):

![before](img/03_tool_before.webp)
![after: the model called fly_to and the map moved](img/03_tool_after.webp)

shinychat's chat bubble discloses the call ("Used `fly_to`") before the model's
follow-up text -- useful for a reader checking that the map moved *because* the tool
ran, not because the model described moving it. The allow-list check is the whole
safety story here: asked to "fly to `../../etc/passwd`", the tool returned `"Unknown
city '../../etc/passwd'. Valid cities: paris, tokyo, nairobi, san francisco."` and the
model relayed that back instead of touching the widget -- see
[Pitfalls](#pitfalls) for why this check belongs in the tool, not in the prompt.

## 4. A combined app: map, chart, and chat agree

**The idea**: put a map, a chart that reactively summarizes the map's current viewport
([Linking widgets, pattern 3](../linked-views/index.md#3-viewport--whats-visible-summary)),
and a chat with two tools -- one that *reads* the same viewport accessor the chart
reads, one that *writes* to the map -- in one app. The chart and the chat's answers are
guaranteed to agree, because both read `map.bounds()`.

```{.python file="examples/04_map_chart_chat_combined.py"}
# A realistic combination: pan/zoom the map, read a plotly bar chart of
# what's visible, or just ask the chat -- "summarize_view" reads the SAME
# map.bounds() accessor the chart uses (read on demand, from inside a tool
# call, with no warm-up read needed), so the chat's answer and the chart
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

After `fly_to` moves the map, the bar chart drops to a single evening pod -- not because
anything told it to, but because `chart()` and `fly_to()` both ultimately depend on
`map.bounds()`, and `fly_to` only ever writes to `map.widget.center`/`.zoom`, never to
`bounds` itself. That one-way data flow (tool writes center/zoom &rarr; browser reports a
new viewport &rarr; `bounds()` updates &rarr; chart and `summarize_view()` both see the new
value) is what keeps this from being a loop -- see [Pitfalls](#pitfalls).

`summarize_view()` is itself another read-on-demand case: nothing reads `map.bounds()`
until a tool call does. `bounds()` has no seeded value of its own -- it cancels until the
browser reports its first viewport -- but that report arrives within a fraction of a
second of the map rendering, well before a user can type a question, so asking "what's
visible" as the very first thing in the session already gets the right answer.

This app is a reasonable template for "point an LLM at a map app," but it is not
gallery-polished (a single hardcoded place list, two tools, no error recovery beyond the
allow-list message). It stays in `examples/` rather than being promoted to
`gallery/showcases/` as-is.

## Pitfalls

**Keep the model's context bounded, whatever shape it takes.** Every example above hands
the model either a capped, known-small payload or a computed statistic -- never an
unbounded dump of a selection that could be huge. Example 2's `get_selection()` returns
the lassoed rows themselves (not a summary -- a model answering "why" needs the actual
countries, not someone else's arithmetic on them), but that's only safe because 2007
gapminder has a fixed 142 rows; a lasso over 50,000 points, or a querychat query that
matches most of a large table, needs a cap (`.head(n)`) or an aggregate
(`value_counts()`, a mean) instead, computed from whatever the prompt actually needs. If
you rely on a dataset's small fixed size to skip capping, say so in a comment the way
example 2 does -- the next person to copy the pattern onto a bigger table needs to know
that assumption existed. Either way, never interpolate `df.to_string()` or
`df.to_json()` of an unbounded frame into a prompt.

**Validate every tool argument before it touches a widget.** The model's tool call
arguments are no more trustworthy than any other text a remote system handed you --
`fly_to`'s allow-list check (example 3) is the whole defense, and it is checked, not
suggested in a system prompt (a system prompt is guidance, not enforcement; the model
can still emit anything the tool's schema allows). The same applies doubly to anything
that ends up in a file path, a URL, or a SQL string. On that last point: if a tool
builds its own SQL from the model's arguments, note the quak and mosaic DuckDB lockdown
finding: `render_quak` and `render_mosaic_widget`'s *browser-sent* SQL path was found
to allow arbitrary file reads before a fix landed. querychat's own SQL tool does not have this
problem out of the box: its DuckDB connection is locked down
(`enable_external_access = false`, `disabled_filesystems = 'LocalFileSystem'`, extension
autoloading off) and non-`SELECT` statements are rejected before a query ever runs (see
`querychat/_datasource.py`'s `duckdb_lock_down()` and `querychat/_utils.py`'s
`check_query()` in the installed package). That is a property of querychat, not of
shinywidgets or of LLM tool-calling in general -- a tool you write yourself that builds
its own SQL needs the same lockdown applied by hand.

**Tool calls run outside the reactive graph.** `shinychat` streams a `client=` chat's
reply (and therefore runs every tool call the model makes along the way) inside a
`reactive.extended_task`, so a long turn doesn't block the rest of the app. An extended
task's body runs under a context that refuses *any* reactive read outright --
immediately, with a `RuntimeError`, not a silent miss -- so a tool that reads an
accessor has to do that read inside `with reactive.isolate():` first. Example 2's
`get_selection()` and example 4's `summarize_view()` both need it for exactly this
reason; example 3's `fly_to` doesn't, because it only *writes* to the widget, and
isolate only matters for reads. (Run either reading example with the `isolate()` removed
to see the `RuntimeError` yourself.)

**Reactive loops: writing state that an accessor reads.** This is the same hazard
[Writing back](../updating-in-place/index.md#writing-back) already covers for
non-LLM code, and it lives in reactive effects, not in tool calls. A tool's reads are
isolated (the previous pitfall) and the tool only runs when the model calls it, so a
tool that reads `bounds()` and writes something feeding back into `bounds()` just
answers from whatever the state is at call time -- it cannot subscribe to the accessor
and re-run itself. The effect version is the dangerous one: an `@reactive.effect` that
reads an accessor and writes state the accessor depends on hangs the way an unguarded
`count.set(count() + 1)` effect does -- silently, with no error, pinning a CPU core (the
itables and mosaic guides each hit a case of exactly that shape). Example 4's tools stay
clear of either shape: `fly_to` only ever writes `center`/`zoom`; `summarize_view` only
ever *reads* `bounds()`.

**Latency and streaming.** A tool-calling turn is at least two model round trips (decide
to call a tool, then respond to its result). The accessor read adds nothing to that: the
widget has already synced the lasso to the server as the user drew it, so example 2's
`get_selection()` reads the selection already sitting on the server the moment the model
calls it.
`Chat(id, client=...)` streams the reply automatically, token by token, so the user
doesn't stare at a blank bubble for the whole turn -- every example above gets this for
free; call `chat.append_message_stream()` yourself only when you're driving the chat
without `client=`. `shinychat` also discloses tool calls in the UI ("Used `fly_to`")
automatically when using `register_tool` through `client=`, which doubles as a debugging
aid: if a widget didn't update, check whether the chat shows the tool was actually
called.

## Where to go next

- [Reacting to widgets](../reacting-to-widgets/index.md) for the accessor mental
  model every example here relies on -- especially
  [Read on demand](../reacting-to-widgets/index.md#read-on-demand), what a re-render
  keeps versus re-seeds, re-fire and clearing, rate limits, and writing back without
  looping.
- [Linking widgets](../linked-views/index.md) for the non-LLM version of pattern 4
  here (viewport &rarr; summary) and six more coordination shapes to reuse as chat tools.
- The [plotly](../../widgets/plotly/index.md), [itables](../../widgets/itables/index.md), and
  [ipyleaflet](../../widgets/ipyleaflet/index.md) guides for the full accessor reference on each
  widget used above.
