from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    List,
    Optional,
    Sequence,
    Tuple,
    TypeVar,
    Union,
    cast,
)

from shiny.render.renderer import ValueFn

from .._accessors import RatePolicy
from .._plotly import PLOTLY_ACCESSORS, Point, select_rows
from .._plotly import muted_traits as plotly_muted_traits
from .._render_widget_base import render_widget_base

if TYPE_CHECKING:
    import pandas as pd
    import plotly.graph_objects as go
    from narwhals.typing import IntoDataFrameT
    from plotly.graph_objects import FigureWidget
else:
    FigureWidget = object


if TYPE_CHECKING:
    # The values a @render_plotly render function may return (bound below):
    # a plotly figure (raw or pre-built FigureWidget -- sibling classes, so
    # both are listed), optionally paired with a Plotly.js config dict.
    PlotlyFigure = Union[go.Figure, go.FigureWidget]
    PlotlyValue = Union[PlotlyFigure, Tuple[PlotlyFigure, Dict[str, Any]]]


# The bound is a string so it stays a lazy forward reference at runtime (the
# alias it points to references plotly, an optional dependency).
PlotlyValueT = TypeVar("PlotlyValueT", bound="PlotlyValue")


class render_plotly(render_widget_base[PlotlyValueT, FigureWidget]):
    """
    Reactively render a [plotly](https://plotly.com/python/) figure.

    `@render_plotly` is a decorator that creates a **render function** -- a
    function that returns the figure to display and re-runs when the reactive
    values it reads change:

    ```python
    import plotly.graph_objects as go

    from shinywidgets import render_plotly


    @render_plotly
    def plot():
        return go.Figure(go.Scatter(x=[1, 2, 3], y=[1, 4, 9]))
    ```

    The render function may return either a `plotly.graph_objects.Figure` (which
    is coerced to a `FigureWidget`) or a `plotly.graph_objects.FigureWidget` widget
    (requires ``pip install 'shinywidgets[plotly]'``).
    Alternatively, it may return a Dash-style
    `(figure, config)` tuple, where `config` is a dict of Plotly.js [config
    options](https://plotly.com/javascript/configuration-options/) (e.g.,
    `{"displayModeBar": False}`), mirroring Dash's `dcc.Graph(figure=..., config=...)`
    API. The config is merged over plotly's defaults, so it also takes precedence over
    shinywidgets' own defaults (e.g., `responsive`).

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, which is exactly what it returned (a
    figure or the `(figure, config)` tuple), and `.widget`, which is always
    the coerced `FigureWidget` (with `config` merged into its ``_config``
    trait). When the render function returns a `go.Figure`, `.value` is that
    figure, not the displayed one, so modifying it has no effect.

    **Responding to user interaction**: the output has methods that read what the
    user does in the plot, much like ``input.my_slider()`` reads an input. Call
    them in a reactive function (a ``@render.*`` function, ``@reactive.calc``, or
    ``@reactive.effect``), which then re-runs whenever the interaction changes:

    * ``clicked()``: the clicked points.
    * ``hover()``: the points under the mouse (opt in with
      ``listen_to=["hover"]``; see below).
    * ``selected()``: the points of a box or lasso selection, once the drag ends
      (``selecting()``: the same, while the user drags). Both are opt-in
      (``listen_to=["selected", "selecting"]``; see below).
    * ``brushed()``: the selected region itself (``brushing()``: while
      dragging; opt-in with ``listen_to=["brushing"]``, since it streams on
      every mouse move of the drag).
    * ``relayout()``: the axis ranges after a zoom, pan, or autoscale.
    * ``double_clicked()``: a pulse on every double-click (e.g. a view reset).
    * ``legend_clicked()``: the traces of the most recent legend click.
    * ``visible_traces()``: the current visibility of every trace, seeded from
      the displayed figure.
    * ``selected_rows(df)``: the rows of your data the user selected. This needs
      each point to carry its row as ``customdata``, e.g.
      ``px.scatter(df, ..., custom_data=[df.index])``; see the method for
      details.

    How they behave:

    * Each returns ``None`` until the interaction happens. That's a normal
      state, not an error, so check for it (``req(pts is not None)``; not
      ``req(pts)``, since a data frame has no truth value).
    * A re-render (e.g. when the render function reads an input) gives the user
      a new plot, but every accessor keeps its value -- the last interaction
      still *happened*. ``selected()``, ``brushed()``, and
      ``visible_traces()`` also follow the displayed plot: the new plot
      re-seeds them at attach, so they track what the user sees (initially
      nothing selected, so the selection accessors become ``None`` once it
      reports). ``clicked()``, ``hover()``, ``selecting()``, ``brushing()``,
      ``relayout()``, ``double_clicked()``, and ``legend_clicked()`` hold the
      old plot's last interaction until a new one happens on the new plot.
    * Repeating an interaction (clicking the same point twice) isn't a change,
      so readers don't re-run.
    * A double-click on the plot background clears ``clicked()``, and a
      deselect (double-clicking after a selection) clears the selection
      accessors. A double-click on a marker re-fires the click after the
      clear, so it leaves ``clicked()`` unchanged. With ``dragmode="select"``
      or ``"lasso"``, a plain click also resets ``selected()`` and
      ``brushed()`` (plotly.js reports it as a zero-area selection).
    * The streaming ones, ``hover()``, ``selecting()``, and ``brushing()``,
      update at most once the user pauses for 250 ms (see ``rate_policy`` and
      ``rate_delay``).
    * ``selected()``, ``selecting()``, ``brushing()``, and ``hover()`` are
      opt-in: their payloads grow with the selection (or stream
      continuously), so pass ``listen_to=["selected"]`` (etc.) to the
      decorator to enable them. Reading one that wasn't declared raises an
      error naming it.
    * They can't be read inside this output's own render function, which builds
      a new plot each time it runs. To change the plot in response to a click,
      modify ``.widget`` from a ``@reactive.effect`` instead (see the example).

    **Mutating the widget**: trait changes on `.widget` are synced to the
    browser. Re-rendering rebuilds the figure, resetting zoom and
    selection. To change a displayed figure instead, read inputs under
    `reactive.isolate()` in the render function and modify `.widget` in a
    `reactive.effect` (use ``with .widget.batch_update():`` for many changes, or
    ``.widget.batch_animate()`` for animated transitions).

    **Sizing**: a figure with an explicit ``layout.height`` keeps that height
    instead of filling its container. For a plot that fills a fixed height, use
    ``output_widget("id", height="450px", fillable=True)``: without
    ``fillable=True``, the plot renders at plotly's default height (360px)
    regardless of the output's height.

    **Large selections**: selection points are opt-in because their payload
    grows with the selection. For big data, don't opt in: read ``brushed()``
    and filter your own frame -- a box is a range filter
    (``df[(df.x >= lo) & (df.x <= hi) & (df.y >= lo) & (df.y <= hi)]``) and a
    lasso is a point-in-polygon test over the ``lassoPoints`` vertices (e.g.
    ``matplotlib.path.Path.contains_points``). Date axes report their bounds as
    strings; parse them before comparing. An update that exceeds the
    websocket limit (16 MiB by default) is dropped client-side: the session
    stays connected and the rest of the app keeps working, but that update is
    lost (with an error logged to the browser console). Raise the limit with
    ``shiny run --ws-max-size <bytes>`` and set the
    ``SHINYWIDGETS_WS_MAX_SIZE`` environment variable to the same value, so
    the client-side guard matches the raised server limit.

    **plotly.py's own events**: plotly.py's widget can also report every
    click, hover, and selection to the server itself, with an entry for each
    point, so that is off unless something needs it. Trace callbacks
    (``on_click()``, ``on_hover()``, ``on_unhover()``, ``on_selection()``,
    ``on_deselect()``) registered inside the render function are noticed and
    keep working. For callbacks registered later, or to read
    ``.widget.data[i].selectedpoints`` after the user selects, turn native
    events on app-wide with ``shinywidgets.config(native_events=True)`` (or
    the ``SHINYWIDGETS_NATIVE_EVENTS=1`` environment variable, e.g. in a
    deployment).

    **Typing**: no return-type annotation is needed -- the renderer's value
    type is statically bounded, so type checkers flag unsupported return
    values at decoration time, and the output's `.value` attribute is
    inferred from the render function's actual return type. If you do
    annotate, annotate narrowly (e.g., ``-> go.Figure`` or ``-> tuple[go.Figure,
    dict[str, Any]]``): `.value` is typed from the annotation, so annotating
    with a wide union of all supported shapes would force you to narrow
    `.value` before each use.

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
        How to rate-limit :meth:`hover`, :meth:`selecting`, and
        :meth:`brushing` (debounced by default) and
        :func:`~shinywidgets.reactive_read` on the widget: ``"debounce"`` or
        ``"throttle"``. ``None`` (the default) keeps each accessor's own
        default, and debounces ``reactive_read()`` only if ``rate_delay`` is
        given.
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.

    Examples
    --------
    ```python
    from shiny import App, ui
    from shinywidgets import output_widget, render_plotly
    import plotly.graph_objects as go

    app_ui = ui.page_fluid(output_widget("plot"))


    def server(input, output, session):
        @render_plotly
        def plot():
            fig = go.Figure(go.Scatter(x=[1, 2, 3], y=[1, 4, 9]))
            return fig, {"displayModeBar": False}


    app = App(app_ui, server)
    ```

    Reacting to clicks and selections (pass the name of the method you call
    to ``listen_to``; see :meth:`selected_rows`):

    ```python
    import plotly.express as px
    from shiny import reactive, req
    from shiny.express import render
    from shinywidgets import render_plotly

    df = px.data.iris()


    @render_plotly(listen_to=["selected_rows"])
    def plot():
        fig = px.scatter(df, x="sepal_width", y="sepal_length", custom_data=[df.index])
        return fig.update_layout(dragmode="select")


    @render.data_frame
    def picked():
        return plot.selected_rows(df)  # empty until the user selects


    @reactive.effect
    def _():
        pts = plot.clicked()
        req(pts is not None)
        plot.widget.layout.title.text = f"Clicked x={pts['x'].iloc[0]}"
    ```

    Each accessor can also be read by name -- ``out.read("selected")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = PLOTLY_ACCESSORS

    def __init__(
        self,
        _fn: Optional[ValueFn[PlotlyValueT]] = None,
        *,
        width: Optional[str] = None,
        height: Optional[str] = None,
        fill: Optional[bool] = None,
        fillable: Optional[bool] = None,
        rate_policy: Optional[RatePolicy] = None,
        rate_delay: Optional[float] = None,
        listen_to: Optional[Sequence[str]] = None,
    ) -> None:
        if listen_to is not None and "native" in listen_to:
            raise ValueError(
                '"native" is not a listen_to name: plotly.py\'s own events '
                "are an app-wide setting -- use shinywidgets.config("
                "native_events=True) (or the SHINYWIDGETS_NATIVE_EVENTS=1 "
                "environment variable) to receive them."
            )
        super().__init__(
            _fn,
            width=width,
            height=height,
            fill=fill,
            fillable=fillable,
            rate_policy=rate_policy,
            rate_delay=rate_delay,
            listen_to=listen_to,
        )

    def _muted_traits(self, widget: FigureWidget) -> Sequence[str]:
        return plotly_muted_traits(widget)

    def clicked(self) -> Optional[pd.DataFrame]:
        """
        The points of the most recent click, one row per point.

        Columns are ``trace_index``, ``point_index`` (the point's position
        within its trace, not a row of your data), ``x``, ``y``, and ``z`` and
        ``customdata`` when the figure has them. Returns ``None`` until the user
        clicks, and again after a double-click on the plot background or a
        deselect, so check for ``None`` (e.g. ``req(pts is not None)``) to
        wait for a click. A double-click on a marker re-fires the click after
        the clear, so it leaves the value unchanged. Clicking the same point
        twice doesn't fire twice. Not rate-limited. Requires pandas.

        Kept across re-renders: after a re-render with new data, a retained
        ``point_index`` can point at a different point, so key lookups off
        ``customdata`` (see :meth:`selected_rows`) rather than the position.
        """
        return cast(Optional["pd.DataFrame"], self._read_accessor("clicked"))

    def selected(self) -> Optional[pd.DataFrame]:
        """
        The points of the most recent box or lasso selection, once the gesture
        ends. Opt in with ``listen_to=["selected"]`` (the payload grows with
        the selection; see **Large selections** above).

        Columns are ``trace_index``, ``point_index`` (the point's position
        within its trace, not a row of your data), and ``customdata`` when
        the figure has it -- no ``x``/``y``; recover coordinates from your
        own data (``df.iloc`` or the ``customdata`` key, as
        :meth:`selected_rows` does).

        Selection must be enabled on the plot: set ``dragmode="select"`` or
        ``"lasso"`` on the figure's layout, or leave the modebar visible so
        the user can pick the Box/Lasso Select tool.

        Returns ``None`` until the user selects, and again after a deselect
        (double-click); an empty frame for a selection that caught no points.
        With ``dragmode="select"`` or ``"lasso"``, a plain click also resets
        it (plotly.js reports the click as a zero-area selection). Not
        rate-limited. Requires pandas. See :meth:`selected_rows` for rows of
        your data -- and prefer keying lookups off ``customdata`` as it
        does: ``point_index`` is a position, which a re-render with new data
        can silently re-point at a different point.
        """
        return cast(Optional["pd.DataFrame"], self._read_accessor("selected"))

    def selecting(self) -> Optional[pd.DataFrame]:
        """
        Like :meth:`selected`, but updates while the user drags the selection.
        Opt in with ``listen_to=["selecting"]``. Debounced (250 ms) by
        default; see the ``rate_policy`` and ``rate_delay`` parameters.
        """
        return cast(Optional["pd.DataFrame"], self._read_accessor("selecting"))

    def brushed(self) -> Optional[Dict[str, Any]]:
        """
        The region of the most recent selection, once the gesture ends:
        ``{"range": {"x": [x0, x1], "y": [y0, y1]}}`` for a box, or
        ``{"lassoPoints": {"x": [...], "y": [...]}}`` for a lasso, in data
        coordinates (as plotly.js reports them).

        Returns ``None`` until the user selects, and again after a deselect,
        or after a plain click with ``dragmode="select"``/``"lasso"`` (a
        zero-area selection). Not rate-limited.
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("brushed"))

    def brushing(self) -> Optional[Dict[str, Any]]:
        """
        Like :meth:`brushed`, but updates while the user drags the selection.
        Opt in with ``listen_to=["brushing"]`` (it streams on every mouse
        move of the drag). Debounced (250 ms) by default; see the
        ``rate_policy`` and ``rate_delay`` parameters.
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("brushing"))

    def relayout(self) -> Optional[Dict[str, Any]]:
        """
        The axis changes of the most recent zoom, pan, or autoscale, as
        plotly.js reports them: keys like ``"xaxis.range[0]"`` and
        ``"xaxis.autorange"`` (other relayout keys are dropped).

        The payload is a *delta* -- only the keys that gesture changed, not
        the current axes -- and it keeps its value across re-renders, where
        it then refers to the previous render's plot (R plotly's
        ``event_data("plotly_relayout")`` behaves the same way). For the
        displayed plot's current ranges, read ``plot.widget.layout``
        (e.g. ``plot.widget.layout.xaxis.range``) -- plotly.py syncs every
        zoom and pan back to it; this accessor works well as the reactive
        trigger for such a read. Returns ``None`` until the user changes an
        axis. Not rate-limited (plotly.js reports once per gesture).
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("relayout"))

    def hover(self) -> Optional[pd.DataFrame]:
        """
        The points under the mouse, with the same columns as :meth:`clicked`.
        Opt in with ``listen_to=["hover"]`` (hover events stream
        continuously).

        Returns ``None`` until the mouse first crosses a point, and again when
        it leaves the points (plotly.js's ``plotly_unhover``), so check for
        ``None`` (e.g. ``req(pts is not None)``). Debounced (250 ms) by
        default, so readers update once the mouse rests; see the
        ``rate_policy`` and ``rate_delay`` parameters. Requires pandas.
        """
        return cast(Optional["pd.DataFrame"], self._read_accessor("hover"))

    def double_clicked(self) -> Optional[bool]:
        """
        A pulse that fires on every double-click: ``None`` until the first
        one, then ``True``, re-firing readers on each subsequent one even
        though the value stays ``True``.

        This is how "the user reset the view" becomes observable on
        non-cartesian subplots: a cartesian double-click reset also reports
        axis ranges to :meth:`relayout`, but mapbox, ternary, and smith
        subplots don't. The exception is 3D: plotly.js's gl3d subplot never
        emits ``plotly_doubleclick``, so a double-click on a ``scatter_3d``
        scene doesn't fire this pulse.

        Note that a double-click on the plot background also clears
        :meth:`clicked` (and a deselect clears the selection accessors), so
        ``clicked()`` becoming ``None`` conflates double-click and deselect
        by design -- read this accessor to tell them apart. In the
        ``"select"``/``"lasso"`` dragmodes a background double-click
        deselects *without* firing this pulse (plotly.js emits
        ``plotly_doubleclick`` only where it means resetting the view,
        matching R plotly). Not rate-limited.
        """
        return cast(Optional[bool], self._read_accessor("double_clicked"))

    def legend_clicked(self) -> Optional[pd.DataFrame]:
        """
        The traces affected by the most recent legend click, one row per
        trace: ``trace_index``, ``name``, and ``legendgroup``. The clicked
        trace is the first row; when it belongs to a ``legendgroup``, the
        group's other traces follow (plotly.js toggles the whole group by
        default, but only the clicked trace when the legend's
        ``groupclick="toggleitem"``), unlike R plotly's
        ``plotly_legendclick``, which ships the traces' full data.

        Returns ``None`` until the user clicks a legend item, and re-fires
        on every click, even of the same item (a second click toggles
        visibility back). A legend double-click (isolate traces) also fires
        it, once per click. Read :meth:`visible_traces` for the visibility
        state the click produces. Not rate-limited. Requires pandas.
        """
        return cast(Optional["pd.DataFrame"], self._read_accessor("legend_clicked"))

    def visible_traces(self) -> Optional[pd.DataFrame]:
        """
        The current visibility of every trace: ``trace_index``, ``name``,
        and ``visible`` (``False`` once a legend click hides the trace, or
        the figure set ``visible=False``/``"legendonly"``).

        Seeded from the displayed figure at render, so it reflects the
        initial figure before any interaction, and updated after every
        restyle that changes visibility (legend clicks and double-clicks, or
        ``.widget.update_traces(visible=...)``, batched or not) and after
        trace-structure changes (``.widget.add_trace(...)``,
        ``delete_traces``, reordering). Visibility here is each
        trace's ``visible`` attribute; traces expanded by a groupby
        transform report their own, not each group's. Not rate-limited.
        Requires pandas.
        """
        return cast(Optional["pd.DataFrame"], self._read_accessor("visible_traces"))

    def selected_rows(
        self, df: IntoDataFrameT, *, key: Optional[str] = None
    ) -> IntoDataFrameT:
        """
        The rows of `df` that the user selected (see :meth:`selected`).

        Plotly reports points of the plot, not rows of your data, so each point
        must carry its row's identity as ``customdata``, which is matched to
        `df`:

        * pandas: ``px.scatter(df, ..., custom_data=[df.index])``. Matched to
          `df`'s index labels, so this also works on a filtered or sorted `df`.
        * Any frame (e.g., polars), by a key column: ``custom_data=["id"]``
          with ``key="id"``. Matched to that column's values. Without an id
          column, add one with ``df.with_row_index("id")``.

        Returns an empty frame while nothing is selected, so it can be passed
        straight to ``@render.data_frame``. Requires opting in with
        ``listen_to=["selected_rows"]`` on the decorator (``"selected"`` is
        accepted too -- both names turn on the same accessor as
        :meth:`selected`; pass whichever one you call).
        """
        points = self._read_accessor("selected", raw=True, call="selected_rows")
        return select_rows(cast(Optional[List[Point]], points), df, key)

    def _as_widget(self, value: PlotlyValueT) -> FigureWidget:
        fig, config = _split_config(value)
        widget = super()._as_widget(cast(PlotlyValueT, fig))
        if config:
            widget._config = {**widget._config, **config}  # type: ignore
        return widget


def _split_config(value: object) -> tuple[object, Optional[Dict[str, Any]]]:
    # Dash-style (figure, config) tuple. Any non-tuple value is passed through to
    # as_widget(), which raises a helpful error if it can't be coerced.
    if not isinstance(value, tuple):
        return value, None
    if len(value) == 2 and isinstance(value[1], dict):
        return value[0], value[1]
    # A tuple that isn't (figure, config) would just fail coercion in as_widget()
    # anyway, so fail here with a more actionable message instead.
    problem = f"a tuple of length {len(value)}"
    if len(value) >= 2 and not isinstance(value[1], dict):
        problem += f" whose second element is {type(value[1]).__name__}, not a dict"
    raise TypeError(
        "A @render_plotly render function may return a (figure, config) tuple, where "
        "config is a dict of Plotly.js config options (e.g., {'displayModeBar': False}), "
        f"but got {problem}."
    )
