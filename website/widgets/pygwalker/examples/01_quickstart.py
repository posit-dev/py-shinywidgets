import plotly.express as px
import pygwalker
from shiny.express import ui
from shinywidgets import render_pygwalker

# Optional: without this, PyGWalker asks its maker's (Kanaries') servers whether
# a newer pygwalker exists -- from this Python process, and from every visitor's
# browser, which may then show them an "update available" link.
pygwalker.GlobalVarManager.set_privacy("offline")

ui.page_opts(fillable=True)

tips = px.data.tips()


@render_pygwalker
def explorer():
    return tips
