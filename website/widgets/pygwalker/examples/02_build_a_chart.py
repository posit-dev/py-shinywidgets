import plotly.express as px
import pygwalker
from shiny.express import ui
from shinywidgets import render_pygwalker

# Stop PyGWalker checking for updates from the server and each visitor's browser
pygwalker.GlobalVarManager.set_privacy("offline")

ui.page_opts(fillable=True)
ui.markdown(
    "Drag **total_bill** onto *X-Axis*, **tip** onto *Y-Axis*, and **smoker** onto "
    "*Color* -- PyGWalker aggregates, charts, and colors it, with no chart code."
)

tips = px.data.tips()


@render_pygwalker
def explorer():
    return tips
