from __future__ import annotations

from ipywebrtc import CameraStream, ImageRecorder, VideoRecorder
from shiny import App, reactive, render, ui
from shinywidgets import output_widget, render_ipywebrtc

app_ui = ui.page_fillable(
    ui.layout_columns(
        ui.card(
            ui.card_header("CameraStream"),
            output_widget("cam"),
            full_screen=True,
        ),
        ui.card(
            ui.card_header("ImageRecorder"),
            output_widget("snap"),
            ui.input_action_button("snap_py", "Snapshot from Python"),
            ui.output_text("snap_data"),
        ),
        ui.card(
            ui.card_header("VideoRecorder"),
            output_widget("vid"),
            ui.input_action_button("start_py", "Start (Python)"),
            ui.input_action_button("stop_py", "Stop (Python)"),
            ui.output_text("vid_recording"),
            ui.output_text("vid_data"),
        ),
        col_widths=(4, 4, 4),
        # A definite row height below the camera's intrinsic 480px, so the
        # test can verify the <video> fits its container
        style="height: 340px;",
    ),
    ui.card(
        ui.card_header("Explicit output height (250px)"),
        output_widget("cam_fixed", height="250px"),
    ),
    title="ipywebrtc",
)


def server(input, output, session):
    camera = CameraStream(
        constraints={"audio": False, "video": {"width": 640, "height": 480}}
    )
    image_recorder = ImageRecorder(stream=camera, format="png")
    video_recorder = VideoRecorder(stream=camera, format="webm")

    @render_ipywebrtc
    def cam():
        return camera

    @render_ipywebrtc
    def snap():
        return image_recorder

    @render_ipywebrtc
    def vid():
        return video_recorder

    @render_ipywebrtc
    def cam_fixed():
        return CameraStream(constraints={"audio": False, "video": True})

    # Python-driven snapshot/recording: each trait change in its own effect
    # (i.e., its own reactive flush), the documented start/stop pattern
    @reactive.effect
    @reactive.event(input.snap_py)
    def _():
        snap.widget.recording = True

    @reactive.effect
    @reactive.event(input.start_py)
    def _():
        vid.widget.recording = True

    @reactive.effect
    @reactive.event(input.stop_py)
    def _():
        vid.widget.recording = False

    @render.text
    def snap_data():
        data = snap.data()
        return "none" if data is None else f"{len(data)} bytes {data[:4].hex()}"

    @render.text
    def vid_recording():
        return str(vid.recording())

    @render.text
    def vid_data():
        data = vid.data()
        return "none" if data is None else f"{len(data)} bytes {data[:4].hex()}"


app = App(app_ui, server)
