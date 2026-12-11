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
