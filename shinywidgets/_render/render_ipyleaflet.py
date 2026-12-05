from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, cast

from .._ipyleaflet import IPYLEAFLET_ACCESSORS
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    from ipyleaflet import Map as LeafletMap
else:
    LeafletMap = object


if TYPE_CHECKING:
    # So the mixin type-checks against the base it's always combined with
    # (at runtime it contributes nothing to the MRO beyond object).
    _IpyleafletBase = render_widget_base[Any, Any]
else:
    _IpyleafletBase = object


class _IpyleafletAccessors(_IpyleafletBase):
    """Accessor methods shared by render_ipyleaflet and render_leafmap (whose
    ipyleaflet backend is an ipyleaflet.Map)."""

    def _read_ipyleaflet(self, name: str) -> object:
        # A non-ipyleaflet backend (render_leafmap) raises a TypeError via
        # the specs' sentinel-reporting payloads
        return self._read_accessor(name)

    def bounds(self) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        """
        The map's viewport as ``((south, west), (north, east))`` in
        ``[lat, lng]`` order.

        Cancels (like a not-yet-rendered output) until the browser first
        reports it -- no ``req()`` guard needed. One update per pan or zoom,
        at gesture end, so not rate-limited. Reading it in a hidden (e.g.
        inactive tab) map reports the browser's last known bounds, which
        ipyleaflet may corrupt while hidden -- guard with your own visibility
        check if that matters (see ``website/gallery/showcases/superzip``).
        """
        return cast(
            Tuple[Tuple[float, float], Tuple[float, float]],
            self._read_ipyleaflet("bounds"),
        )

    def zoom(self) -> float:
        """
        The map's current zoom level (``float``). Also fires when Python sets
        ``zoom``. Not rate-limited.
        """
        return cast(float, self._read_ipyleaflet("zoom"))

    def center(self) -> List[float]:
        """
        The map's current center as ``[lat, lng]``. Not rate-limited.
        """
        return cast(List[float], self._read_ipyleaflet("center"))

    def clicked(self) -> Optional[Dict[str, Any]]:
        """
        The most recent map click as ipyleaflet reports it: a dict with
        ``type`` (``"click"``), ``coordinates`` (``[lat, lng]`` -- note the
        order; lonboard reports ``(lng, lat)``), and ``location``, or ``None``
        until the first click. Kept across
        re-renders until the user clicks the new map. A double-click
        publishes once: the second click has the same coordinates, so it
        isn't a change (the ``dblclick`` itself is ignored). Marker clicks
        don't bubble up to the map -- use a layer's own ``on_click`` for
        those.
        """
        return cast(Optional[Dict[str, Any]], self._read_ipyleaflet("clicked"))

    def drawn_features(self) -> List[Dict[str, Any]]:
        """
        The shapes drawn on the map's ``ipyleaflet.DrawControl``, as a list
        of GeoJSON Feature dicts (``[]`` until something is drawn; edits and
        deletions update it). Raises ``TypeError`` if the map has no
        ``DrawControl`` -- add one with ``m.add(DrawControl())`` (leafmap adds
        one by default).
        """
        # The attach emits sentinels rather than raising (it runs during
        # render, where a raise would break the output): a non-ipyleaflet
        # backend or a missing DrawControl is reported here, at read time.
        return cast(List[Dict[str, Any]], self._read_ipyleaflet("drawn_features"))


class render_ipyleaflet(_IpyleafletAccessors, render_widget_base[ValueT, LeafletMap]):
    """
    Reactively render an [ipyleaflet](https://ipyleaflet.readthedocs.io) map.

    `@render_ipyleaflet` is a decorator that creates a **render function** -- a
    function that returns the map to display and re-runs when the reactive
    values it reads change:

    ```python
    import ipyleaflet

    from shinywidgets import render_ipyleaflet


    @render_ipyleaflet
    def map():
        return ipyleaflet.Map(center=(51.48, 0), zoom=12)
    ```

    The render function should return an `ipyleaflet.Map` (requires ``pip install
    ipyleaflet``) or a subclass of it, such as a `leafmap.leafmap.Map`.

    In a filling layout, the map fills its container unless it has its own height
    (e.g., ``Layout(height="300px")``). Default heights set by a subclass (e.g.,
    leafmap's 600px) are treated as unset.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `Map` instance. Map state can also be read
    reactively with ``.read("some_trait")`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on `.widget`).

    **Responding to user interaction**: read the map's accessors in a reactive
    function (a ``@render.*`` function, ``@reactive.calc``, or
    ``@reactive.effect``), which re-runs whenever the user gestures, much
    like ``input.my_slider()``:

    * ``map.bounds()``: the viewport, ``((south, west), (north, east))``.
    * ``map.zoom()`` and ``map.center()``: the camera.
    * ``map.clicked()``: the most recent map click.
    * ``map.drawn_features()``: the shapes drawn on the map's DrawControl.

    Coordinates are ``[lat, lng]``, as ipyleaflet reports them (lonboard is
    ``(lng, lat)``). The accessors can't be read inside this output's own
    render function, which builds a new map each time it runs. For anything
    beyond them, use ``map.read()`` (a shortcut for
    :func:`~shinywidgets.reactive_read` on ``map.widget``).

    **Mutating the widget**: use `.widget` to update the rendered map in place
    (e.g., change its `zoom` or `center`, or add layers); trait changes on the
    widget are synced to the browser.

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

    Each accessor can also be read by name -- ``out.read("clicked")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = IPYLEAFLET_ACCESSORS
