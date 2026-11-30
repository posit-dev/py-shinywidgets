import plotly.express as px
import pygwalker
from shiny.express import ui
from shinywidgets import render_pygwalker

# Optional: stop PyGWalker's update checks (server and browser)
pygwalker.GlobalVarManager.set_privacy("offline")

ui.page_opts(fillable=True)

tips = px.data.tips()


@render_pygwalker
def explorer():
    return tips
