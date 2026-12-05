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
