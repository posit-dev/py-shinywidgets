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
