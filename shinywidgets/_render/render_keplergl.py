from __future__ import annotations

import sys
from importlib.metadata import version as package_version
from typing import TYPE_CHECKING, Any, Dict, cast

from packaging.version import Version

from .._keplergl import CONFIG as KEPLERGL_CONFIG
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    import pandas as pd
    from keplergl import KeplerGl
else:
    KeplerGl = object


class render_keplergl(render_widget_base[ValueT, KeplerGl]):
    """
    Reactively render a [kepler.gl](https://kepler.gl) map.

    `@render_keplergl` is a decorator that creates a **render function** -- a
    function that returns the map (or its data) to display and re-runs when the
    reactive values it reads change:

    ```python
    import pandas as pd

    from shinywidgets import render_keplergl

    cities = pd.DataFrame(
        {"lat": [37.77, 40.71], "lon": [-122.42, -74.01], "city": ["SF", "NYC"]}
    )


    @render_keplergl
    def map():
        return cities
    ```

    The render function may return either a `pandas.DataFrame` or
    `geopandas.GeoDataFrame` (which is coerced to a `keplergl.KeplerGl` widget with
    the data added as a single dataset named ``"data"``, the ``dataId`` to use in a
    kepler.gl ``config``; requires ``pip install 'shinywidgets[keplergl]'``) or a
    `keplergl.KeplerGl` widget. In a filling layout, the map is resized to fit its
    container, unless the `KeplerGl` widget was given a ``height`` other than
    kepler.gl's default (400). An explicit ``height`` on the output (see ``height``
    below) takes precedence over the widget's own. While the output sizes the map,
    the browser sets the widget's ``height`` to the size it measures, so change the
    output's size rather than setting the widget's ``height`` from Python.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `KeplerGl` instance. Map configuration can also
    be read reactively with ``.read("some_trait")`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: ``map.config()`` reads the map's
    kepler.gl configuration as the user pans, zooms, and edits. It's opt-in
    (``listen_to=["config"]``); see :meth:`config`. For anything beyond it,
    use ``map.read()`` (a shortcut for :func:`~shinywidgets.reactive_read`
    on ``map.widget``).

    **Mutating the widget**: use `.widget` to update the rendered map in
    place; trait changes on the widget are synced to the browser. The output
    sizes the map itself, so change the output's size rather than setting
    the widget's ``height`` from Python.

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

    _accessor_specs = (KEPLERGL_CONFIG,)

    def config(self) -> Dict[str, Any]:
        """
        The map's kepler.gl configuration (layers, filters, viewport, map
        style), as the browser last reported it.

        Opt-in (``listen_to=["config"]``): kepler.gl syncs the whole config
        on every store dispatch -- per animation frame while
        panning/zooming, with no debounce -- so the trait is muted unless
        the accessor is enabled. Debounced (250 ms) by default; see
        ``rate_policy``/``rate_delay``. For a one-off read, or to read
        ``.widget.config`` directly, turn native events on app-wide with
        ``shinywidgets.config(native_events=True)``.
        """
        return cast(Dict[str, Any], self._read_accessor("config"))

    def _as_widget(self, value: ValueT) -> KeplerGl:
        # A DataFrame is generic (several renderers accept one), so it's only
        # coerced here rather than via AS_WIDGET_MAP
        # (Only import pandas, an optional dependency, if it's already in use)
        if "pandas" in sys.modules:
            import pandas as pd

            if isinstance(value, pd.DataFrame):
                return dataframe_to_keplergl(value)
        return super()._as_widget(value)


def dataframe_to_keplergl(df: pd.DataFrame) -> KeplerGl:
    # keplergl 0.3.x imports pkg_resources, which setuptools >= 82 no longer ships
    hint = "pip install 'shinywidgets[keplergl]'"
    try:
        from keplergl import KeplerGl
    except ModuleNotFoundError as e:
        if e.name == "keplergl":
            raise ImportError(
                f"Install the keplergl package to use kepler.gl with shinywidgets ({hint})."
            )
        raise ImportError(
            f"keplergl failed to import (missing module {e.name!r}); "
            f"@render_keplergl requires keplergl>=0.4.0rc4 ({hint})."
        ) from e

    if Version(package_version("keplergl")) < Version("0.4.0rc4"):
        raise ImportError(
            f"@render_keplergl requires keplergl>=0.4.0rc4, but {package_version('keplergl')} "
            f"is installed ({hint})."
        )

    import pandas as pd

    # Arrow would send an index other than a RangeIndex as an extra column,
    # which kepler.gl shows as a field (keplergl's JSON serialization drops it)
    if not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index(drop=True)

    # Unlike keplergl's default JSON serialization, Arrow keeps missing values
    # (NaN isn't valid JSON) and is more compact
    return KeplerGl(data={"data": df}, use_arrow=True)
