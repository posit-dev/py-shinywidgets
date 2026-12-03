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
