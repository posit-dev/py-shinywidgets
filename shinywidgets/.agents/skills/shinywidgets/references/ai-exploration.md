# AI-assisted exploration with widgets

## Overview

Pair an LLM chat (shinychat + chatlas, or querychat) with widgets by giving
the model **tools**: functions that *read* an accessor (so the model can see
what the user lassoed, clicked, or panned to) and functions that *write* to
`.widget` in place (so the model answers by pointing — highlighting points,
flying a map). Accessors record the user's gestures from the moment the
output renders (read on demand, see `reacting-to-widgets.md`), so a tool
reads fresh state even if nothing read the accessor before. Register tools
with `chat_client.register_tool(fn)` and use `Chat(id, client=chat_client)`'s
auto-wiring — no manual `@chat.on_user_submit` handler is needed when widget
state reaches the model through tools.

## Install

```
pip install shinychat chatlas anthropic querychat
```

None of these are shinywidgets extras; `querychat` is only needed for its
pattern below. Examples need a live API key (e.g. `ANTHROPIC_API_KEY`); swap
`chatlas.ChatAnthropic` for another chatlas client to change providers.

## A tool that reads a widget

Three pieces: an accessor (opt-in via `listen_to` where the widget requires
it), a plain function with a good docstring that reads it, and a chat whose
client has the tool registered. Wrap the accessor read in
`reactive.isolate()` — currently required to read reactive values from a
chat tool:

```python
import chatlas
from shiny import reactive
from shinychat.express import Chat

from shinywidgets import render_plotly


@render_plotly(listen_to=["selected_rows"])
def plot(): ...


def get_selection() -> str:
    """The rows the user lassoed on the scatter plot."""
    with reactive.isolate():
        rows = plot.selected_rows(df)
    return rows.to_csv(index=False)


client = chatlas.ChatAnthropic(model="claude-haiku-5-5", system_prompt="...")
client.register_tool(get_selection)

chat = Chat("chat", client=client, greeting="Lasso some points, then ask me.")
chat.ui()
```

## A tool that changes a widget

The tool body is ordinary Python: validate the model's argument, then write
to `.widget` in place. **The model's arguments are untrusted text** — the
system prompt is guidance, not enforcement, so check in the tool itself:
intersect names with known data and report misses back (so the model can
correct itself), or validate against an allow-list before touching widget
state (and doubly so for anything ending up in a file path, URL, or SQL
string):

```python
PLACES = {"downtown": (45.50, -73.57, 13), "old port": (45.51, -73.55, 15)}


def fly_to(place: str) -> str:
    """
    Move the map to a named place.

    Parameters
    ----------
    place : str
        One of: downtown, old port.
    """
    key = place.strip().lower()
    if key not in PLACES:
        return f"Unknown place {place!r}. Valid places: {', '.join(PLACES)}."
    lat, lng, zoom = PLACES[key]
    map.widget.center = (lat, lng)
    map.widget.zoom = zoom
    return f"Map moved to {place} (zoom {zoom})."
```

## Several widgets, one view

Give the model a reading tool that reads the *same* accessor an output
reads — a chart filtering to `map.bounds()` and a `summarize_view()` tool
reading `map.bounds()` — and the chat's answers agree with what's on
screen. When a writing tool moves the map, the browser reports the new
viewport, `bounds()` updates, and the chart follows reactively; the tool
itself only ever writes `center`/`zoom`.

## querychat writes the queries for you

querychat packages the common "filter the data in plain English" tool:
`qc.df()` is an ordinary reactive value any renderer can read. In Express
use `querychat.express.QueryChat` (it calls `.server()` for you); pass
`tools=("filter", "query")` to skip querychat's own chart tool. Update a
chart **in place** so zoom/pan survive each new question (an effect that
reads `qc.df()` and writes `.widget` under `reactive.isolate()`); just
re-render a table — it has no camera state worth preserving.

## Pitfalls

- **Keep what a tool returns small.** Returning every selected row is fine
  for 142 countries; when a selection or query match could be large, return
  a capped sample (`.head(n)`) or a summary.
- **Validate tool arguments in the tool.** See above — anything the model
  can put in an argument will eventually appear in one.
- **Reactive loops are an `@reactive.effect` hazard, not a tool hazard.**
  Tools run on demand and accessor reads outside a reactive context don't
  subscribe, so a read-modify-write tool is safe. But an *effect* that
  writes state it also reads re-triggers itself silently and pins a CPU
  core — guard such writes with `reactive.isolate()` (see
  `updating-in-place.md`).
- **A missing `listen_to` fails loudly, not emptily.** Reading an opt-in
  accessor without declaring it raises `RuntimeError` naming the
  `listen_to` to add — don't misread it as "nothing is selected".

## Common mistakes

- Driving the chat manually with `@chat.on_user_submit` to inject widget
  state into the prompt when a registered tool would do — auto-wiring
  handles tool calls for you. (Manual driving is for splicing state into
  every prompt's text, a pattern the tools approach usually replaces.)
- Forgetting `reactive.isolate()` around an accessor read inside a tool.
- Returning an unbounded data frame from a tool that can select or match
  many rows.

**More:** <https://shinywidgets.org/guide/ai-exploration/>
