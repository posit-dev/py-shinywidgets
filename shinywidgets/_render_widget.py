from __future__ import annotations

import warnings
from typing import Dict, Optional, Tuple

from ipywidgets.widgets.widget import Widget
from shiny.render.renderer import Jsonifiable

from ._dependencies import widget_pkg
from ._duckdb import duckdb_settings
from ._render_widget_base import WidgetT, render_widget_base


# In the generic case, just relay whatever the user's return type is
# since we're not doing any coercion
class render_widget(render_widget_base[WidgetT, WidgetT]):
    """
    Reactively render an ipywidget.

    `@render_widget` is a decorator that creates a **render function** -- a
    function that returns the widget to display and re-runs when the reactive
    values it reads change:

    ```python
    from ipywidgets import IntSlider

    from shinywidgets import render_widget


    @render_widget
    def slider():
        return IntSlider(value=7, min=0, max=10)
    ```

    The render function should return an `ipywidgets.Widget`. (Other return values
    are passed through `as_widget()`, which coerces objects from several popular
    packages, but prefer the dedicated decorators like `render_plotly` for those, since
    they provide better type checking.)

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `ipywidgets.Widget` instance. Widget state can
    also be read reactively with ``.read("some_trait")`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: this renderer has no accessors; read
    widget traits with ``.read("some_trait")`` (above).

    **Mutating the widget**: use `.widget` to update the rendered widget in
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
        How to rate-limit accessors on this renderer that declare a default
        policy, and :func:`~shinywidgets.reactive_read` on its widget. ``None``
        (the default) leaves each accessor's own default in place, and
        debounces ``reactive_read()`` only if ``rate_delay`` is given.
    rate_delay
        The rate-limit window in seconds. ``0`` disables rate limiting.
        Defaults to each accessor's own setting (0.25 for those that declare
        one).

    Examples
    --------
    ```python
    from shiny import App, ui
    from shinywidgets import output_widget, render_widget
    import ipywidgets as widgets

    app_ui = ui.page_fluid(output_widget("slider"))


    def server(input, output, session):
        @render_widget
        def slider():
            return widgets.IntSlider(value=5, min=0, max=10)


    app = App(app_ui, server)
    ```

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    async def _render(self) -> Jsonifiable | None:
        res = await super()._render()
        warn_if_unrestricted_sql_widget(self._widget)
        return res


# Widgets that execute browser-sent SQL on a DuckDB connection, keyed by
# widget_pkg() (matched over the widget's MRO, as in _LAYOUT_DEFAULTS). The
# dedicated renderers lock the connection down (restrict_duckdb_connection());
# plain @render_widget can't, so it warns instead. Values are the attribute
# holding the connection (as in restrict_*_connection()) and the dedicated
# renderer to point the user at.
SQL_WIDGET_CONNECTIONS: Dict[str, Tuple[str, str]] = {
    "quak": ("_conn", "render_quak"),
    "mosaic_widget": ("con", "render_mosaic_widget"),
    "embedding_atlas": ("_connection", "render_embedding_atlas"),
}


def warn_if_unrestricted_sql_widget(widget: Optional[Widget]) -> None:
    """
    Warn when a SQL-executing widget (see `SQL_WIDGET_CONNECTIONS`) is
    rendered without its DuckDB connection locked down: the browser can
    otherwise run arbitrary SQL on it (e.g., read server files). A connection
    the author locked down completely (configuration locked and external
    access off) is left unwarned: its owner took control of its settings.
    """
    if widget is None:
        return
    # A SQL-executing widget nested in the returned widget (e.g., a VBox
    # child) has its own live comm the browser can send SQL over, so check
    # every reachable widget, not just the root. Local import: _shinywidgets
    # imports this module.
    from ._shinywidgets import walk_widget_tree

    for w in walk_widget_tree((widget,)):
        entry: Optional[Tuple[str, str]] = None
        for cls in type(w).__mro__:
            entry = SQL_WIDGET_CONNECTIONS.get(widget_pkg(cls))
            if entry is not None:
                break
        if entry is None:
            continue
        attr, renderer = entry
        con = getattr(w, attr, None)
        if con is not None:
            try:
                external_access, locked = duckdb_settings(con)
            except Exception:
                # Not (or no longer) a DuckDB connection: warn below, as if
                # the attribute were missing
                external_access, locked = True, False
            # An author that locked the connection down themselves took
            # control of its settings. Locking the configuration alone still
            # allows read_csv() etc., so only a complete lockdown is left
            # unwarned
            if locked and not external_access:
                continue
        warnings.warn(
            f"A `{type(w).__name__}` rendered with `@render_widget` has a "
            "DuckDB connection that isn't locked down: any visitor can run "
            "SQL on it that reads server files. Use `@shinywidgets."
            f"{renderer}` instead, which locks the connection down by default, "
            "or lock it down yourself (`SET enable_external_access = false`, "
            "then `SET lock_configuration = true`) before returning the "
            "widget. If you already locked the configuration, recreate the "
            "connection first: a locked connection rejects further SET "
            "commands.",
            stacklevel=2,
        )
