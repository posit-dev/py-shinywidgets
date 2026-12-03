from __future__ import annotations

import asyncio

import pytest
import shinywidgets._render.render_ipywebrtc as rw
import shinywidgets._render_widget_base as rwb
from ipywidgets import HTML, Layout
from shiny.session import session_context

pytest.importorskip("ipywebrtc")


def render_one(renderer: rwb.render_widget_base, value: object) -> dict[str, object]:
    @renderer
    def _():  # noqa: ANN202
        return value

    return asyncio.run(renderer._render())  # type: ignore


def test_render_ipywebrtc_is_render_widget_base() -> None:
    renderer = rw.render_ipywebrtc()
    assert isinstance(renderer, rwb.render_widget_base)


def test_render_ipywebrtc_passes_widget_through(widget_session) -> None:
    from ipywebrtc import CameraStream

    r = rw.render_ipywebrtc()
    with session_context(widget_session):
        camera = CameraStream(constraints={"audio": False, "video": True})
        res = render_one(r, camera)

    assert res is not None
    assert r.widget is camera
    assert res["widget_pkg"] == "ipywebrtc"
    # The output fills its container (the media element keeps its aspect
    # ratio inside it, via the shinywidgets-ipywebrtc CSS)
    assert res["fill"] is True


def test_render_ipywebrtc_accepts_streams_and_recorders(widget_session) -> None:
    from ipywebrtc import (
        AudioRecorder,
        CameraStream,
        ImageRecorder,
        VideoRecorder,
        WidgetStream,
    )

    with session_context(widget_session):
        camera = CameraStream()
        widgets = [
            camera,
            WidgetStream(widget=HTML("hi")),
            ImageRecorder(stream=camera),
            VideoRecorder(stream=camera),
            AudioRecorder(stream=camera),
        ]
        for widget in widgets:
            r = rw.render_ipywebrtc()
            res = render_one(r, widget)
            assert res is not None
            assert r.widget is widget


def test_ipywebrtc_layout_defaults_add_fill_class(widget_session) -> None:
    from ipywebrtc import CameraStream, ImageRecorder

    with session_context(widget_session):
        for widget in (CameraStream(), ImageRecorder()):
            _, fill = rwb.set_layout_defaults(widget)
            assert fill is True
            assert "shinywidgets-ipywebrtc" in widget._dom_classes


def test_ipywebrtc_layout_defaults_respect_explicit_height(widget_session) -> None:
    from ipywebrtc import CameraStream

    with session_context(widget_session):
        camera = CameraStream(layout=Layout(height="300px"))
        _, fill = rwb.set_layout_defaults(camera)

    assert fill is False
    # The marker class still applies (an explicit output height sizes the
    # media element through the same CSS)
    assert "shinywidgets-ipywebrtc" in camera._dom_classes
