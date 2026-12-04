from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, List, cast

from .._k3d import CAMERA as K3D_CAMERA
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    from k3d.plot import Plot as K3dPlot
else:
    K3dPlot = object


class render_k3d(render_widget_base[ValueT, K3dPlot]):
    """
    Reactively render a [k3d](https://k3d-jupyter.org) 3D plot.

    `@render_k3d` is a decorator that creates a **render function** -- a
    function that returns the plot to display and re-runs when the reactive
    values it reads change:

    ```python
    import k3d

    from shinywidgets import render_k3d


    @render_k3d
    def scene():
        plot = k3d.plot()
        plot += k3d.points([[0, 0, 0], [1, 1, 1]])
        return plot
    ```

    The render function should return a `k3d.Plot` (i.e., the result of
    `k3d.plot()` with objects added to it; requires ``pip install 'shinywidgets[k3d]'``),
    or a bare k3d object such as `k3d.points(...)`, which is placed on a new plot. By
    default, the plot fills its container; pass `height` to `k3d.plot()` to use a fixed
    pixel height instead (a `height` of 512, the k3d default, is treated as unspecified).

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `Plot` instance. Widget state can also be read
    reactively with :func:`~shinywidgets.reactive_read`.

    **Responding to user interaction**: ``plot.camera()`` reads the camera
    after the browser's auto-fit and every orbit, much like
    ``input.my_slider()`` reads an input. Call it in a reactive function (a
    ``@render.*`` function, ``@reactive.calc``, or ``@reactive.effect``),
    which then re-runs whenever the camera changes.

    There is deliberately no ``clicked()``: k3d only reports clicks with
    ``plot.mode = "callback"``, a user-visible change to the plot's
    interaction mode, which the accessor API doesn't make. To react to
    clicks, set the mode and a ``click_callback`` on the objects yourself
    (and set a :class:`~shiny.reactive.value` inside it).

    **Mutating the widget**: use `.widget` to update the rendered plot in
    place; trait changes on the widget are synced to the browser.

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
    rate_policy
        How to rate-limit :func:`~shinywidgets.reactive_read` on the widget:
        ``"debounce"`` or ``"throttle"``. ``None`` (the default) debounces
        ``reactive_read()`` only if ``rate_delay`` is given; no accessor on
        this renderer declares a default.
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.

    Each accessor can also be read by name -- ``out.read("camera")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = (K3D_CAMERA,)

    def camera(self) -> List[float]:
        """
        The plot's camera as a flat list of 9 floats (camera position,
        look-at target, and up vector).

        The camera is ``[]`` until the browser auto-fits it, so reading
        ``camera()`` before that cancels silently (like ``req(False)``):
        downstream outputs just wait. With ``camera_auto_fit=False`` and no
        explicit camera it cancels forever -- set ``plot.camera`` to seed it.
        Never returns ``None`` once it returns. Not rate-limited (k3d
        throttles camera updates to roughly one per 200 ms upstream).
        """
        # The camera trait (ListOrArray) accepts numpy arrays, so normalize
        # to the documented plain list
        return list(cast(Iterable[float], self._read_accessor("camera")))

    def _as_widget(self, value: ValueT) -> K3dPlot:
        try:
            # Import the factory from its own module: `k3d.plot` is also the name of
            # the submodule defining Plot, which is what type checkers resolve
            from k3d.factory.plot import plot as new_plot
            from k3d.objects import Drawable
        except ImportError:
            raise ImportError(
                "Install the k3d package to use render_k3d with shinywidgets (pip install 'shinywidgets[k3d]')."
            )

        # A drawable is a model-only widget that draws nothing by itself, so (like
        # its Jupyter display does) put it on a new plot
        if isinstance(value, Drawable):
            plot = new_plot()
            plot += value
            # k3d annotates `+=` as returning its PlotObjectsMixin, but it returns self
            return cast(K3dPlot, plot)
        return cast(K3dPlot, super()._as_widget(value))
