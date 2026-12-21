from __future__ import annotations

import asyncio
from typing import Any, Callable, Dict, Iterator, List, Sequence

import ipywidgets
import pytest
import shinywidgets._shinywidgets as sw
from shiny import App, Session, reactive, ui
from shiny._connection import MockConnection
from shiny.session import session_context
from shinywidgets import render_widget
from shinywidgets._accessors import AccessorSpec, Emit
from shinywidgets._comm import SharedShinyComm
from shinywidgets._config import _SETTINGS, config
from shinywidgets._render_widget_base import render_widget_base

from tests.unit._fakes import sent_json
from tests.unit.conftest import widget_test_server

Flush = Callable[[], List[Dict[str, Any]]]


class render_muting(render_widget[ipywidgets.IntSlider]):
    """A renderer that mutes the slider's `value`, for testing the plumbing."""

    def _muted_traits(self, widget: ipywidgets.IntSlider) -> Sequence[str]:
        return ["value"]


def mute_requests(
    widget_session: Session, flush: Flush, renderer: render_widget[Any]
) -> List[Dict[str, Any]]:
    @renderer
    def _() -> ipywidgets.IntSlider:
        return ipywidgets.IntSlider()

    with session_context(widget_session):
        asyncio.get_event_loop().run_until_complete(renderer._render())
    return mute_requests_in(flush())


def mute_requests_in(sent: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    custom = [
        m["content"]["data"]["content"]
        for m in sent
        if m["type"] == "shinywidgets_comm_msg"
        and m["content"]["data"].get("method") == "custom"
    ]
    return [c for c in custom if c.get("shinywidgets") == "mute"]


def test_render_asks_the_browser_to_mute_the_traits_a_renderer_names(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    requests = mute_requests(widget_session, flush_to_browser, render_muting())
    assert requests == [{"shinywidgets": "mute", "traits": ["value"]}]


def test_renderers_state_an_empty_muted_set_by_default(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    # The whole set is sent on every render (even an empty one), so a reused
    # widget's previous set is cleared
    assert mute_requests(widget_session, flush_to_browser, render_widget()) == [
        {"shinywidgets": "mute", "traits": []}
    ]


@pytest.mark.parametrize("value", ["1", "true", "TRUE"])
def test_native_events_env_var_turns_muting_off(
    widget_session: Session,
    flush_to_browser: Flush,
    monkeypatch: pytest.MonkeyPatch,
    value: str,
) -> None:
    monkeypatch.setenv("SHINYWIDGETS_NATIVE_EVENTS", value)
    assert mute_requests(widget_session, flush_to_browser, render_muting()) == [
        {"shinywidgets": "mute", "traits": []}
    ]


@pytest.mark.parametrize("value", ["", "0", "false", "no"])
def test_native_events_env_var_off_values_still_mute(
    widget_session: Session,
    flush_to_browser: Flush,
    monkeypatch: pytest.MonkeyPatch,
    value: str,
) -> None:
    monkeypatch.setenv("SHINYWIDGETS_NATIVE_EVENTS", value)
    requests = mute_requests(widget_session, flush_to_browser, render_muting())
    assert requests == [{"shinywidgets": "mute", "traits": ["value"]}]


class render_muting_switchable(render_widget[ipywidgets.IntSlider]):
    """A renderer whose muted set the test flips between renders."""

    muted: List[str] = ["value"]

    def _muted_traits(self, widget: ipywidgets.IntSlider) -> Sequence[str]:
        return self.muted


class render_muting_min(render_widget[ipywidgets.IntSlider]):
    def _muted_traits(self, widget: ipywidgets.IntSlider) -> Sequence[str]:
        return ["min"]


def test_rerender_clears_a_reused_widgets_muted_set(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    with session_context(widget_session):
        w = ipywidgets.IntSlider()

    renderer = render_muting_switchable()

    @renderer
    def _() -> ipywidgets.IntSlider:
        # Reused across renders (e.g. cached via session_lifetime())
        return w

    def render() -> None:
        with session_context(widget_session):
            asyncio.get_event_loop().run_until_complete(renderer._render())

    renderer.muted = ["value"]
    render()
    first = mute_requests_in(flush_to_browser())
    assert first == [{"shinywidgets": "mute", "traits": ["value"]}]

    # The set becoming empty must reach the browser as an explicit clear,
    # not be skipped (leaving ["value"] muted there)
    renderer.muted = []
    render()
    assert mute_requests_in(flush_to_browser())[-1] == {
        "shinywidgets": "mute",
        "traits": [],
    }


@pytest.fixture
def other_session() -> Iterator[Session]:
    session = App(ui.page_fluid(), widget_test_server)._create_session(MockConnection())
    try:
        yield session
    finally:
        asyncio.get_event_loop().run_until_complete(session.close())


def session_recorder(
    session: Session, monkeypatch: pytest.MonkeyPatch
) -> Callable[[], List[Dict[str, Any]]]:
    """A flush_to_browser-style recorder for a session other than the fixture's."""
    sent: List[Dict[str, Any]] = []

    async def record(msg_type: str, message: object) -> None:
        if msg_type.startswith("shinywidgets_comm_"):
            sent.append({"type": msg_type, **sent_json(message)})

    monkeypatch.setattr(session, "send_custom_message", record)

    def flush() -> List[Dict[str, Any]]:
        loop = asyncio.get_event_loop()
        with session_context(session):
            loop.run_until_complete(reactive.flush())
            loop.run_until_complete(session._flush_callbacks.invoke())
            loop.run_until_complete(session._flushed_callbacks.invoke())
        return sent

    return flush


def test_mute_policy_reaches_only_the_rendering_session(
    widget_session: Session,
    flush_to_browser: Flush,
    other_session: Session,
    shared_state: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a, b = widget_session, other_session
    flush_b = session_recorder(b, monkeypatch)

    # A process-global widget: its comm fans send() out to EVERY session, so
    # this is the case a mute send must not leak across
    with session_context(a), sw.shared_construction():
        w = ipywidgets.IntSlider()
    flush_to_browser()

    def render(renderer: render_widget[Any], session: Session) -> None:
        @renderer
        def _() -> ipywidgets.IntSlider:
            return w

        with session_context(session):
            asyncio.get_event_loop().run_until_complete(renderer._render())

    # b renders first, wrapping w.comm into a SharedShinyComm over both sessions
    render(render_muting_min(), b)
    assert isinstance(w.comm, SharedShinyComm)
    render(render_muting(), a)
    flush_to_browser()
    flush_b()

    # Each session's browser got only its own renderer's set: with the
    # fan-out send, both would have received both
    assert mute_requests_for(flush_to_browser(), w) == [
        {"shinywidgets": "mute", "traits": ["value"]}
    ]
    assert mute_requests_for(flush_b(), w) == [
        {"shinywidgets": "mute", "traits": ["min"]}
    ]


# ---------------------------------------------------------------------------
# Per-render mute sends: every render states the model's whole muted set
# (the browser replaces its set with each message), so two outputs showing
# the same widget simply leave the most recent render's set in place
# ---------------------------------------------------------------------------


class render_muting_value_min(render_widget[ipywidgets.IntSlider]):
    def _muted_traits(self, widget: ipywidgets.IntSlider) -> Sequence[str]:
        return ["value", "min"]


def render_once(
    renderer: render_widget_base[Any, Any], widget: Any, session: Session
) -> None:
    @renderer
    def _() -> Any:
        return widget

    rerender(renderer, session)


def rerender(renderer: render_widget_base[Any, Any], session: Session) -> None:
    with session_context(session):
        asyncio.get_event_loop().run_until_complete(renderer._render())


def mute_requests_for(
    sent: List[Dict[str, Any]], widget: ipywidgets.Widget
) -> List[Dict[str, Any]]:
    """The mute requests in `sent` addressed to `widget`'s model."""
    return [
        m["content"]["data"]["content"]
        for m in sent
        if m["type"] == "shinywidgets_comm_msg"
        and m["content"].get("comm_id") == widget.model_id
        and m["content"]["data"].get("method") == "custom"
        and m["content"]["data"]["content"].get("shinywidgets") == "mute"
    ]


def test_outputs_sharing_a_widget_last_render_wins(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    # Two renderers showing the same model can disagree on the muted set;
    # the browser keeps the most recent render's set (design doc's accepted
    # edge -- static sets computed from widget state rarely disagree)
    with session_context(widget_session):
        slider = ipywidgets.IntSlider()
    render_once(render_muting_value_min(), slider, widget_session)
    render_once(render_widget(), slider, widget_session)
    assert mute_requests_for(flush_to_browser(), slider) == [
        {"shinywidgets": "mute", "traits": ["value", "min"]},
        {"shinywidgets": "mute", "traits": []},
    ]


# ---------------------------------------------------------------------------
# Native-trait-backed accessors: an opt-in accessor whose payload IS a synced
# trait the widget sends by default mutes that trait unless it's listened to
# ---------------------------------------------------------------------------


def _watched_attach(widget: ipywidgets.IntSlider, emit: Emit) -> Callable[[], None]:
    def on_change(change: Any) -> None:
        emit(change["new"])

    widget.observe(on_change, "value")
    emit(widget.value)
    return lambda: widget.unobserve(on_change, "value")


WATCHED = AccessorSpec(
    name="watched",
    kind="state",
    attach=_watched_attach,
    opt_in=True,
    muted_trait="value",
)


class render_muting_accessor(render_widget[ipywidgets.IntSlider]):
    """A renderer with one opt-in accessor backed by the slider's `value`."""

    _accessor_specs = (WATCHED,)


def test_unlistened_native_accessor_mutes_its_trait(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    with session_context(widget_session):
        slider = ipywidgets.IntSlider()
    render_once(render_muting_accessor(), slider, widget_session)
    assert mute_requests_for(flush_to_browser(), slider) == [
        {"shinywidgets": "mute", "traits": ["value"]}
    ]


def test_listened_native_accessor_mutes_nothing(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    with session_context(widget_session):
        slider = ipywidgets.IntSlider()
    render_once(
        render_muting_accessor(listen_to=["watched"]),
        slider,
        widget_session,
    )
    assert mute_requests_for(flush_to_browser(), slider) == [
        {"shinywidgets": "mute", "traits": []}
    ]


def test_native_events_lifts_both_the_mute_and_the_gate(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    _SETTINGS.clear()
    config(native_events=True)
    try:
        r = render_muting_accessor()
        with session_context(widget_session):
            slider = ipywidgets.IntSlider()
        render_once(r, slider, widget_session)
        assert mute_requests_for(flush_to_browser(), slider) == [
            {"shinywidgets": "mute", "traits": []}
        ]
        # No listen_to, but native_events lifts the gate: the read attaches
        # and returns the seeded value instead of raising
        with session_context(widget_session):
            assert r.read("watched") == 0
    finally:
        _SETTINGS.clear()


def test_unlistened_native_accessor_read_raises_listened_error(
    widget_session: Session,
) -> None:
    r = render_muting_accessor()
    with session_context(widget_session):
        slider = ipywidgets.IntSlider()
    render_once(r, slider, widget_session)
    with pytest.raises(RuntimeError, match=r'listen_to=\["watched"\]'):
        r.read("watched")


WATCHED_ALIASED = AccessorSpec(
    name="watched",
    kind="state",
    attach=_watched_attach,
    opt_in=True,
    muted_trait="value",
    aliases=("watched_alias",),
)


class render_muting_accessor_aliased(render_widget[ipywidgets.IntSlider]):
    """Like `render_muting_accessor`, but `watched` also has a `listen_to` alias."""

    _accessor_specs = (WATCHED_ALIASED,)


def test_listen_to_alias_mutes_nothing_too(
    widget_session: Session, flush_to_browser: Flush
) -> None:
    with session_context(widget_session):
        slider = ipywidgets.IntSlider()
    render_once(
        render_muting_accessor_aliased(listen_to=["watched_alias"]),
        slider,
        widget_session,
    )
    assert mute_requests_for(flush_to_browser(), slider) == [
        {"shinywidgets": "mute", "traits": []}
    ]
