# AI-assisted exploration with widgets

## Overview

An LLM chat (shinychat + chatlas, or querychat) pairs naturally with
shinywidgets: the model **reads** what the user did to a widget (a lasso, a
click, a pan) through the same reactive accessors app code uses, and
**writes** back to the widget's live state through `.widget` in a registered
tool. The enabler is **read on demand** (see `reacting-to-widgets.md`): an
accessor records the user's gestures from the moment the output renders —
provided `listen_to` was declared up front where the widget requires it — so
a `chat.on_user_submit` handler or a tool call can read it for the first
time long after the gesture happened, with nothing lost in between.

## Install

```
pip install querychat shinychat chatlas anthropic
```

None of these are shinywidgets extras. `shinychat` ships the chat UI and
`Chat` server class; `chatlas` is the LLM client; `querychat` is a
natural-language-to-SQL layer. Every example needs a live API key (e.g.
`ANTHROPIC_API_KEY`); without one the app still renders, only chat turns
fail.

## querychat's filtered frame drives widgets

`qc.df()` is an ordinary reactive value, so any renderer reads it with no
querychat-specific code. In Express use `querychat.express.QueryChat` (it
calls `.server()` for you and hands you `qc.df()` directly); pass
`tools=("filter", "query")` to skip querychat's own chart tool. Update a
chart **in place** so zoom/pan survive each new question; just re-render a
table — it has no camera state worth preserving:

```python
import chatlas
from querychat.express import QueryChat
from shiny import reactive
from shinywidgets import render_plotly

qc = QueryChat(df, "df", client=chatlas.ChatAnthropic(), tools=("filter", "query"))


@render_plotly
def scatter(): ...


@reactive.effect
def _highlight_matches():
    matched = set(qc.df()["country"])
    with reactive.isolate():
        scatter.widget.data[0].marker.color = [
            "#e41a1c" if c in matched else "#ccc" for c in df["country"]
        ]
```

## A widget's selection becomes chat context

The reverse direction: read an accessor inside the chat's submit handler
and splice a **summary** — never raw rows — into the prompt.
`shinychat.Chat(id, client=...)` auto-wires submission, but that only works
when the model's reply needs nothing beyond the user's literal text; when
the prompt needs widget state spliced in, drive the chat manually:

```python
import chatlas
from shiny.express import ui
from shinychat.express import Chat

from shinywidgets import render_plotly

chat_client = chatlas.ChatAnthropic(system_prompt="...")


@render_plotly(listen_to=["selected"])
def plot(): ...


chat = Chat("chat")
chat.ui()


@chat.on_user_submit
async def _respond(user_input: str):
    rows = plot.selected_rows(df)
    summary = (
        f"{len(rows)} rows, mean y {rows['y'].mean():.1f}"
        if not rows.empty
        else "Nothing is selected."
    )
    prompt = f"Selection summary: {summary}\n\nQuestion: {user_input}"
    await chat.append_message_stream(await chat_client.stream_async(prompt))
```

`listen_to=["selected"]` is declared once, up front — from then on the
accessor records every lasso whether or not anything has read it yet, so
the first read can happen after the user's first message.

## A registered tool moves a widget

`chat_client.register_tool(fn)` turns a plain Python function (type hints +
docstring become the schema) into a tool the model calls. The tool body is
ordinary Python: **validate the argument first — the model's arguments are
untrusted text** — then write to `.widget` in place:

```python
CITIES = {"paris": (48.86, 2.35, 11), "tokyo": (35.68, 139.65, 10)}


def fly_to(city: str) -> str:
    """
    Move the map to a named city.

    Parameters
    ----------
    city : str
        One of: paris, tokyo.
    """
    key = city.strip().lower()
    if key not in CITIES:
        return f"Unknown city {city!r}. Valid cities: {', '.join(CITIES)}."
    lat, lng, zoom = CITIES[key]
    map.widget.center = (lat, lng)
    map.widget.zoom = zoom
    return f"Map moved to {city} (zoom {zoom})."


chat_client.register_tool(fly_to)
```

shinychat discloses the call in the UI ("Used `fly_to`") — which doubles as
a debugging aid: if a widget didn't update, check the tool was actually
called.

## Tools and outputs agree when they read the same accessor

Give the model a *reading* tool that reads the same accessor an output
reads — a chart filtering to `map.bounds()` and a `summarize_view()` tool
reading `map.bounds()` — and the chat's answers are guaranteed to agree
with what's on screen. Keep the flow one-way: a writing tool sets
`center`/`zoom`; the browser reports a new viewport; `bounds()` updates;
readers see the new value. Tools run outside any reactive context, so wrap
their accessor reads in `reactive.isolate()`.

## Pitfalls

- **Send summaries, not rows.** A lasso over 50,000 points or a querychat
  match over most of a table blows up the prompt. Compute what the prompt
  needs (counts, aggregates, a few representative rows); never interpolate
  `df.to_string()`/`df.to_json()`.
- **Validate tool arguments in the tool, not the system prompt.** A system
  prompt is guidance, not enforcement. Goes double for arguments that end
  up in a file path, URL, or SQL string — a tool that builds its own SQL
  needs a locked-down DuckDB connection (querychat's own SQL tool already
  is: external access off, non-`SELECT` rejected).
- **Reactive loops.** A tool writing a widget trait is just another write;
  the same `reactive.isolate()` discipline as `updating-in-place.md`
  applies. Never write state that feeds back into an accessor the same
  tool reads — it hangs silently, pinning a CPU core.
- **Latency.** A tool-calling turn is at least two model round trips; a
  lasso-to-chat turn adds a websocket round trip for the accessor. Always
  stream (`chat.append_message_stream(...)`).

## Common mistakes

- Using `Chat("chat", client=...)`'s auto-wiring and then wondering why the
  model can't see the widget — auto-wiring sends only the user's text; use
  `@chat.on_user_submit` when the prompt needs widget state.
- Reading a selection accessor without declaring `listen_to` on the
  decorator and getting an empty result.
- Dumping a raw data frame into the prompt instead of a computed summary.

**More:** <https://shinywidgets.org/guide/ai-exploration/>
