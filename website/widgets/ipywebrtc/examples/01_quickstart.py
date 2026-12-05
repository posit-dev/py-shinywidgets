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
