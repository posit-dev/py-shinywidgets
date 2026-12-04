from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, TypeVar, Union, cast

from .._reactable import REACTABLE_ACCESSORS
from .._render_widget_base import render_widget_base

if TYPE_CHECKING:
    # reactable isn't in the dev/test groups (see pyproject.toml)
    from reactable import Reactable  # pyright: ignore[reportMissingImports]
    from reactable.widgets import ReactableWidget  # pyright: ignore[reportMissingImports]
else:
    Reactable = ReactableWidget = object


# The values a @render_reactable render function may return: a Reactable (a
# props dataclass, coerced to its widget) or the ReactableWidget itself. String
# bound since reactable is an optional dependency.
ReactableValueT = TypeVar("ReactableValueT", bound="Union[Reactable, ReactableWidget]")


class render_reactable(render_widget_base[ReactableValueT, ReactableWidget]):
    """
    Reactively render a [reactable](https://machow.github.io/reactable-py/) table
    (the Python port of R's [reactable](https://glin.github.io/reactable/)).

    reactable builds interactive data tables -- sorting, per-column and global
    filtering, searching, pagination, row selection, row grouping/aggregation,
    expandable detail rows, custom cell renderers (Python or JavaScript), and
    themes -- all computed client-side, so interacting with the table never
    round-trips to the server.

    `@render_reactable` is a decorator that creates a **render function** -- a
    function that returns the table to display and re-runs when the reactive
    values it reads change:

    ```python
    from reactable import Reactable
    from reactable.data import cars_93

    from shinywidgets import render_reactable


    @render_reactable
    def tbl():
        return Reactable(cars_93)
    ```

    The render function may return either a `reactable.Reactable` (the usual
    choice; it is coerced to its widget) or a `reactable.widgets.ReactableWidget`.
    Both require ``pip install 'shinywidgets[reactable]'``.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `ReactableWidget` instance.

    **Responding to user interaction**: read the output's accessors in a
    reactive context, e.g. ``tbl.selected()`` or ``tbl.sorted()`` (see
    the methods below). Each silently cancels (like ``req(False)``) until
    the browser has reported the table's state, shortly after the table first
    renders.

    Row *clicks* aren't part of the reported state, but reactable's own
    ``on_click=JS(...)`` prop can forward them as an ordinary Shiny input:

    ```python
    Reactable(
        df,
        on_click=JS(
            "function(rowInfo, colInfo, state) {"
            "  Shiny.setInputValue('row_clicked', {row: rowInfo.index, col: colInfo.id}, {priority: 'event'});"
            "}"
        ),
    )
    ```

    **Mutating the widget**: to update the table when the data changes,
    either re-render it (i.e., have the render function read the relevant
    inputs/reactives) or send new data through ``.widget.props`` -- a props
    update preserves the user's sort, filter, page, and selection. Note the
    dict is a trait, so replace it (mutating ``.widget.props["data"]`` in
    place never syncs), for example:

    ```python
    @reactive.effect
    def _():
        tbl.widget.props = {**tbl.widget.props, "data": df().to_dict(orient="records")}
    ```

    Other props update the same way:

    ```python
    @reactive.effect
    def _():
        tbl.widget.props = {**tbl.widget.props, "defaultPageSize": input.page_size()}
    ```

    The accessors address the table through its ``element_id`` prop, so
    ``render_reactable`` defaults it to a unique value when unset (a
    user-provided ``element_id`` is respected, and must be unique per page,
    as in R).

    In a filling layout, the table fills its container. Setting reactable's own
    ``height=`` prop opts out of filling (akin to an explicit ipywidgets
    ``Layout(height=...)``). Missing values (NaN) in the data render as empty
    cells.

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

    Examples
    --------
    ```python
    from reactable import ColFormat, Column, Reactable
    from reactable.data import cars_93
    from shiny.express import ui
    from shinywidgets import render_reactable


    @render_reactable
    def tbl():
        return Reactable(
            cars_93[:, ["manufacturer", "model", "price"]],
            columns={"price": Column(format=ColFormat(prefix="$"))},
            filterable=True,
            searchable=True,
        )
    ```

    Each accessor can also be read by name -- ``out.read("selected")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = REACTABLE_ACCESSORS

    def selected(self) -> List[int]:
        """
        The currently selected rows, as 0-based positions in the table's data.

        Positions are in *data* coordinates (like ``df.iloc``), not display
        coordinates: sorting, filtering, or paging the table doesn't change
        them. Empty when nothing is selected. Requires the table's
        ``selection=`` prop to be set. Silently cancels (``req(False)``) until
        the browser first reports the table's state, shortly after render. Not
        rate-limited.

        Positions are into the *current* data: after a re-render with new
        data (or a ``.widget.props`` data replacement), a retained position
        can point at a different row until the table re-reports. To track
        rows across data changes, include an ID column and resolve positions
        against the data the table currently shows
        (``df.iloc[tbl.selected()]["id"]``).
        """
        return cast("List[int]", self._read_accessor("selected"))

    def page(self) -> int:
        """
        The current page, 0-based (reactable's own convention; add 1 to match
        the page numbers the table displays).

        Silently cancels (``req(False)``) until the browser first reports the
        table's state, shortly after render. Not rate-limited.
        """
        return cast("int", self._read_accessor("page"))

    def sorted(self) -> List[Dict[str, Any]]:
        """
        The current sort, as a list of ``{"id": column, "desc": bool}``
        entries (one per sorted column, in priority order; empty when unsorted).

        Silently cancels (``req(False)``) until the browser first reports the
        table's state, shortly after render. Not rate-limited.
        """
        return cast("List[Dict[str, Any]]", self._read_accessor("sorted"))

    def filtered(self) -> List[Dict[str, Any]]:
        """
        The current per-column filters, as a list of ``{"id": column,
        "value": filter}`` entries (empty when unfiltered).

        Silently cancels (``req(False)``) until the browser first reports the
        table's state, shortly after render. Debounced (250 ms) by default,
        since filters update per keystroke; see the ``rate_policy`` and
        ``rate_delay`` parameters.
        """
        return cast("List[Dict[str, Any]]", self._read_accessor("filtered"))

    def search(self) -> str:
        """
        The current global search string (``""`` when the search box is
        empty).

        Silently cancels (``req(False)``) until the browser first reports the
        table's state, shortly after render. Debounced (250 ms) by default,
        since search updates per keystroke; see the ``rate_policy`` and
        ``rate_delay`` parameters.
        """
        return cast("str", self._read_accessor("search"))

    def _as_widget(self, value: ReactableValueT) -> ReactableWidget:
        # Both accepted value types route through as_widget() (a ReactableWidget
        # is returned as-is; a Reactable goes to as_widget_reactable()). The
        # reactable stylesheet rides along with every widget open (see
        # widget_open_extras()), not auto_output_ui(), so it's also present in
        # core-UI apps that write output_widget() themselves.
        widget = cast("ReactableWidget", super()._as_widget(value))
        # The state bridge addresses tables by their elementId prop (see
        # shinywidgets/_reactable.py); default it to a unique value when unset
        # so the accessors work without the user setting one.
        props = dict(widget.props or {})
        if not props.get("elementId"):
            comm_id = getattr(widget.comm, "comm_id", None)
            props["elementId"] = f"shinywidgets-reactable-{comm_id or id(widget)}"
            widget.props = props
        return widget
