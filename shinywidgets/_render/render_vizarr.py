from __future__ import annotations

from typing import TYPE_CHECKING

from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    # vizarr isn't in the dev/test groups (it pins zarr<3)
    from vizarr import Viewer as VizarrViewer  # pyright: ignore[reportMissingImports]
else:
    VizarrViewer = object


class render_vizarr(render_widget_base[ValueT, VizarrViewer]):
    """
    Reactively render a [vizarr](https://github.com/hms-dbmi/vizarr) image viewer
    (for OME-NGFF/Zarr bioimages).

    `@render_vizarr` is a decorator that creates a **render function** -- a
    function that returns the viewer to display and re-runs when the reactive
    values it reads change:

    ```python
    import numpy as np
    import vizarr

    from shinywidgets import render_vizarr


    @render_vizarr
    def viewer():
        v = vizarr.Viewer()
        v.add_image(np.random.default_rng(0).random((256, 256)))
        return v
    ```

    The render function should return a `vizarr.Viewer` with one or more images
    added via ``.add_image()`` (requires ``pip install 'shinywidgets[vizarr]'``).
    In a filling layout, the viewer grows or shrinks to fit its container.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `vizarr.Viewer` instance.

    **Responding to user interaction**: panning and zooming syncs the camera
    to the ``view_state`` trait (a dict with ``target`` and ``zoom``,
    debounced ~200ms), so it can drive reactive calculations (e.g.,
    ``vz.read("view_state")``). Note that the layer
    controls in the viewer's side panel (channel colors, contrast limits,
    visibility) do *not* sync back to Python.

    **Mutating the widget**: use `.widget` to update the rendered viewer in
    place: ``.widget.add_image(...)`` adds a layer without a full re-render,
    and ``.widget.view_state = {...}`` sets the camera; trait changes on the
    widget are synced to the browser.

    **Data sources**: ``add_image()`` accepts a remote URL string (e.g., an
    OME-Zarr store on S3), which the browser fetches directly, or a local
    `zarr.Array`/`zarr.Group`/store/numpy array, in which case chunks are served
    on demand through the Shiny session at ~33% more transit bytes. Prefer
    remote URLs for large images.

    **Sizing**: in a filling layout the viewer grows or shrinks to fit its
    container, and an explicit ``output_widget(height=...)`` sizes the viewer to
    that height. Otherwise the viewer's own ``height`` trait applies (default
    ``"500px"``); setting it (e.g., ``vizarr.Viewer(height="300px")``) opts out
    of filling, and an explicit ``output_widget(height=...)`` takes precedence
    over it.

    **Network access**: the widget loads its JavaScript (the vizarr viewer and
    viv) from CDNs at render time, so it requires an internet connection.

    Parameters
    ----------
    width
        A CSS length unit (e.g., ``"400px"`` or ``"100%"``) for the output's width.
    height
        A CSS length unit for the output's height. When ``None`` (the default), the
        output is designed to fill the height of its parent container (see ``fill``
        and ``fillable``).
    fill
        Whether the output should grow or shrink to fit its parent container. When
        ``None`` (the default), this is ``True`` if ``height`` is not specified.
    fillable
        Whether the output container should fill available space (scrolling its
        contents on overflow). When ``None`` (the default), this is ``True`` if
        ``height`` is not specified.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """
