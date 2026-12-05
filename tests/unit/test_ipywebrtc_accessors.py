from __future__ import annotations

from typing import List

import pytest
import shinywidgets._ipywebrtc as si
import shinywidgets._render.render_ipywebrtc as rw
from shiny import Session
from shiny.session import session_context

pytest.importorskip("ipywebrtc")

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
WEBM = b"\x1aE\xdf\xa3" + b"\x00" * 100


def make(session: Session, cls: type, **kwargs: object):
    with session_context(session):
        return cls(**kwargs)


def test_data_widget_per_recorder_class(widget_session: Session) -> None:
    from ipywebrtc import AudioRecorder, ImageRecorder, VideoRecorder

    rec = make(widget_session, ImageRecorder)
    assert si.data_widget(rec) is rec.image
    rec = make(widget_session, VideoRecorder)
    assert si.data_widget(rec) is rec.video
    rec = make(widget_session, AudioRecorder)
    assert si.data_widget(rec) is rec.audio


def test_data_widget_raises_for_streams(widget_session: Session) -> None:
    from ipywebrtc import CameraStream

    camera = make(widget_session, CameraStream)
    with pytest.raises(TypeError, match="requires an ipywebrtc Recorder"):
        si.data_widget(camera)


def test_data_attach_seeds_none_and_emits_bytes(widget_session: Session) -> None:
    from ipywebrtc import ImageRecorder

    rec = make(widget_session, ImageRecorder)
    emitted: List[object] = []
    detach = si.DATA.attach(rec, emitted.append)
    # Nothing recorded yet: the child's `value` starts out empty
    assert emitted == [None]
    # What the browser does when a snapshot completes
    rec.image.value = memoryview(PNG)
    assert emitted == [None, PNG]
    # The accessor reports plain bytes, not the trait's memoryview
    assert type(emitted[1]) is bytes
    detach()
    rec.image.value = memoryview(WEBM)
    assert emitted == [None, PNG]


def test_data_follows_a_replaced_child(widget_session: Session) -> None:
    from ipywebrtc import ImageRecorder
    from ipywidgets import Image

    rec = make(widget_session, ImageRecorder)
    old_child = rec.image
    emitted: List[object] = []
    detach = si.DATA.attach(rec, emitted.append)
    rec.image.value = memoryview(PNG)
    assert emitted == [None, PNG]

    # The child trait is settable post-construction, and ipywebrtc delivers
    # new captures to the current child (rebinding its own autosave observer
    # on swap), so the accessor follows the replacement: the new (empty)
    # child seeds None and the old child's updates stop firing
    rec.image = make(widget_session, Image)
    assert emitted == [None, PNG, None]
    old_child.value = memoryview(WEBM)
    assert emitted == [None, PNG, None]
    rec.image.value = memoryview(WEBM)
    assert emitted == [None, PNG, None, WEBM]

    detach()
    rec.image.value = memoryview(PNG)
    rec.image = make(widget_session, Image)
    assert emitted == [None, PNG, None, WEBM]


def test_data_seed_reflects_a_recording_made_before_attach(
    widget_session: Session,
) -> None:
    from ipywebrtc import ImageRecorder

    rec = make(widget_session, ImageRecorder)
    rec.image.value = memoryview(PNG)
    emitted: List[object] = []
    si.DATA.attach(rec, emitted.append)
    assert emitted == [PNG]


def test_data_seed_none_when_value_emptied(widget_session: Session) -> None:
    from ipywebrtc import ImageRecorder

    rec = make(widget_session, ImageRecorder)
    rec.image.value = memoryview(PNG)
    rec.image.value = memoryview(b"")
    emitted: List[object] = []
    si.DATA.attach(rec, emitted.append)
    assert emitted == [None]


def test_recording_attach_seeds_and_follows_the_trait(widget_session: Session) -> None:
    from ipywebrtc import VideoRecorder

    rec = make(widget_session, VideoRecorder)
    emitted: List[object] = []
    detach = si.RECORDING.attach(rec, emitted.append)
    assert emitted == [False]
    rec.recording = True
    assert emitted == [False, True]
    rec.recording = False
    assert emitted == [False, True, False]
    detach()
    rec.recording = True
    assert emitted == [False, True, False]


def test_recording_seed_reflects_prerecording_state(widget_session: Session) -> None:
    from ipywebrtc import VideoRecorder

    rec = make(widget_session, VideoRecorder, recording=True)
    emitted: List[object] = []
    si.RECORDING.attach(rec, emitted.append)
    assert emitted == [True]


def test_attach_raises_for_streams(widget_session: Session) -> None:
    from ipywebrtc import CameraStream

    camera = make(widget_session, CameraStream)
    with pytest.raises(TypeError, match="`recording\\(\\)` requires an ipywebrtc"):
        si.RECORDING.attach(camera, lambda _: None)
    with pytest.raises(TypeError, match="`data\\(\\)` requires an ipywebrtc"):
        si.DATA.attach(camera, lambda _: None)


def test_accessor_specs() -> None:
    assert si.RECORDING.kind == "state" and si.RECORDING.priority == "input"
    assert si.DATA.kind == "state" and si.DATA.priority == "input"
    # The recorded bytes sync to Python regardless of reads (the browser
    # writes the child widget's `value` directly), so opt-in would gate
    # nothing
    assert si.DATA.opt_in is False
    # Recording completion is a discrete event, not a stream: no rate limit
    assert si.DATA.rate_policy is None
    assert si.RECORDING.rate_policy is None


def test_renderer_accessors_round_trip_and_follow_rerender(
    widget_session: Session,
) -> None:
    from ipywebrtc import ImageRecorder

    rec = make(widget_session, ImageRecorder)
    r = rw.render_ipywebrtc()
    r._widget = rec  # stands in for _render()
    r._accessors.on_render(rec)
    assert r.recording() is False
    assert r.data() is None

    rec.recording = True
    assert r.recording() is True
    rec.image.value = memoryview(PNG)
    assert r.data() == PNG

    # A re-render with a fresh recorder: the new widget's attach seeds its
    # own (empty) state
    rec2 = make(widget_session, ImageRecorder)
    r._widget = rec2
    r._accessors.on_render(rec2)
    assert r.recording() is False
    assert r.data() is None
    # The old recorder's handler is gone
    rec.image.value = memoryview(WEBM)
    rec.recording = True
    assert r.data() is None
    assert r.recording() is False
    rec2.image.value = memoryview(WEBM)
    assert r.data() == WEBM


def test_renderer_accessors_raise_on_stream_outputs(widget_session: Session) -> None:
    from ipywebrtc import CameraStream

    camera = make(widget_session, CameraStream)
    r = rw.render_ipywebrtc()
    r._widget = camera  # stands in for _render()
    r._accessors.on_render(camera)
    with pytest.raises(TypeError, match="requires an ipywebrtc Recorder"):
        r.data()
    with pytest.raises(TypeError, match="requires an ipywebrtc Recorder"):
        r.recording()
