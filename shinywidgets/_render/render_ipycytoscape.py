from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, cast

from ipywidgets.widgets.widget import Widget

from .._cytoscape import CYTOSCAPE_ACCESSORS
from .._render_widget_base import ValueT, render_widget_base

if TYPE_CHECKING:
    from ipycytoscape import CytoscapeWidget
else:
    CytoscapeWidget = object


class render_ipycytoscape(render_widget_base[ValueT, CytoscapeWidget]):
    """
    Reactively render an [ipycytoscape](https://github.com/cytoscape/ipycytoscape)
    network graph.

    `@render_ipycytoscape` is a decorator that creates a **render function** --
    a function that returns the graph to display and re-runs when the reactive
    values it reads change:

    ```python
    import networkx as nx

    from shinywidgets import render_ipycytoscape


    @render_ipycytoscape
    def graph():
        return nx.karate_club_graph()
    ```

    The render function may return either a `networkx.Graph` (which is coerced to
    an `ipycytoscape.CytoscapeWidget`; requires ``pip install 'shinywidgets[ipycytoscape]'``)
    or an
    `ipycytoscape.CytoscapeWidget` widget.

    Note
    ---
    **Accessing the rendered widget**: the render function gains two
    read-only attributes: `.value`, the value it most recently returned, and
    `.widget`, the rendered `CytoscapeWidget` instance.

    **Responding to user interaction**: the output has methods that read what
    the user does in the graph, much like ``input.my_slider()`` reads an
    input. Call them in a reactive function (a ``@render.*`` function,
    ``@reactive.calc``, or ``@reactive.effect``), which then re-runs whenever
    the interaction changes:

    * ``clicked_node()``: the JSON data of the most recently clicked node.
    * ``clicked_edge()``: the JSON data of the most recently clicked edge.
    * ``selected_nodes()``: the data dicts of the currently selected nodes.
    * ``selected_edges()``: the data dicts of the currently selected edges.

    ``clicked_node()`` and ``clicked_edge()`` return ``None`` until the
    interaction happens (a normal state, not an error, so check for it, or use
    ``req(graph.clicked_node())``), and keep their value across re-renders (the
    last interaction still happened, though its payload refers to the previous
    render's graph). For other event types, register
    callbacks with `CytoscapeWidget.on()` inside the render function, before
    returning the widget, and have them set a :class:`~shiny.reactive.value`
    (registering there also means an interaction right at display isn't
    missed).

    ipycytoscape makes nodes unselectable by default, so ``selected_nodes()``
    stays ``[]`` unless you create the widget with `auto_unselectify=False`
    and set `selectable = True` on each node (plus
    `box_selection_enabled=True` for shift-drag selection). Each node's
    selection is also synced to its `selected` trait, readable with
    :func:`~shinywidgets.reactive_read` (e.g., ``reactive_read(node,
    "selected")`` on a node in ``.widget.graph.nodes``).

    **Mutating the widget**: use `.widget` to update the graph in place
    (e.g., `.widget.set_style()`, `.widget.set_layout()`, or setting
    `classes` on the nodes in `.widget.graph.nodes`) without re-rendering.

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
        How to rate-limit :func:`~shinywidgets.reactive_read` on the widget
        and on its graph's child ``Node``/``Edge`` widgets, which own the
        traits worth reading (``selected`` on both, ``grabbed`` on nodes):
        ``"debounce"`` or ``"throttle"``. ``None`` (the default) debounces
        ``reactive_read()`` only if ``rate_delay`` is given, and keeps the
        ``selected_nodes()``/``selected_edges()`` accessors' own debounce
        default (0.25s), which these kwargs override. Nodes or edges added
        to the graph after the render aren't covered (re-render to cover
        them).
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.

    Each accessor can also be read by name -- ``out.read("clicked_node")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = CYTOSCAPE_ACCESSORS

    def _rate_policy_widgets(self, widget: CytoscapeWidget) -> Tuple[Widget, ...]:
        # The interaction traits worth rate-limiting (`selected` on both,
        # `grabbed` on nodes) live on the child Node/Edge widgets, not the
        # CytoscapeWidget itself
        return (widget, *widget.graph.nodes, *widget.graph.edges)

    def clicked_node(self) -> Optional[Dict[str, Any]]:
        """
        The most recently clicked node, as its cytoscape ``ele.json()`` dict
        (its ``"data"`` key holds the node's data, including ``"id"``).

        Returns ``None`` until the user clicks a node, and keeps its value
        across re-renders (the payload then refers to the previous render's
        graph -- node ids may not exist in the new one), so use
        ``req(graph.clicked_node())`` to wait for a click. Node ids are
        strings, even for integer networkx nodes.
        Clicking the same node twice doesn't fire twice. Not rate-limited.
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("clicked_node"))

    def clicked_edge(self) -> Optional[Dict[str, Any]]:
        """
        The most recently clicked edge, as its cytoscape ``ele.json()`` dict
        (its ``"data"`` key holds the edge's data, including ``"id"``,
        ``"source"``, and ``"target"``).

        Returns ``None`` until the user clicks an edge, and keeps its value
        across re-renders, so use ``req(graph.clicked_edge())`` to wait
        for a click. Edge ids generated from networkx graphs are fresh UUIDs
        each render, so a retained payload's id won't exist in the new
        graph. Clicking the same edge twice doesn't fire twice. Not
        rate-limited.
        """
        return cast(Optional[Dict[str, Any]], self._read_accessor("clicked_edge"))

    def selected_nodes(self) -> List[Dict[str, Any]]:
        """
        The currently selected nodes, as their ``data`` dicts (each
        including its ``"id"``), in graph order; ``[]`` when nothing is
        selected.

        Unlike ``clicked_node()``, this covers box/multi-select, and it
        doesn't reset on re-render. ipycytoscape makes nodes unselectable
        by default: create the widget with `auto_unselectify=False` and set
        `selectable = True` on each node (plus `box_selection_enabled=True`
        for shift-drag selection). Debounced by default (0.25s; see the
        renderer's ``rate_policy``/``rate_delay`` parameters).
        """
        return cast(List[Dict[str, Any]], self._read_accessor("selected_nodes"))

    def selected_edges(self) -> List[Dict[str, Any]]:
        """
        The currently selected edges, as their ``data`` dicts (each
        including its ``"id"``, ``"source"``, and ``"target"``), in graph
        order; ``[]`` when nothing is selected.

        See :meth:`selected_nodes` for selection setup and rate limiting.
        """
        return cast(List[Dict[str, Any]], self._read_accessor("selected_edges"))

    def _as_widget(self, value: ValueT) -> CytoscapeWidget:
        # A networkx graph is a generic type (render_ipysigma accepts one too), so
        # it's coerced here rather than registered in AS_WIDGET_MAP
        if is_networkx_graph(value):
            return networkx_to_cytoscape(value)
        return cast(CytoscapeWidget, super()._as_widget(value))


def is_networkx_graph(value: object) -> bool:
    try:
        from networkx import Graph
    except ImportError:
        return False
    return isinstance(value, Graph)


def networkx_to_cytoscape(graph: object) -> CytoscapeWidget:
    try:
        from ipycytoscape import CytoscapeWidget as Widget
    except ImportError:
        raise ImportError(
            "Install the ipycytoscape package to use networkx graphs with shinywidgets (pip install 'shinywidgets[ipycytoscape]')."
        )

    res = Widget()
    res.graph.add_graph_from_networkx(graph)
    return res
