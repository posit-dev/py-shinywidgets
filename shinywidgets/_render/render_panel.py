from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, cast

from htmltools import Tag
from ipywidgets.widgets.widget import Widget

from .._accessors import AccessorSpec
from .._as_widget import as_widget_panel
from .._bokeh import _bokeh_dependency
from .._panel import PARAM_PREFIX, dynamic_accessor_spec
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    from jupyter_bokeh import BokehModel
else:
    BokehModel = object


class render_panel(render_widget_base[ValueT, BokehModel]):
    """
    Reactively render a [panel](https://panel.holoviz.org) object.

    `@render_panel` is a decorator that creates a **render function** -- a
    function that returns the panel object to display and re-runs when the
    reactive values it reads change:

    ```python
    import panel as pn

    from shinywidgets import render_panel

    pn.extension()


    @render_panel
    def hello():
        return pn.pane.Markdown("# Hello, panel!")
    ```

    The render function may return any object that ``pn.panel()`` accepts (e.g., a
    pane, widget, layout, `pn.viewable.Viewer`, string, DataFrame, or figure), which
    is rendered through bokeh (requires ``pip install 'shinywidgets[panel]'``), or the
    underlying `jupyter_bokeh.BokehModel` widget. Panel callbacks (e.g., ``pn.bind()``,
    ``.param.watch()``, and ``on_click()``) run in the Shiny server, without a Panel
    server.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the object it most recently returned, and
    `.widget`, the rendered `BokehModel` instance. `.value` is the return
    value exactly as returned -- to get a Panel object with a parameter
    interface, return a pane or widget explicitly rather than a raw value
    like a DataFrame.

    **Responding to user interaction**: Panel parameters aren't widget
    traits, so :func:`~shinywidgets.reactive_read` can't see them. Instead,
    the output has
    a ``param(name)`` method that reads the rendered object's ``name``
    parameter reactively, much like ``input.my_slider()`` reads an input. Call
    it in a reactive function (a ``@render.*`` function, ``@reactive.calc``, or
    ``@reactive.effect``), which then re-runs whenever the parameter changes --
    from browser interaction or from Python::

        @render_panel
        def slider():
            return pn.widgets.IntSlider(value=5, start=0, end=10)


        @render.text
        def value():
            return str(slider.param("value"))

    How it behaves:

    * It's seeded with the parameter's value at render, and after a re-render
      it follows the new ``.value`` object.
    * It raises if ``.value`` isn't a `param.Parameterized` (e.g., the render
      function returned a raw DataFrame or string) or has no ``name``
      parameter.
    * It can't be read inside this output's own render function, which builds
      a new object each time it runs.
    * To limit how often a dragged slider (or another continuously changing
      parameter) re-runs readers, read Panel's throttled variant of the
      parameter instead (e.g., ``slider.param("value_throttled")``).

    For anything more involved, ``.param.watch()`` on the object works too,
    and may set `reactive.value`s.

    **Mutating the widget**: to update the output without re-rendering,
    modify `.value` in place (e.g., ``table.value.value = df``).

    Some other things to know:

    * Set ``sizing_mode="stretch_both"`` on the panel object to fill the output.
    * Call ``pn.extension()`` with the extensions you use (e.g.,
      ``pn.extension("tabulator")``) at the top of the app, especially for
      components that may first appear after the initial render (e.g., inside
      ``pn.bind()``). Otherwise they render blank.
    * Create panel objects per session (e.g., inside the render function), not at the
      top level of a Shiny Core app, where every visitor would share them (and see
      each other's changes).
    * Panel templates are full pages, so they can't be rendered in an output; use
      Shiny's page layouts instead.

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

    def auto_output_ui(self) -> Tag:
        res = super().auto_output_ui()
        res.children.append(_bokeh_dependency())
        return res

    def param(self, name: str) -> Any:
        """
        The current value of the rendered object's ``name`` parameter (e.g.,
        ``slider.param("value")`` for a ``pn.widgets.IntSlider``), read
        reactively: a reactive function that reads it re-runs whenever the
        parameter changes, from browser interaction or from Python. Seeded
        with the parameter's value at render; follows the new ``.value``
        object on re-render. Raises if ``.value`` isn't a
        `param.Parameterized` or has no ``name`` parameter.
        """
        # `call` is the bare method name, per its contract (a name that's
        # also valid in `listen_to`); the opt-in error it feeds never fires
        # for params, which aren't opt-in
        return self._read_accessor(f"{PARAM_PREFIX}{name}", call="param")

    def _dynamic_accessor_spec(self, name: str) -> Optional[AccessorSpec]:
        return dynamic_accessor_spec(self, name)

    def _as_widget(self, value: ValueT) -> BokehModel:
        if isinstance(value, Widget):
            return super()._as_widget(value)
        # Like Panel itself, render anything pn.panel() accepts (e.g., a string or
        # DataFrame), and render figures as Panel panes rather than through
        # their own package's widget (e.g., a plotly FigureWidget)
        return cast(BokehModel, as_widget_panel(value))
