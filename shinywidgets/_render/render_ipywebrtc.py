from __future__ import annotations

from typing import TYPE_CHECKING, Optional, TypeVar, Union, cast

from .._ipywebrtc import IPYWEBRTC_ACCESSORS
from .._render_widget_base import render_widget_base

if TYPE_CHECKING:
    from ipywebrtc import MediaStream, Recorder
else:
    MediaStream = Recorder = object


# String bound for the same reason as PlotlyValueT (ipywebrtc is optional).
# Both streams and recorders are returned as-is (no coercion), so this bounds
# both the render function's value and the rendered widget.
IpywebrtcValueT = TypeVar("IpywebrtcValueT", bound="Union[MediaStream, Recorder]")


class render_ipywebrtc(render_widget_base[IpywebrtcValueT, IpywebrtcValueT]):
    """
    Reactively render an [ipywebrtc](https://github.com/maartenbreddels/ipywebrtc)
    media stream or recorder -- the way to get a user's camera or microphone
    into a Shiny app.

    `@render_ipywebrtc` is a decorator that creates a **render function** -- a
    function that returns the widget to display and re-runs when the reactive
    values it reads change:

    ```python
    from ipywebrtc import CameraStream, ImageRecorder

    from shinywidgets import render_ipywebrtc

    camera = CameraStream(constraints={"audio": False, "video": True})


    @render_ipywebrtc
    def cam():
        return camera


    @render_ipywebrtc
    def snapshot():
        return ImageRecorder(stream=camera)
    ```

    The render function should return an ipywebrtc `MediaStream` --
    `CameraStream` (webcam/microphone), `VideoStream`, `ImageStream`,
    `AudioStream`, or `WidgetStream` (any other widget as the source) -- or a
    `Recorder` over one of them: `ImageRecorder` (snapshots), `VideoRecorder`,
    or `AudioRecorder` (requires ``pip install 'shinywidgets[ipywebrtc]'``).
    Streams fill their container (preserving aspect ratio); an explicit
    ``output_widget(height=...)`` or widget ``layout`` height is respected.

    Camera and microphone capture needs a **secure context**: the app must be
    served over HTTPS (or from ``localhost``), and the user must grant the
    browser's permission prompt. Recording formats depend on the browser's
    `MediaRecorder` support (webm in Chrome/Firefox; Safari needs mp4) -- set
    the recorder's ``format`` trait accordingly.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered widget instance. Widget state can also be read
    reactively with ``.read("some_trait")`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: the output has methods that read what
    the recorder does, much like ``input.my_slider()`` reads an input. Call
    them in a reactive function (a ``@render.*`` function,
    ``@reactive.calc``, or ``@reactive.effect``), which then re-runs whenever
    a recording starts, stops, or completes:

    * ``recording()``: whether the recorder is currently recording.
    * ``data()``: the recorded bytes (a PNG snapshot, webm video/audio, ...),
      ``None`` until the first recording completes.

    Both only apply to recorders; reading them on a stream output raises an
    error pointing at the recorder classes. A re-render builds a new widget,
    so ``data()`` starts over at ``None``. Note that ``recording()`` only
    tracks Python-driven recording: the recorder's own record button doesn't
    sync its state back (ipywebrtc's view never saves it), so after a
    browser-driven recording, ``data()`` -- not ``recording()`` -- is the
    signal that it completed.

    **Mutating the widget**: use `.widget` to update the rendered widget in
    place; trait changes on the widget are synced to the browser. Setting
    ``.widget.recording = True`` (or ``False``) starts and stops the recorder
    from Python. Start and stop must happen in **separate reactive flushes**
    (e.g., behind two buttons): sends are deferred to the end of a flush, so
    setting ``recording = True`` and then ``recording = False`` inside one
    effect (even with an ``await asyncio.sleep()`` between them) delivers both
    back-to-back and produces an empty, header-only file.

    **Where the recorded data lives**: ipywebrtc delivers the bytes on the
    recorder's *child* widget (``recorder.image.value``,
    ``recorder.video.value``, or ``recorder.audio.value``), not on the
    recorder itself -- which is why ``reactive_read(recorder, "image")``
    never refires. The ``data()`` accessor reads the right place; decode the
    bytes according to the recorder's ``format`` (e.g., ``png`` ->
    ``PIL.Image.open(io.BytesIO(...))``; ``webm`` -> ffmpeg or a
    transcription service).

    **Upstream status**: ipywebrtc's latest release is from 2021 and the
    project is unmaintained. The released artifact works with current
    ipywidgets (which is why this renderer exists), but future ipywidgets
    changes could break it without a fix upstream.

    Parameters
    ----------
    width
        A CSS length unit (e.g., ``"400px"`` or ``"100%"``) for the output's width.
    height
        A CSS length unit for the output's height. When ``None`` (the default), the
        output is designed to fill the height of its parent container (see ``fill``
        and ``fillable``).
    fill
        Whether the output should grow or shrink to fit its parent container. When
        ``None`` (the default), this is ``True`` if ``height`` is not specified.
    fillable
        Whether the output container should fill available space (scrolling its
        contents on overflow). When ``None`` (the default), this is ``True`` if
        ``height`` is not specified.
    rate_policy
        How to rate-limit :func:`~shinywidgets.reactive_read` on this
        renderer's widget: ``"debounce"`` or ``"throttle"``. ``None`` (the
        default) applies no limit unless ``rate_delay`` is given. This
        renderer's own accessors report discrete events, so they aren't
        rate-limited.
    rate_delay
        The rate-limit window in seconds. ``0`` disables rate limiting.

    Each accessor can also be read by name -- ``out.read("data")`` -- which
    also accepts the widget's bare synced-trait names.

    Examples
    --------
    ```python
    from ipywebrtc import CameraStream, ImageRecorder
    from shiny import App, render, ui
    from shinywidgets import output_widget, render_ipywebrtc

    app_ui = ui.page_fluid(
        output_widget("cam"),
        output_widget("snapshot"),
        ui.output_text_verbatim("snapshot_info"),
    )


    def server(input, output, session):
        camera = CameraStream(constraints={"audio": False, "video": True})

        @render_ipywebrtc
        def cam():
            return camera

        @render_ipywebrtc
        def snapshot():
            return ImageRecorder(stream=camera, format="png")

        @render.text
        def snapshot_info():
            data = snapshot.data()
            return "No snapshot yet" if data is None else f"{len(data)} bytes of PNG"


    app = App(app_ui, server)
    ```

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = IPYWEBRTC_ACCESSORS

    def recording(self) -> bool:
        """
        Whether the recorder is currently recording, as ipywebrtc syncs it:
        ``True`` after recording starts from Python (``.widget.recording =
        True``) and ``False`` again once the browser reports the recording
        complete. ``False`` from the start (a fresh recorder isn't
        recording). Attaches at render, seeded with the recorder's current
        state, so a recording started before the first read is reflected in
        that read.

        The recorder's own record button does *not* sync its state
        (ipywebrtc's view sets the trait in the browser without saving it),
        so a browser-driven recording never shows up here -- read
        :meth:`data` to react when one completes.

        Reading this on a media stream output (e.g., a `CameraStream`)
        raises an error: streams have no recording state.
        """
        return cast(bool, self._read_accessor("recording"))

    def data(self) -> Optional[bytes]:
        """
        The most recent recording's bytes, or ``None`` until the first
        recording completes.

        Reads the recorder's child widget (``recorder.image``,
        ``recorder.video``, or ``recorder.audio``), whose ``value`` trait is
        where ipywebrtc delivers the bytes -- reading the recorder itself
        (e.g., ``reactive_read(recorder, "image")``) never refires. Decode
        according to the recorder's ``format`` trait: ``png``/``jpg`` open
        with ``PIL.Image.open(io.BytesIO(data))``; ``webm``/``mp4`` pass to
        ffmpeg or a transcription service. A re-render builds a new recorder,
        so the value starts over at ``None``. Identical back-to-back
        recordings (e.g., two snapshots of an unchanging scene) don't
        re-trigger readers.

        Reading this on a media stream output (e.g., a `CameraStream`)
        raises an error: streams record nothing. The bytes sync to Python
        whether or not this accessor is read (ipywebrtc's design), so it
        isn't opt-in.
        """
        return cast(Optional[bytes], self._read_accessor("data"))
