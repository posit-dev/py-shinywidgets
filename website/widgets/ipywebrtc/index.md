---
title: ipywebrtc
decorator: render_ipywebrtc
extra: shinywidgets[ipywebrtc]
category: Input & drawing
upstream: https://github.com/maartenbreddels/ipywebrtc
hero: img/02_record_video.webp
tagline: Capture a user's camera or microphone -- snapshots, video, and audio arrive in Python as bytes, ready for vision models, transcription, or storage.
accessors: [recording, data]
description: "Capture a user's camera or microphone -- snapshots, video, and audio arrive in Python as bytes, ready for vision models, transcription, or storage."
image: "img/02_record_video.webp"
---

[ipywebrtc](https://github.com/maartenbreddels/ipywebrtc) is Maarten Breddels' WebRTC bridge for Jupyter:
it turns a user's **camera or microphone** into a widget, and pairs it with recorders that capture snapshots,
video clips, or audio clips and deliver them back to Python as bytes. It is the only widget in the ecosystem
that gets webcam and microphone media into a Shiny for Python app -- which makes it the missing piece for
apps that snap a photo for a vision model, record a voice note for transcription, or archive a short clip of
what the user was doing.

`@render_ipywebrtc` renders both halves of the library: the streams (`CameraStream`, `VideoStream`,
`ImageStream`, `AudioStream`, `WidgetStream`) and the recorders (`ImageRecorder`, `VideoRecorder`,
`AudioRecorder`). It adds two things the generic `@render_widget` path lacks: a `data()` accessor that reads
the recorded bytes from the place ipywebrtc actually delivers them (not the place you'd guess -- see
[Reacting to user interaction](#reacting-to-user-interaction)), and sizing that fits the media element to its
container in filling layouts.

One thing to know up front: **ipywebrtc's last release was 0.6.0 in 2021 and the project is unmaintained.**
The released artifact works with current ipywidgets (which is why this integration exists), and the surface
shinywidgets depends on is small -- but a future ipywidgets change could break it without an upstream fix.
Also note that camera/microphone capture requires a **secure context**: your app must be served over HTTPS
(or from `localhost`), and the user must grant the browser's permission prompt.

![hero](img/02_record_video.webp)

## Installation

```sh
pip install 'shinywidgets[ipywebrtc]'
```

## Quick start

A live camera view and a snapshot button. Click the recorder's camera button; the PNG bytes arrive in Python
via the `data()` accessor. (The green test pattern below is headless Chromium's fake camera -- in a real
browser, it's the user's webcam.)

```{.python file="examples/01_quickstart.py"}
from ipywebrtc import CameraStream, ImageRecorder
from shiny.express import render, ui
from shinywidgets import render_ipywebrtc

ui.page_opts(title="ipywebrtc quickstart", fillable=True)

# Ask for the user's camera (the browser shows a permission prompt)
camera = CameraStream(constraints={"audio": False, "video": True})

with ui.card():
    ui.card_header("Camera")

    @render_ipywebrtc
    def cam():
        return camera

with ui.card():
    ui.card_header("Snapshot")
    ui.markdown("Click the recorder's camera button to take a snapshot.")

    @render_ipywebrtc
    def snapshot():
        return ImageRecorder(stream=camera, format="png")

    @render.text
    def snapshot_info():
        data = snapshot.data()
        if data is None:
            return "No snapshot yet"
        return f"{len(data):,} bytes of PNG arrived in Python"
```

![quickstart](img/01_quickstart.webp)

A `CameraStream` plays as soon as the user grants permission. The `ImageRecorder` next to it doesn't show the
live stream -- it shows the most recent snapshot (and its record/download buttons). Both widgets fill their
cards, letterboxing the video to preserve its aspect ratio; see [Layout and sizing](#layout-and-sizing).

## What you can build

### Record video clips

`VideoRecorder` captures the camera (with audio, if the stream's constraints include it) until stopped, and
delivers a webm file's bytes to Python. The recorder replays the clip in the browser too.

```{.python file="examples/02_record_video.py"}
from ipywebrtc import CameraStream, VideoRecorder
from shiny.express import render, ui
from shinywidgets import render_ipywebrtc

ui.page_opts(title="Record video from the camera", fillable=True)

camera = CameraStream(constraints={"audio": True, "video": True})

with ui.layout_columns():
    with ui.card():
        ui.card_header("Camera")

        @render_ipywebrtc
        def cam():
            return camera

    with ui.card():
        ui.card_header("Recording")
        ui.markdown("Use the recorder's red button to start and stop.")

        @render_ipywebrtc
        def rec():
            return VideoRecorder(stream=camera, format="webm")

        @render.text
        def rec_info():
            data = rec.data()
            if data is None:
                return "Nothing recorded yet"
            return f"{len(data):,} bytes of webm video arrived in Python"
```

![record video](img/02_record_video.webp)

### Record a voice note

`AudioRecorder` over an audio-only `CameraStream` captures the microphone -- the input for a
speech-to-text step (e.g. Whisper) or a voice-driven chat. Note the stream widget is never rendered: the
recorder drives `getUserMedia` from its model alone.

```{.python file="examples/03_voice_note.py"}
from ipywebrtc import AudioRecorder, CameraStream
from shiny.express import render, ui
from shinywidgets import render_ipywebrtc

ui.page_opts(title="Record a voice note", fillable=True)

# Microphone only (no video): the source widget isn't displayed -- the
# recorder drives getUserMedia from the model itself
mic = CameraStream(constraints={"audio": True, "video": False})

with ui.card():
    ui.card_header("Voice note")
    ui.markdown("Use the recorder's red button to start and stop.")

    @render_ipywebrtc
    def note():
        return AudioRecorder(stream=mic, format="webm")

    @render.text
    def note_info():
        data = note.data()
        if data is None:
            return "Nothing recorded yet"
        # audio/webm bytes, ready for a transcription service (e.g. Whisper)
        return f"{len(data):,} bytes of webm audio arrived in Python"
```

![voice note](img/03_voice_note.webp)

### Screenshot any widget

`WidgetStream` turns any rendered widget -- here a plotly chart -- into a media stream, so an
`ImageRecorder` can snapshot it server-side. (This example also needs `plotly`.)

```{.python file="examples/04_widget_screenshot.py"}
import plotly.express as px
from ipywebrtc import ImageRecorder, WidgetStream
from shiny.express import render, ui
from shinywidgets import render_ipywebrtc, render_plotly

ui.page_opts(title="Screenshot any widget", fillable=True)

with ui.layout_columns():
    with ui.card():
        ui.card_header("A plotly chart")

        @render_plotly
        def chart():
            return px.scatter(
                px.data.iris(),
                x="sepal_length",
                y="petal_length",
                color="species",
            )

    with ui.card():
        ui.card_header("Screenshot it from Python")

        @render_ipywebrtc
        def shot():
            # WidgetStream turns any rendered widget into a media stream
            return ImageRecorder(
                stream=WidgetStream(widget=chart.widget), format="png"
            )

        @render.text
        def shot_info():
            data = shot.data()
            if data is None:
                return "Click the recorder's camera button"
            return f"{len(data):,} bytes of PNG (a screenshot of the chart)"
```

![widget screenshot](img/04_widget_screenshot.webp)

## Reacting to user interaction

### Accessor reference

| accessor | returns | before any interaction | across re-render | default rate policy |
|---|---|---|---|---|
| `recording()` | `bool` | `False` | re-seeded to `False` (a freshly built recorder isn't recording) | none |
| `data()` | `bytes` or `None` | `None` | re-seeded to `None` | none |

Both attach the moment the recorder renders and are seeded from its state immediately. They only make sense
on recorders: reading either on a stream output (`cam.data()`, say) raises an error that points at the
recorder classes.

`data()` is the accessor that matters, because the obvious way to read a recording is **wrong**: ipywebrtc
delivers the bytes on the recorder's *child* widget (`recorder.image.value`, `recorder.video.value`, or
`recorder.audio.value`), not on the recorder -- so `reactive_read(recorder, "image")` reads the `Instance`
trait holding the child widget, which never changes and never refires. `data()` observes the child's `value`
for you, and returns plain `bytes` (the trait itself is a `memoryview`). Decode according to the recorder's
`format`: `png`/`jpg` open with `PIL.Image.open(io.BytesIO(data))`; `webm`/`mp4` pass to ffmpeg or a
transcription service.

`recording()` tracks the recorder's state **for Python-driven recording only**: ipywebrtc's own record button
sets the trait in the browser without syncing it back, so a recording the *user* starts and stops with the
widget's buttons never shows up in `recording()`. For browser-driven recording, `data()` firing is the
"recording completed" signal -- which is usually what you want anyway. For Python-driven recording,
`recording()` flips to `True` when you start and back to `False` when the browser confirms the stop (for a
snapshot, that's also when the PNG is ready).

Two recordings with identical bytes (e.g. two snapshots of an unchanging scene) don't re-trigger `data()`
readers.

## Updating from Python

Set `.widget.recording` to start and stop a recorder from Python -- behind your own buttons, a timer, or a
chat tool. `recording()` reports the state back:

```{.python file="examples/05_python_driven.py"}
from ipywebrtc import CameraStream, VideoRecorder
from shiny import reactive
from shiny.express import input, render, ui
from shinywidgets import render_ipywebrtc

ui.page_opts(title="Drive a recorder from Python", fillable=True)

camera = CameraStream(constraints={"audio": True, "video": True})

with ui.layout_columns():
    with ui.card():
        ui.card_header("Camera")

        @render_ipywebrtc
        def cam():
            return camera

    with ui.card():
        ui.card_header("Recording")

        @render_ipywebrtc
        def rec():
            return VideoRecorder(stream=camera, format="webm")

        ui.input_action_button("start", "Start")
        ui.input_action_button("stop", "Stop")

        @render.text
        def status():
            return "Recording..." if rec.recording() else "Not recording"

        @render.text
        def rec_info():
            data = rec.data()
            if data is None:
                return "Nothing recorded yet"
            return f"{len(data):,} bytes of webm video arrived in Python"


# Start and stop in separate effects (i.e., separate reactive flushes):
# trait sends are deferred to the end of a flush, so toggling `recording` on
# and off within one effect delivers both at once, and the recording comes
# out a corrupt, header-only file.
@reactive.effect
@reactive.event(input.start)
def _():
    rec.widget.recording = True


@reactive.effect
@reactive.event(input.stop)
def _():
    rec.widget.recording = False
```

![python driven](img/05_python_driven.webp)

**Start and stop must happen in separate reactive flushes** -- two buttons, as above, or two separate events.
shinywidgets defers trait sends to the end of a flush, so this tempting pattern produces a corrupt,
~100-byte header-only file:

<!-- snippet: skip -->
```python
# DON'T: both sends arrive back-to-back, and MediaRecorder starts and stops
# in the same instant
@reactive.effect
@reactive.event(input.record_two_seconds)
async def _():
    rec.widget.recording = True
    await asyncio.sleep(2)
    rec.widget.recording = False
```

Other trait changes (e.g. `.widget.constraints` on a stream, `.widget.format` on a recorder) also sync to
the browser in place, but there's rarely a reason to change them mid-stream -- re-render instead.

## Layout and sizing

Streams and recorders fill their container in filling layouts (cards, `full_screen`, sidebars), with the
media element letterboxed (`object-fit: contain`) so the video keeps its aspect ratio instead of stretching
or overflowing. An explicit `output_widget(height=...)` or a widget `layout=Layout(height=...)` is respected
and opts out of filling, as with other renderers. `<audio>` elements (an `AudioStream`, or an
`AudioRecorder`'s playback) keep their natural control height -- there's nothing to fill vertically.

## Gotchas and limitations

All verified against ipywebrtc 0.6.0:

- **Secure context required**: `getUserMedia` only works on HTTPS origins and `localhost`. A deployed app
  must be served over HTTPS or the camera/microphone silently never starts (the stream view shows an error
  div).
- **Recording formats are the browser's**: `MediaRecorder` support decides what `format` works -- webm in
  Chrome and Firefox, mp4 in Safari. `format="png"` snapshots work everywhere. Check
  `MediaRecorder.isTypeSupported` (or just set `format`) with your deployment browsers in mind.
- **The recorder's buttons don't sync `recording`** (see [Reacting to user
  interaction](#reacting-to-user-interaction)): use `data()` to react to browser-driven recordings.
- **Same-flush start/stop corrupts the recording** (see [Updating from Python](#updating-from-python)).
- **`data()` returns `bytes`, but the underlying trait is a `memoryview`**: if you read
  `recorder.image.value` yourself (e.g. in an `observe` callback), wrap it in `bytes()` before comparing or
  storing.
- **A displayed `WidgetStream`'s live preview can render blank** (it streams through an html2canvas alpha
  release), while snapshots taken from it -- the useful direction -- work fine.
- **Upstream is unmaintained** (last release 2021): pin `ipywebrtc` in deployed apps, and prefer the local
  nbextension it ships (which is what shinywidgets serves) over any CDN copy.
