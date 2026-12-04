from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Any, Optional, Sequence, cast

from shiny.render.renderer import ValueFn

from .._accessors import RatePolicy
from .._duckdb import restrict_duckdb_connection
from .._embedding_atlas import EMBEDDING_ATLAS_ACCESSORS, rows_for_predicate
from .._render_widget_base import render_widget_base

if TYPE_CHECKING:
    # embedding-atlas requires Python 3.11+, so it's absent from 3.10 environments
    if sys.version_info >= (3, 11):
        from embedding_atlas.widget import EmbeddingAtlasWidget  # pyright: ignore[reportMissingImports]
    else:
        from ipywidgets import Widget as EmbeddingAtlasWidget
else:
    EmbeddingAtlasWidget = object


class render_embedding_atlas(
    render_widget_base[EmbeddingAtlasWidget, EmbeddingAtlasWidget]
):
    """
    Reactively render an [Embedding Atlas](https://apple.github.io/embedding-atlas/)
    explorer.

    `@render_embedding_atlas` is a decorator that creates a **render function**
    -- a function that returns the explorer to display and re-runs when the
    reactive values it reads change:

    ```python
    import pandas as pd
    from embedding_atlas.widget import EmbeddingAtlasWidget

    from shinywidgets import render_embedding_atlas

    df = pd.DataFrame(
        {
            "x": [0.0, 1.0, 0.1],
            "y": [0.0, 1.0, 0.2],
            "text": ["alpha", "beta", "gamma"],
        }
    )


    @render_embedding_atlas
    def atlas():
        return EmbeddingAtlasWidget(df, x="x", y="y", text="text")
    ```

    The render function should return an `embedding_atlas.widget.EmbeddingAtlasWidget`
    (requires ``pip install 'shinywidgets[embedding_atlas]'``, which needs Python 3.11
    or newer).
    Unlike the other decorators, a bare data frame isn't enough to build the widget, so
    construct it yourself, passing the data frame along with the columns that describe
    the embedding (e.g., ``EmbeddingAtlasWidget(df, x="x", y="y", text="text")``).
    The embedding (scatter) view itself requires a browser with WebGPU and its
    ``shader-f16`` feature (e.g., recent Chrome, Edge, or Firefox); elsewhere, the
    rest of the explorer still works. The explorer needs room: in a non-filling
    layout, give the output a height of at least ``"600px"``.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `EmbeddingAtlasWidget` instance.

    **Responding to user interaction**: the filter a user builds in the
    browser is synced to the widget's (upstream-internal) `_predicate`
    trait: read ``atlas.selected_rows()`` for the filtered rows, or
    ``atlas.predicate()`` for the filter as a SQL expression, reactively
    (``atlas.read("_predicate")`` remains available for the raw trait).

    **Mutating the widget**: the explorer doesn't respond to trait changes
    made from Python; to change it, re-render.

    **Security**: the explorer runs its queries by sending SQL from the browser to
    the widget's DuckDB connection, and without restrictions any visitor can send
    arbitrary SQL, including SQL that reads or writes files on the server. To
    protect against this, the renderer locks down the widget's connection before
    display (``SET enable_external_access = false``; ``SET lock_configuration =
    true``), so that only the data you gave the widget is reachable. If you locked
    the connection's configuration yourself (``SET lock_configuration = true``),
    the renderer leaves your configuration untouched (warning if external access
    is still on, since that alone doesn't stop ``read_csv()`` and friends). Pass
    ``allow_unrestricted_connection=True`` to opt out of the lockdown (e.g., for a
    local, single-user app).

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
    rate_policy
        How to rate-limit :meth:`predicate` and :meth:`selected_rows`
        (debounced by default) and :func:`~shinywidgets.reactive_read` on the widget:
        ``"debounce"`` or ``"throttle"``. ``None`` (the default) keeps the
        debounce, and debounces ``reactive_read()`` only if ``rate_delay`` is
        given.
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.
    listen_to
        Accepted for consistency with other renderers, but not needed here:
        this renderer's accessors are always on. Unknown names raise at
        decoration time.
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

    Each accessor can also be read by name -- ``out.read("predicate")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    def __init__(
        self,
        _fn: Optional[ValueFn[EmbeddingAtlasWidget]] = None,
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

    _accessor_specs = EMBEDDING_ATLAS_ACCESSORS

    def predicate(self) -> Optional[str]:
        """
        The explorer's current cross-filter as a DuckDB SQL boolean
        expression (e.g. ``(("group")::TEXT IS NOT DISTINCT FROM 'c')``), or
        ``None`` when nothing is filtered. Built from every chart's clicks
        and brushes and the embedding view's lasso.

        For pushing the filter into your own SQL or aggregation; use
        :meth:`selected_rows` for the filtered rows themselves. Debounced
        (250 ms) by default; see the ``rate_policy`` and ``rate_delay``
        parameters.
        """
        return cast(Optional[str], self._read_accessor("predicate"))

    def selected_rows(self) -> Any:
        """
        The rows passing the explorer's current cross-filter (see
        :meth:`predicate`), as the same frame type (pandas or polars) the
        `EmbeddingAtlasWidget` was built from, including a ``__row_index__``
        column of positions into the original frame.

        All rows while nothing is filtered (library semantics). Computed
        from the same published filter :meth:`predicate` reports, so the two
        always describe the same selection, even mid-debounce. Runs a
        DuckDB query per call, so read it in a ``@reactive.calc`` when
        several outputs need it. Debounced (250 ms) by default.
        """
        predicate = cast(Optional[str], self._read_accessor("predicate", raw=True))
        return rows_for_predicate(cast("EmbeddingAtlasWidget", self.widget), predicate)

    def _as_widget(self, value: EmbeddingAtlasWidget) -> EmbeddingAtlasWidget:
        widget = super()._as_widget(value)
        if not self.allow_unrestricted_connection:
            restrict_embedding_atlas_connection(widget)
        return widget


def restrict_embedding_atlas_connection(widget: EmbeddingAtlasWidget) -> None:
    """
    Lock down an `EmbeddingAtlasWidget`'s DuckDB connection, so the SQL the
    browser sends can't reach server files or change the connection's
    configuration.
    """
    # `_connection` is upstream-internal (like the `_predicate` trait this
    # renderer already relies on); embedding-atlas is pre-1.0, so fail loudly if
    # it disappears rather than silently render an unrestricted widget.
    con = getattr(widget, "_connection", None)
    if con is None:
        raise RuntimeError(
            "Couldn't find the EmbeddingAtlasWidget's DuckDB connection "
            "(`_connection`), so its SQL access can't be restricted. If "
            "embedding-atlas renamed this attribute, please report it. To render "
            "anyway, pass `allow_unrestricted_connection=True` to "
            "`@render_embedding_atlas`."
        )
    restrict_duckdb_connection(con)
