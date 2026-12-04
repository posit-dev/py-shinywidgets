from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, cast

from .._as_widget import perspective_widget
from .._dependencies import widget_pkg
from .._perspective import PERSPECTIVE_ACCESSORS
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    from perspective.widget import PerspectiveWidget
else:
    PerspectiveWidget = object


class render_perspective(render_widget_base[ValueT, PerspectiveWidget]):
    """
    Reactively render a [perspective](https://perspective-dev.github.io) viewer.

    `@render_perspective` is a decorator that creates a **render function** -- a
    function that returns the viewer to display and re-runs when the reactive
    values it reads change:

    ```python
    import pandas as pd

    from shinywidgets import render_perspective

    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})


    @render_perspective
    def grid():
        return df
    ```

    The render function may return a `pandas` or `polars` DataFrame or a
    `perspective.Table` (both are coerced to a `perspective.widget.PerspectiveWidget`;
    requires ``pip install 'shinywidgets[perspective]'``), or a
    `perspective.widget.PerspectiveWidget` widget. A pandas index becomes an ``index``
    column.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `PerspectiveWidget` instance. Widget state can
    also be read reactively with ``.read("some_trait")`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: read the viewer's accessors in a
    reactive function (a ``@render.*`` function, ``@reactive.calc``, or
    ``@reactive.effect``), which re-runs whenever the user changes it, much
    like ``input.my_slider()``:

    * ``grid.filter()``: the viewer's current filters.
    * ``grid.view_config()``: the viewer's structural configuration (plugin,
      columns, group/split by, aggregates, sort, filter, expressions).

    They can't be read inside this output's own render function, which builds
    a new viewer each time it runs. For anything beyond them (e.g.,
    ``theme`` or ``title``), use ``grid.read()`` -- but unlike the
    accessors (which are seeded at render),
    a cosmetic trait read this way can be ``None`` until the first browser
    sync, so guard with ``req()``.

    **Mutating the widget**: use `.widget` to update the rendered viewer in
    place (e.g., `.widget.update()` streams new rows); trait changes are
    synced to the browser. Perspective keeps every table it hosts in memory for the life of the process, so a
    table created from a DataFrame is not freed when the output re-renders. To change
    the data, prefer updating the existing viewer in place: `.widget.update(df)`
    appends rows (or upserts them, for a table with an ``index``), and
    `.widget.clear()` followed by `.widget.update(df)` swaps them out.
    (`.widget.replace()` also swaps rows, but doesn't accept a DataFrame.)

    A viewer's browser can list, read, and write every table on its widget's
    Perspective server. A DataFrame gets a server of its own, so other sessions
    can't reach its data. Tables made with ``perspective.table()`` (and widgets made
    with ``PerspectiveWidget(df)``) live on Perspective's process-wide server,
    which every session's viewer can reach, so only use them for data that every
    user may see and edit. For per-user data, create the table on a private server
    instead: ``perspective.Server().new_local_client().table(df)``.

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

    Each accessor can also be read by name -- ``out.read("view_config")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = PERSPECTIVE_ACCESSORS

    def filter(self) -> List[list]:
        """
        The viewer's current filters, as ``[[column, op, value], ...]`` (e.g.
        ``[["x", ">", 1]]``); ``[]`` while nothing is filtered.

        Edits made in the viewer's settings panel sync back to Python. Not
        rate-limited (filter edits are discrete gestures, and the renderer's
        ``rate_policy``/``rate_delay`` parameters don't apply to it -- they
        only govern accessors that declare a default, plus
        :func:`~shinywidgets.reactive_read` on the widget).
        """
        return cast(List[list], self._read_accessor("filter"))

    def view_config(self) -> Dict[str, Any]:
        """
        The viewer's current configuration as a dict with the keys ``plugin``,
        ``columns``, ``group_by``, ``split_by``, ``aggregates``, ``sort``,
        ``filter``, and ``expressions`` -- the subset of
        ``PerspectiveWidget.save()`` that determines the rows shown, so
        cosmetic changes (opening the settings panel, switching the theme)
        don't re-fire it. ``plugin`` is viewer-only (it says how the rows are
        displayed, not which rows), so exclude it before reproducing the
        rows: ``widget.table.view(**{k: v for k, v in cfg.items() if k !=
        "plugin"})``. Row clicks and selections never reach Python. Not
        rate-limited.
        """
        return cast(Dict[str, Any], self._read_accessor("view_config"))

    def _as_widget(self, value: ValueT) -> PerspectiveWidget:
        # DataFrames are generic types that other renderers accept too, so
        # they can't be registered in AS_WIDGET_MAP. Checked by name (pandas and
        # polars are optional) and through the MRO, so subclasses (e.g.,
        # geopandas.GeoDataFrame, or an app-defined subclass) count too.
        if any(
            widget_pkg(cls) in ("pandas", "polars") and cls.__name__ == "DataFrame"
            for cls in type(value).__mro__
        ):
            return perspective_widget(value)
        return super()._as_widget(value)
