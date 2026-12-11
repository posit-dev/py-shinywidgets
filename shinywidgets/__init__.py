"""Top-level package for shinywidgets."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as package_version

__author__ = """Carson Sievert"""
__email__ = "carson@posit.co"
__version__: str

try:
    from .__version import __version__  # pyright: ignore[reportMissingImports]
except ImportError:
    try:
        __version__ = package_version("shinywidgets")
    except PackageNotFoundError:
        __version__ = "0+unknown"

from ._as_widget import as_widget
from ._bokeh import bokeh_dependency
from ._config import config
from ._output_widget import output_widget
from ._render.render_altair import render_altair
from ._render.render_bokeh import render_bokeh
from ._render.render_bqplot import render_bqplot
from ._render.render_drawdata import render_drawdata
from ._render.render_embedding_atlas import render_embedding_atlas
from ._render.render_geolibre import render_geolibre
from ._render.render_holoviews import render_holoviews
from ._render.render_ipyaladin import render_ipyaladin
from ._render.render_ipycanvas import render_ipycanvas
from ._render.render_ipycytoscape import render_ipycytoscape
from ._render.render_ipydatagrid import render_ipydatagrid
from ._render.render_ipyfilechooser import render_ipyfilechooser
from ._render.render_ipyleaflet import render_ipyleaflet
from ._render.render_ipysigma import render_ipysigma
from ._render.render_ipyvolume import render_ipyvolume
from ._render.render_ipywebrtc import render_ipywebrtc
from ._render.render_itables import render_itables
from ._render.render_jscatter import render_jscatter
from ._render.render_k3d import render_k3d
from ._render.render_keplergl import render_keplergl
from ._render.render_leafmap import render_leafmap
from ._render.render_lonboard import render_lonboard
from ._render.render_maplibre import render_maplibre
from ._render.render_matplotlib import render_matplotlib
from ._render.render_mols2grid import render_mols2grid
from ._render.render_mosaic_widget import render_mosaic_widget
from ._render.render_nglview import render_nglview
from ._render.render_niivue import render_niivue
from ._render.render_obsplot import render_obsplot
from ._render.render_panel import render_panel
from ._render.render_perspective import render_perspective
from ._render.render_plotly import render_plotly
from ._render.render_plotnine import render_plotnine
from ._render.render_pydeck import render_pydeck
from ._render.render_pygwalker import render_pygwalker
from ._render.render_pythreejs import render_pythreejs
from ._render.render_pyvista import render_pyvista
from ._render.render_quak import render_quak
from ._render.render_reactable import render_reactable
from ._render.render_rerun import render_rerun
from ._render.render_vizarr import render_vizarr
from ._render_widget import render_widget
from ._shinywidgets import (
    reactive_read,
    register_widget,
    session_lifetime,
    shared_lifetime,
)

__all__ = (
    "__version__",
    # Render methods first
    "render_widget",
    "render_altair",
    "render_bokeh",
    "render_bqplot",
    "render_drawdata",
    "render_embedding_atlas",
    "render_geolibre",
    "render_holoviews",
    "render_ipyaladin",
    "render_ipycanvas",
    "render_ipycytoscape",
    "render_ipydatagrid",
    "render_ipyfilechooser",
    "render_ipyleaflet",
    "render_ipysigma",
    "render_ipyvolume",
    "render_ipywebrtc",
    "render_itables",
    "render_jscatter",
    "render_k3d",
    "render_keplergl",
    "render_leafmap",
    "render_lonboard",
    "render_maplibre",
    "render_matplotlib",
    "render_mols2grid",
    "render_nglview",
    "render_mosaic_widget",
    "render_niivue",
    "render_obsplot",
    "render_panel",
    "render_perspective",
    "render_plotly",
    "render_plotnine",
    "render_pydeck",
    "render_pygwalker",
    "render_pythreejs",
    "render_pyvista",
    "render_quak",
    "render_reactable",
    "render_vizarr",
    "render_rerun",
    # Reactive read second
    "reactive_read",
    # UI methods third
    "output_widget",
    # Other methods last
    "as_widget",
    "bokeh_dependency",
    "config",
    # Lifetime methods
    "session_lifetime",
    "shared_lifetime",
    # Soft deprecated
    "register_widget",
)
