from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Sequence, cast

from ipywidgets.widgets.widget import Widget
from shiny.render.renderer import ValueFn

from .._accessors import RatePolicy
from .._duckdb import restrict_duckdb_connection
from .._quak import QUAK_ACCESSORS
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    # duckdb ships with the embedding-atlas extra, so it may be absent
    import duckdb  # pyright: ignore[reportMissingImports]
    from quak import Widget as QuakWidget  # pyright: ignore[reportMissingImports]
else:
    QuakWidget = object


class render_quak(render_widget_base[ValueT, QuakWidget]):
    """
    Reactively render a [quak](https://github.com/manzt/quak) data table.

    `@render_quak` is a decorator that creates a **render function** -- a
    function that returns the table to display and re-runs when the reactive
    values it reads change:

    ```python
    import pandas as pd

    from shinywidgets import render_quak

    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})


    @render_quak
    def table():
        return df
    ```

    The render function may return either a DataFrame-like object (e.g., a pandas
    or polars `DataFrame`, or a pyarrow `Table`), which is coerced to a `quak.Widget`
    (requires ``pip install 'shinywidgets[quak]'``), or a `quak.Widget`. In a filling
    layout, the table grows to fit its container.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `quak.Widget` instance. Widget state can also be
    read reactively with ``.read("some_trait")`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: read the table's accessors in a
    reactive function (a ``@render.*`` function, ``@reactive.calc``, or
    ``@reactive.effect``), which re-runs whenever the user sorts or brushes,
    much like ``input.my_slider()``:

    * ``table.sql()``: the SQL query for the table's current sort and filter
      state.
    * ``table.data()``: the matching rows, as a lazy DuckDB relation.

    They can't be read inside this output's own render function, which builds
    a new table each time it runs. For anything beyond them, use
    ``table.read()`` (a shortcut for :func:`~shinywidgets.reactive_read` on
    ``table.widget``).

    **Mutating the widget**: use `.widget` to update the rendered table in
    place; trait changes on the widget are synced to the browser.

    **Security**: like `render_embedding_atlas`, quak runs its queries by
    sending SQL from the browser to the widget's DuckDB connection, so without
    restrictions any visitor can send arbitrary SQL, including SQL that reads or
    writes files on the server. The renderer locks down the widget's connection
    before display (``SET enable_external_access = false``; ``SET
    lock_configuration = true``); pass ``allow_unrestricted_connection=True`` to
    opt out (e.g., a local, single-user app). A connection whose configuration
    is already locked is left untouched (its owner took control of its
    settings), with a warning if external access is still on, since that alone
    doesn't stop ``read_csv()`` and friends. If you build the `quak.Widget` yourself from a DuckDB connection
    (``quak.Widget(con)``), the widget uses that connection directly, and
    DuckDB's lockdown is permanent (it can't be undone) and database-wide, so
    the first render locks it for every other use in the process: do any
    server-side file reads on it before the first render, or pass
    ``allow_unrestricted_connection=True`` for it.

    Even with the lockdown, a visitor can still send expensive queries, which
    block the Python process while they run.

    Parameters
    ----------
    allow_unrestricted_connection
        When ``True``, the widget's DuckDB connection is left as the render
        function returned it, without the lockdown described above. The default
        (``False``) is strongly recommended for deployed apps: an unrestricted
        connection lets any visitor run arbitrary SQL with the server process's
        permissions.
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
        How to rate-limit :meth:`sql` (debounced by default) and
        :func:`~shinywidgets.reactive_read` on the widget: ``"debounce"`` or
        ``"throttle"``. ``None`` (the default) keeps the debounce, and
        debounces ``reactive_read()`` only if ``rate_delay`` is given.
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.
    listen_to
        Accepted for consistency with other renderers, but not needed here:
        this renderer's accessors are always on. Unknown names raise at
        decoration time.

    Each accessor can also be read by name -- ``out.read("sql")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    def __init__(
        self,
        _fn: Optional[ValueFn[ValueT]] = None,
        *,
        width: Optional[str] = None,
        height: Optional[str] = None,
        fill: Optional[bool] = None,
        fillable: Optional[bool] = None,
        rate_policy: Optional[RatePolicy] = None,
        rate_delay: Optional[float] = None,
        listen_to: Optional[Sequence[str]] = None,
        allow_unrestricted_connection: bool = False,
    ):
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
        self.allow_unrestricted_connection = allow_unrestricted_connection

    _accessor_specs = QUAK_ACCESSORS

    def sql(self) -> str:
        """
        The SQL query for the table's current sort and filter state (a `str`).

        Brush quak's column histograms or sort a column and this query updates,
        debounced (250 ms) by default -- see the ``rate_policy`` and
        ``rate_delay`` parameters. While the table initializes the query is
        briefly empty, in which case reading this cancels (like reading an
        output that hasn't rendered yet), so no ``req()`` guard is needed. The
        query is read-only: setting it from Python doesn't change the table.
        """
        return cast(str, self._read_accessor("sql"))

    def data(self) -> "duckdb.DuckDBPyRelation":
        """
        The rows matching the current sort and filter, as a lazy DuckDB
        relation (materialize it with ``.df()``, ``.pl()``, or
        ``.aggregate(...)``).

        Re-reads whenever :meth:`sql` changes and runs the query on each read,
        so prefer calling it once inside a ``@reactive.calc`` and sharing the
        result over calling it in several outputs. Runs the published query
        that :meth:`sql` returns, so the two always describe the same state
        (even inside the debounce window).
        """
        # Run the published (debounced) query, not the live `sql` trait:
        # quak's own data() is `self._conn.query(self.sql)`, so this is the
        # same query path with the published sql (`_conn` is
        # upstream-internal).
        sql = self.sql()  # take the dependency (and cancel until the query is ready)
        return cast(QuakWidget, self.widget)._conn.query(sql)

    # DataFrames are a generic type that several renderers accept, so rather than
    # registering them in AS_WIDGET_MAP, coerce them here

    def _as_widget(self, value: ValueT) -> QuakWidget:
        if isinstance(value, Widget):
            widget = cast(QuakWidget, super()._as_widget(value))
        else:
            try:
                import quak  # pyright: ignore[reportMissingImports]
            except ImportError:
                raise ImportError(
                    "Install the quak package to use render_quak with shinywidgets (pip install 'shinywidgets[quak]')."
                )

            widget = quak.Widget(value)

        if not self.allow_unrestricted_connection:
            restrict_quak_connection(widget)
        return widget


def restrict_quak_connection(widget: QuakWidget) -> None:
    """
    Lock down a `quak.Widget`'s DuckDB connection, so the SQL the browser sends
    can't reach server files or change the connection's configuration.
    """
    con = getattr(widget, "_conn", None)
    if con is None:
        raise RuntimeError(
            "Couldn't find the quak.Widget's DuckDB connection (`_conn`), so its "
            "SQL access can't be restricted. If quak renamed this attribute, "
            "please report it. To render anyway, pass "
            "`allow_unrestricted_connection=True` to `@render_quak`."
        )
    restrict_duckdb_connection(con)
