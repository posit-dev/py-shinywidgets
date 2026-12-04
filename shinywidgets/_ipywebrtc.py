"""
Accessors for `render_ipywebrtc`, backed by ipywebrtc's `Recorder` widgets.

Recorded media doesn't land on the recorder itself: the browser writes the
bytes to the *child* widget's `value` trait (`recorder.image.value`,
`recorder.video.value`, or `recorder.audio.value`, depending on the recorder)
and calls `save_changes()` on that child. So `reactive_read(recorder, "image")`
-- the natural thing to reach for -- reads the `Instance` trait holding the
child widget, which never changes, and never refires. `data()` attaches to the
child's `value` instead, which is the read users actually mean.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Union, cast

from ipywidgets import Widget

from ._accessors import AccessorSpec, Emit

if TYPE_CHECKING:
    from ipywebrtc import Recorder
    from ipywidgets.widgets import Audio, Image, Video

    # The media widgets a Recorder's bytes land on (see the module docstring);
    # plain `Widget` has no `value` trait
    MediaChild = Union[Image, Video, Audio]

# The Recorder subclass's trait holding the child widget whose `value` receives
# the recorded bytes (ImageRecorder.image, VideoRecorder.video,
# AudioRecorder.audio)
_DATA_CHILDREN = ("image", "video", "audio")


def data_widget(widget: Widget) -> "MediaChild":
    """
    The child widget whose `value` trait receives a `Recorder`'s recorded
    bytes (e.g. `ImageRecorder.image`).

    Raises a helpful error for widgets that aren't recorders (e.g. a
    `CameraStream`), so an accessor read fails with guidance rather than an
    `AttributeError`.
    """
    return cast("MediaChild", getattr(widget, data_child_name(widget)))


def data_child_name(widget: Widget) -> str:
    """
    The name of the `Recorder` trait holding the child widget whose `value`
    receives the recorded bytes (`"image"`, `"video"`, or `"audio"`).

    Raises the same helpful error as `data_widget()` for widgets that aren't
    recorders.
    """
    from ipywebrtc import Recorder

    if isinstance(widget, Recorder):
        for name in _DATA_CHILDREN:
            if isinstance(getattr(widget, name, None), Widget):
                return name
    raise TypeError(
        f"`data()` requires an ipywebrtc Recorder (e.g., `ImageRecorder`, "
        f"`VideoRecorder`, `AudioRecorder`), but the rendered widget is a "
        f"`{type(widget).__name__}`. A media stream has no recorded data -- "
        "render a Recorder whose `stream` is this widget instead."
    )


def require_recorder(widget: Widget) -> "Recorder":
    from ipywebrtc import Recorder

    if not isinstance(widget, Recorder):
        raise TypeError(
            f"`recording()` requires an ipywebrtc Recorder (e.g., "
            f"`ImageRecorder`, `VideoRecorder`, `AudioRecorder`), but the "
            f"rendered widget is a `{type(widget).__name__}`. A media stream "
            "is always streaming; it has no recording state."
        )
    return widget


def attach_recording(widget: Widget, emit: Emit) -> Callable[[], None]:
    recorder = require_recorder(widget)

    def on_change(change: dict[str, object]) -> None:
        emit(change["new"])

    recorder.observe(on_change, "recording")
    # Seed the current state, so a recording started before the accessor's
    # first read is reflected in that read (and a re-rendered fresh recorder
    # reports its False)
    emit(recorder.recording)
    return lambda: recorder.unobserve(on_change, "recording")


def attach_data(widget: Widget, emit: Emit) -> Callable[[], None]:
    name = data_child_name(widget)
    child = cast("MediaChild", getattr(widget, name))

    def on_change(change: dict[str, object]) -> None:
        emit(as_bytes(change["new"]))

    def on_child_swap(change: dict[str, object]) -> None:
        # The child trait is settable post-construction, and ipywebrtc's
        # browser code delivers new captures to the *current* child (it also
        # rebinds its own autosave observer on swap), so follow a replacement
        nonlocal child
        child.unobserve(on_change, "value")
        child = cast("MediaChild", change["new"])
        child.observe(on_change, "value")
        emit(as_bytes(child.value))

    child.observe(on_change, "value")
    widget.observe(on_child_swap, name)
    # Seed from the already-synced value: None until the first recording
    # completes (the child's `value` starts out empty)
    emit(as_bytes(child.value))

    def detach() -> None:
        child.unobserve(on_change, "value")
        widget.unobserve(on_child_swap, name)

    return detach


def as_bytes(value: object) -> bytes | None:
    """
    The recorded bytes from a child widget's `value` (a `memoryview`), or
    `None` when nothing has been recorded yet (the trait starts out empty).
    """
    if not isinstance(value, (bytes, bytearray, memoryview)) or len(value) == 0:
        return None
    return bytes(value)


RECORDING = AccessorSpec(
    name="recording",
    kind="state",
    attach=attach_recording,
)

DATA = AccessorSpec(
    name="data",
    kind="state",
    attach=attach_data,
    # The recorded bytes sync to Python whether or not anyone reads them
    # (ipywebrtc's browser code sets the child widget's `value` directly, so
    # there's nothing to mute), which is why this isn't opt-in
)

IPYWEBRTC_ACCESSORS = (RECORDING, DATA)
