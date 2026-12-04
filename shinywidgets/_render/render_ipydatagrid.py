from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional, cast

from .._dependencies import is_pandas_dataframe
from .._ipydatagrid import IPYDATAGRID_ACCESSORS
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    import pandas as pd
    from ipydatagrid import DataGrid
else:
    DataGrid = object


class render_ipydatagrid(render_widget_base[ValueT, DataGrid]):
    """
    Reactively render a pandas DataFrame as an interactive
    [ipydatagrid](https://github.com/bloomberg/ipydatagrid) data grid.

    `@render_ipydatagrid` is a decorator that creates a **render function** -- a
    function that returns the grid to display and re-runs when the reactive
    values it reads change:

    ```python
    import pandas as pd
    from ipydatagrid import DataGrid

    from shinywidgets import render_ipydatagrid

    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})


    @render_ipydatagrid
    def grid():
        return DataGrid(df, selection_mode="row")
    ```

    The render function may return either a `pandas.DataFrame` (which is coerced to
    an `ipydatagrid.DataGrid`; requires ``pip install 'shinywidgets[ipydatagrid]'``) or an
    `ipydatagrid.DataGrid` widget. Pass a `DataGrid` to customize the grid (e.g.,
    `selection_mode`, `editable`, or cell renderers).

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `DataGrid` instance. Widget state (e.g.,
    `selections`) can also be read reactively with ``.read("some_trait")``
    (a shortcut for :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: read what the user does in the grid
    with ``.selected()``, ``.clicked_cell()``, and ``.edited_cell()``.

    **Mutating the widget**: use `.widget` to update the rendered grid in
    place; trait changes on the widget are synced to the browser.

    Some ipydatagrid behaviors worth knowing about:

    * A returned DataFrame uses ipydatagrid's default ``selection_mode="none"``, so
      `selections` stays empty; return ``DataGrid(df, selection_mode="row")`` (or
      ``"cell"``/``"column"``) to let users select.
    * `selections` index the grid as displayed (after any sort or filter), so map
      them through ``.widget.get_visible_data()``; ``.visible_data()`` returns
      those displayed rows as a data frame, reactively.
    * The grid's light/dark palette follows the app's bslib color mode (e.g.,
      `ui.input_dark_mode`). ipydatagrid freezes the palette when a grid view is
      created, so toggling dark mode re-themes only grids rendered after the
      toggle (re-render the output to re-theme an existing grid).
    * ``DataGrid.select()``, ``DataGrid.clear_selection()`` and cell edits modify the
      widget's state in place, which doesn't trigger
      :func:`~shinywidgets.reactive_read`. Assign a new list to ``.widget.selections``
      instead, and use ``.widget.on_cell_change()`` to react to edits.
    * Cell renderers and scales are widgets too, so create them inside the render
      function rather than at import time.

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
        How to rate-limit :meth:`selected` (debounced by default) and
        :func:`~shinywidgets.reactive_read` on the widget: ``"debounce"`` or
        ``"throttle"``. ``None`` (the default) keeps the debounce, and
        debounces ``reactive_read()`` only if ``rate_delay`` is given.
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.

    Each accessor can also be read by name -- ``out.read("selected")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = IPYDATAGRID_ACCESSORS

    def selected(self) -> List[Dict[str, int]]:
        """
        The grid's current selection rectangles, as ``[{"r1", "r2", "c1",
        "c2"}, ...]`` (inclusive), in *visible* row/column coordinates —
        i.e., after any sort or filter. Map them to data rows with
        ``.widget.get_visible_data()`` (or use :meth:`visible_data`).

        ``[]`` while nothing is selected, and after a sort (sorting clears
        the selection). Requires ``selection_mode`` other than ``"none"``;
        a plain data frame return uses ``"none"``, so return
        ``DataGrid(df, selection_mode="row")`` to let users select.

        Dragging a selection rectangle reports continuously (on every
        pointer move), so this accessor is debounced by default (0.25 s;
        see the renderer's ``rate_policy``/``rate_delay``).

        On re-render, the new grid re-seeds this from its own ``selections``
        trait (``[]`` unless the render function pre-selects). But replacing
        the data in place (``grid.data = df``) does *not* clear the
        selection -- ipydatagrid keeps it, so the rectangles then refer to
        positions in the old frame. Clear it yourself when replacing data
        (``grid.selections = []``), and prefer keying selected rows by the
        frame's index (via :meth:`visible_data`) over positions, so lookups
        survive data changes.
        """
        return cast(List[Dict[str, int]], self._read_accessor("selected"))

    def clicked_cell(self) -> Optional[Dict[str, Any]]:
        """
        The most recently clicked cell, or ``None`` until the first click:
        ``{"region", "column", "column_index", "row",
        "primary_key_row", "cell_value"}``, where ``row`` is the *visible*
        row and ``primary_key_row`` the *data* row (they differ after a
        sort). Kept across re-renders until the user clicks the new grid.

        Fires in any ``selection_mode``, including ``"none"``, and for
        column-header clicks (``region="column-header"``). Not rate-limited.
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("clicked_cell"))

    def edited_cell(self) -> Optional[Dict[str, Any]]:
        """
        The most recent cell edit, or ``None`` until the first edit:
        ``{"row", "column", "column_index", "value"}``,
        where ``row`` is the *data* row. The widget's data is already updated
        when this fires. Kept across re-renders until the next edit -- after
        a re-render or data replacement with new rows, a retained ``row``
        position can point at a different record, so key follow-up lookups
        off ``.widget.data``'s index at read time rather than the position.

        Requires ``editable=True``. Also fires for Python-side
        ``set_cell_value*()`` calls. Not rate-limited.
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("edited_cell"))

    def visible_data(self) -> "pd.DataFrame":
        """
        The grid's rows as currently displayed (after its sort and filter),
        as a pandas data frame — the ``selected()`` rectangles' coordinate
        space, so ``visible_data().iloc[r1:r2 + 1]`` maps a selection to rows.

        The whole frame until the user sorts, filters, or edits, and an
        empty frame when the filter matches nothing. May be briefly stale
        after a Python-side data
        replacement (``grid.data = df``) while a filter/sort is active,
        until the browser re-syncs the row map. Not rate-limited.
        """
        self._read_accessor("visible_data", raw=True)
        widget = cast("DataGrid", self.widget)
        if not widget._visible_rows and widget._transforms:
            # An empty row map with transforms applied is a filter that
            # matched nothing; get_visible_data() would return the whole
            # frame (it only applies a truthy row map). The same row map
            # with no transforms is the initial state (the whole frame).
            return widget.data.iloc[0:0]
        return widget.get_visible_data()

    # A DataFrame is a generic type (several renderers accept one), so it isn't
    # registered with as_widget()

    def _as_widget(self, value: ValueT) -> DataGrid:
        if is_pandas_dataframe(value):
            return dataframe_to_datagrid(cast("pd.DataFrame", value))
        return super()._as_widget(value)


def dataframe_to_datagrid(df: pd.DataFrame) -> DataGrid:
    try:
        from ipydatagrid import DataGrid
    except ImportError:
        raise ImportError(
            "Install the ipydatagrid package to use render_ipydatagrid with "
            "shinywidgets (pip install 'shinywidgets[ipydatagrid]')."
        )
    return DataGrid(df)
