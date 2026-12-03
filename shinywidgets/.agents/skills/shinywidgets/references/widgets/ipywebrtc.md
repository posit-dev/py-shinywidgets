# ipywebrtc (`render_ipywebrtc`)

## Overview

`pip install 'shinywidgets[ipywebrtc]'`. Capture a user's **camera or
microphone** in a Shiny app — snapshots, video clips, and audio clips
arrive in Python as bytes (for vision models, transcription, storage).
Accepts an ipywebrtc stream (`CameraStream`, `VideoStream`, `ImageStream`,
`AudioStream`, `WidgetStream`) or recorder (`ImageRecorder`,
`VideoRecorder`, `AudioRecorder`). Streams fill their container with the
media letterboxed (aspect preserved); `<audio>` keeps its natural height.

Camera/mic capture needs a **secure context** (HTTPS or `localhost`) and
the user's permission. Recording formats are the browser's
(`MediaRecorder`): webm in Chrome/Firefox, mp4 in Safari; `png` snapshots
work everywhere. ipywebrtc's last release was 0.6.0 (2021) and upstream is
unmaintained — pin it in deployed apps.

## Quick start

```python
from ipywebrtc import CameraStream, ImageRecorder
from shinywidgets import render_ipywebrtc

camera = CameraStream(constraints={"audio": False, "video": True})


@render_ipywebrtc
def cam():
    return camera


@render_ipywebrtc
def snapshot():
    return ImageRecorder(stream=camera, format="png")
```

## Accessors

| Accessor | Returns | Before first interaction |
|---|---|---|
| `recording()` | `bool` — is the recorder recording | `False` |
| `data()` | `bytes` of the latest recording, or `None` | `None` |

- **`data()` is the way to read a recording — the obvious way is wrong.**
  ipywebrtc delivers the bytes on the recorder's *child* widget
  (`recorder.image.value`, `.video.value`, or `.audio.value`), not on the
  recorder, so `reactive_read(recorder, "image")` never refires. `data()`
  observes the child for you and returns plain `bytes` (the raw trait is a
  `memoryview`). Decode per the recorder's `format`: `png` →
  `PIL.Image.open(io.BytesIO(data))`; `webm` → ffmpeg or a transcription
  service (e.g. Whisper).
- `recording()` tracks **Python-driven recording only**: the recorder's
  own record button doesn't sync its state (upstream never saves it), so
  browser-driven recording is invisible to it — `data()` firing is the
  "recording completed" signal there. For a Python-driven snapshot,
  `recording()` flips `True` → `False` when the browser confirms, which is
  also when the PNG is ready.
- Reading either accessor on a stream output (e.g. `cam.data()`) raises an
  error pointing at the recorder classes. A re-render re-seeds `data()` to
  `None`. Two recordings with identical bytes don't re-trigger readers.

## Updating in place

Set `.widget.recording = True` / `False` from a `@reactive.effect` to
start/stop a recorder from Python. **Start and stop must happen in
separate reactive flushes** (e.g. separate buttons/events): trait sends
are deferred to the end of a flush, so toggling within one effect (even
with `await asyncio.sleep()` between) delivers both at once and produces
a corrupt, ~100-byte header-only file.

```python
from shiny import reactive


@reactive.effect
@reactive.event(input.start)
def _():
    rec.widget.recording = True


@reactive.effect
@reactive.event(input.stop)
def _():
    rec.widget.recording = False
```

## Gotchas

- An audio-only source (`CameraStream(constraints={"audio": True, "video": False})`)
  needs no rendered stream widget — the recorder drives `getUserMedia`
  from its model alone.
- `WidgetStream(widget=<any DOMWidget>)` + `ImageRecorder` screenshots any
  rendered widget (e.g. a plotly chart) to PNG server-side; a *displayed*
  WidgetStream's own live preview can render blank (html2canvas alpha),
  but snapshots work.
- Identical back-to-back recordings (two snapshots of an unchanged scene)
  don't re-trigger `data()` readers.
- Headless-Chromium tests need launch flags
  `--use-fake-device-for-media-stream` + `--use-fake-ui-for-media-stream`
  and `permissions=["camera", "microphone"]` on the browser context.

**More:** <https://shinywidgets.org/widgets/ipywebrtc/>

Written against `ipywebrtc` 0.x.
