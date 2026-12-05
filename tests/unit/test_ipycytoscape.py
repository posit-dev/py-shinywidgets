from __future__ import annotations

import asyncio
import sys
from collections.abc import Iterator

import ipycytoscape
import networkx as nx
import pytest
import shinywidgets._render.render_ipycytoscape as rw
import shinywidgets._render_widget_base as rwb
from shiny import Session
from shiny.session import session_context


@pytest.fixture(autouse=True)
def in_session(widget_session: Session) -> Iterator[None]:
    with session_context(widget_session):
        yield


def make_graph() -> nx.Graph:
    g = nx.Graph()
    g.add_edges_from([("a", "b"), ("b", "c")])
    return g


def test_networkx_graph_is_coerced_to_cytoscape_widget() -> None:
    res = rw.render_ipycytoscape()._as_widget(make_graph())
    assert isinstance(res, ipycytoscape.CytoscapeWidget)
    assert {n.data["id"] for n in res.graph.nodes} == {"a", "b", "c"}
    assert len(res.graph.edges) == 2


def test_directed_networkx_graph_is_coerced() -> None:
    g = nx.DiGraph([("a", "b")])
    res = rw.render_ipycytoscape()._as_widget(g)
    assert isinstance(res, ipycytoscape.CytoscapeWidget)
    assert len(res.graph.edges) == 1


def test_cytoscape_widget_passes_through_unchanged() -> None:
    w = ipycytoscape.CytoscapeWidget()
    assert rw.render_ipycytoscape()._as_widget(w) is w


def test_unsupported_value_raises_type_error() -> None:
    class NotAGraph: ...

    with pytest.raises(TypeError, match="coerce"):
        rw.render_ipycytoscape()._as_widget(NotAGraph())


def test_missing_ipycytoscape_gives_install_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "ipycytoscape", None)
    with pytest.raises(
        ImportError, match=r"pip install 'shinywidgets\[ipycytoscape\]'"
    ):
        rw.render_ipycytoscape()._as_widget(make_graph())


def test_render_exposes_cytoscape_widget() -> None:
    r = rw.render_ipycytoscape()

    @r
    def _():  # noqa: ANN202
        return make_graph()

    res = asyncio.run(r._render())

    assert res is not None
    assert isinstance(r.widget, ipycytoscape.CytoscapeWidget)
    assert res["widget_pkg"] == "ipycytoscape"


def test_rate_policy_registers_on_child_nodes_and_edges() -> None:
    # The traits worth rate-limiting (`selected`, `grabbed`) live on the
    # graph's child Node/Edge widgets, not the CytoscapeWidget itself
    from shinywidgets._accessors import rate_policy_for

    r = rw.render_ipycytoscape(rate_policy="debounce", rate_delay=0.5)

    @r
    def _():  # noqa: ANN202
        return make_graph()

    asyncio.run(r._render())

    widget = r.widget
    assert widget is not None
    for child in (widget, *widget.graph.nodes, *widget.graph.edges):
        rate = rate_policy_for(child)
        assert rate is not None
        assert (rate.policy, rate.delay) == ("debounce", 0.5)


def test_rate_policy_covers_late_children_only_on_rerender() -> None:
    # Children added to the graph after a render aren't covered (the
    # documented limitation), but re-rendering the same widget covers them
    from shinywidgets._accessors import rate_policy_for

    w = ipycytoscape.CytoscapeWidget()
    w.graph.add_graph_from_networkx(make_graph())

    r = rw.render_ipycytoscape(rate_policy="debounce", rate_delay=0.5)

    @r
    def _():  # noqa: ANN202
        return w

    asyncio.run(r._render())
    for child in (*w.graph.nodes, *w.graph.edges):
        assert rate_policy_for(child) is not None

    async def add_late_node() -> None:
        # The selection accessors observe graph membership, so this
        # emit goes through their debounce limiter, whose timer needs a
        # running event loop
        w.graph.add_node(ipycytoscape.Node(data={"id": "d"}))

    asyncio.run(add_late_node())
    late_node = w.graph.nodes[-1]
    assert rate_policy_for(late_node) is None

    asyncio.run(r._render())
    rate = rate_policy_for(late_node)
    assert rate is not None
    assert (rate.policy, rate.delay) == ("debounce", 0.5)


def test_layout_defaults_fill_by_default() -> None:
    _, fill = rwb.set_layout_defaults(ipycytoscape.CytoscapeWidget())
    assert fill is True


def test_explicit_widget_height_disables_fill() -> None:
    w = ipycytoscape.CytoscapeWidget()
    w.layout.height = "300px"
    _, fill = rwb.set_layout_defaults(w)
    assert fill is False
