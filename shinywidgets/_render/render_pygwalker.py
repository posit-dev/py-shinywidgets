from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict, Optional

from ipywidgets.widgets.widget import Widget
from packaging.version import Version

from .._dependencies import widget_pkg
from .._render_widget_base import ValueT, WidgetT, render_widget_base

if TYPE_CHECKING:
    from pygwalker.services.anywidget_widget import (  # pyright: ignore[reportMissingImports]
        WalkerAnyWidget as WalkerWidget,
    )
else:
    WalkerWidget = object


class render_pygwalker(render_widget_base[ValueT, WalkerWidget]):
    """
    Reactively render a [PyGWalker](https://docs.kanaries.net/pygwalker) data
    exploration app.

    `@render_pygwalker` is a decorator that creates a **render function** -- a
    function that returns the data to explore and re-runs when the reactive
    values it reads change:

    ```python
    import pandas as pd
    import pygwalker

    from shinywidgets import render_pygwalker

    # Optional: stop PyGWalker's update checks (server and browser)
    pygwalker.GlobalVarManager.set_privacy("offline")

    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})


    @render_pygwalker
    def walker():
        return df
    ```

    The render function may return either a pandas or polars `DataFrame` (which is
    coerced to a PyGWalker widget; requires ``pip install 'shinywidgets[pygwalker]'``)
    or a widget created by `pygwalker.api.anywidget.walk()` (use this to pass options
    like ``theme_key``).
    Don't use the top-level `pygwalker.walk()`: outside of Jupyter, it starts a
    blocking web server instead of returning a widget.

    Note
    ----
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered PyGWalker widget.

    **Responding to user interaction**: the widget has no traits that track
    the explorer's state, so there's nothing to
    :func:`~shinywidgets.reactive_read`.

    **Mutating the widget**: changing the explorer means re-rendering it.
    Each render sends PyGWalker's large JavaScript bundle to the browser, so
    avoid unnecessary re-renders.

    Outside of filling layouts, give it a height (e.g., ``"800px"``) that
    fits PyGWalker's UI.

    **Security**: PyGWalker computes charts by running SQL that the browser sends,
    sandboxed so visitors can only query the widget's own data. Nothing limits how
    expensive a query is, though, and a slow one blocks every session while it
    runs, so PyGWalker is best suited to trusted users.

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

    # DataFrames are generic (several renderers accept them), so they can't be
    # registered in AS_WIDGET_MAP
    def _as_widget(self, value: ValueT) -> WalkerWidget:
        if not (is_dataframe(value, "pandas") or is_dataframe(value, "polars")):
            widget = super()._as_widget(value)
            # A widget from walk() is PyGWalker's too, and needs the same checks as
            # one this renderer creates
            if is_walker_widget(widget):
                try:
                    require_sandboxed_pygwalker()
                except ImportError:
                    # Close it, or its comm opens anyway and the browser can reach
                    # the unsandboxed SQL handlers
                    widget.close()
                    raise
                harden_walker_widget(widget)
            return widget

        try:
            from pygwalker.api.anywidget import walk  # pyright: ignore[reportMissingImports]
        except ImportError:
            raise ImportError(
                "Install the pygwalker package to use render_pygwalker with shinywidgets (pip install 'shinywidgets[pygwalker]')."
            )

        require_sandboxed_pygwalker()
        return harden_walker_widget(walk(value))


# PyGWalker hands the browser a set of request handlers (see PygWalker._init_callback).
# Two of them let a visitor reach outside the app: `upload_spec_to_cloud` accepts a
# Kanaries token from the browser (which pygwalker writes to its config file and to
# process-wide state), so harden_walker_widget makes it refuse one; `open_in_desktop`
# has no safe form at all (it shells out to the server's `gw://` protocol handler with
# the whole data source in the URL), so it's rejected outright. pygwalker itself
# sandboxes the SQL handlers (one locked-down DuckDB connection per widget, and only
# read-only queries of the widget's own data) and drops open_in_desktop for some
# frameworks, but not for anywidget.
_WALKER_BLOCKED_ACTIONS = ("open_in_desktop",)


# Keep in sync with the `pygwalker` extra in pyproject.toml. 0.5.0.3 is the first
# release that sandboxes the browser's SQL; 0.6 reads polars and is what this
# renderer is tested against.
# TEMPORARY: "0.6.0rc0" until 0.6.0 is on PyPI, then "0.6.0".
_WALKER_MIN_VERSION = "0.6.0rc0"


# The browser picks both the name and the value of this setting, and pygwalker writes
# the token to its config file and to process-wide state (GlobalVarManager), so it
# must come from the app, not from a visitor.
_WALKER_TOKEN_MESSAGE = """\
shinywidgets rejected PyGWalker's upload_spec_to_cloud because the request supplied a
Kanaries token. Visitors can't set the server's credentials: pass kanaries_api_key to
pygwalker.api.anywidget.walk() (or set it in the environment) instead."""


def is_walker_widget(x: object) -> bool:
    # By package rather than class name: pygwalker has renamed its widget class
    # before, and any of its widgets needs the version check and hardening
    return any(widget_pkg(cls) == "pygwalker" for cls in type(x).__mro__)


def require_sandboxed_pygwalker() -> None:
    """
    Raise unless the installed pygwalker is at least `_WALKER_MIN_VERSION`.

    Releases before 0.5.0.3 run the browser's SQL unsandboxed on DuckDB's default
    connection, and pygwalker can be installed without the extra that pins this
    minimum. Reads the imported
    module's version, not the installed metadata, which a checkout on the path can
    shadow.
    """
    import pygwalker  # pyright: ignore[reportMissingImports]

    installed: str = pygwalker.__version__
    if Version(installed) < Version(_WALKER_MIN_VERSION):
        raise ImportError(
            f"@render_pygwalker requires pygwalker>={_WALKER_MIN_VERSION}, but "
            f"{installed} is installed (pip install 'shinywidgets[pygwalker]')."
        )


def walker_comm(widget: Widget) -> Optional[Any]:
    """PyGWalker's comm for `widget`, which holds its request handlers."""
    callbacks = getattr(getattr(widget, "_msg_callbacks", None), "callbacks", ())
    for callback in callbacks:
        owner = getattr(callback, "__self__", None)
        if isinstance(getattr(owner, "_endpoint_map", None), dict) and callable(
            getattr(owner, "register", None)
        ):
            return owner
    return None


def harden_walker_widget(widget: WidgetT) -> WidgetT:
    """
    Stop the browser requests `widget` handles from reaching outside the app: it refuses
    a visitor-supplied Kanaries token (see `_WALKER_TOKEN_MESSAGE`) and rejects the
    actions in `_WALKER_BLOCKED_ACTIONS`.

    Works on any PyGWalker widget, including one from `pygwalker.api.anywidget.walk()`,
    and is a no-op the second time round (widgets can be rendered again).
    """
    comm = walker_comm(widget)
    if comm is None:
        raise RuntimeError(
            "Can't secure this PyGWalker widget: shinywidgets can't find its request "
            "handlers. This usually means the installed pygwalker version isn't "
            "supported; please report it at "
            "https://github.com/posit-dev/py-shinywidgets/issues"
        )

    handlers = comm._endpoint_map
    upload_spec_to_cloud = handlers.get("upload_spec_to_cloud")
    if upload_spec_to_cloud is not None and not getattr(
        upload_spec_to_cloud, "_shinywidgets_rejects_tokens", False
    ):

        def reject_browser_token(data: Dict[str, Any]) -> Any:
            if data.get("newToken"):
                raise RuntimeError(_WALKER_TOKEN_MESSAGE)
            return upload_spec_to_cloud(data)

        reject_browser_token._shinywidgets_rejects_tokens = True  # pyright: ignore[reportFunctionMemberAccess]
        comm.register("upload_spec_to_cloud", reject_browser_token)

    for action in _WALKER_BLOCKED_ACTIONS:
        comm.register(action, _reject_walker_action(action))

    return widget


def _reject_walker_action(action: str) -> Callable[[Dict[str, Any]], Any]:
    def reject(_: Dict[str, Any]) -> Any:
        raise RuntimeError(
            f"shinywidgets doesn't allow PyGWalker's '{action}' action in a Shiny app."
        )

    return reject


def is_dataframe(x: object, pkg: str) -> bool:
    return any(
        widget_pkg(cls) == pkg and cls.__name__ == "DataFrame"
        for cls in type(x).__mro__
    )
