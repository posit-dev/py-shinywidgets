import asyncio
import sys

import pytest
import shinywidgets._render.render_perspective as rw
from shiny.session import session_context
from shinywidgets._as_widget import as_widget

perspective = pytest.importorskip("perspective")
pd = pytest.importorskip("pandas")
pytest.importorskip("pyarrow")

from perspective.widget import PerspectiveWidget  # noqa: E402


def render(renderer: rw.render_perspective, value: object) -> object:
    @renderer
    def _():  # noqa: ANN202
        return value

    return asyncio.run(renderer._render())


def test_as_widget_perspective_table(widget_session) -> None:
    table = perspective.table({"a": [1, 2, 3]})
    with session_context(widget_session):
        res = as_widget(table)
    assert isinstance(res, PerspectiveWidget)
    assert res.table is table
    assert res.table_name == table.get_name()


def test_render_perspective_accepts_dataframe(widget_session) -> None:
    r = rw.render_perspective()
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    with session_context(widget_session):
        res = render(r, df)

    assert res is not None
    assert isinstance(r.widget, PerspectiveWidget)
    table = r.widget.table
    assert table is not None
    assert table.size() == 3
    assert {"a", "b"} <= set(table.columns())


def test_render_perspective_accepts_dataframe_subclass(widget_session) -> None:
    # A subclass defined outside pandas reports its own module, not "pandas"
    class MyDataFrame(pd.DataFrame):
        pass

    r = rw.render_perspective()
    df = MyDataFrame({"a": [1, 2, 3]})
    with session_context(widget_session):
        assert render(r, df) is not None
    assert isinstance(r.widget, PerspectiveWidget)
    table = r.widget.table
    assert table is not None
    assert table.size() == 3


def test_render_perspective_dataframes_are_private_to_their_widget(
    widget_session,
) -> None:
    # The browser reaches tables through the widget's client (its ProxySession),
    # so a DataFrame's table must not land on perspective's process-global server,
    # where every other session's viewer could list, read, and write it
    a, b = rw.render_perspective(), rw.render_perspective()
    # Compare the global server's table list before and after rather than
    # looking names up in it: perspective >= 5.11 names tables "untitled-N" per
    # server, so a private table can share its name with an unrelated global one
    global_before = perspective.GLOBAL_CLIENT.get_hosted_table_names()
    with session_context(widget_session):
        render(a, pd.DataFrame({"secret": [1, 2]}))
        render(b, pd.DataFrame({"other": [3]}))

    assert isinstance(a.widget, PerspectiveWidget)
    assert isinstance(b.widget, PerspectiveWidget)
    a_table, b_table = a.widget.table, b.widget.table
    assert a_table is not None and b_table is not None
    a_name, b_name = a_table.get_name(), b_table.get_name()
    assert perspective.GLOBAL_CLIENT.get_hosted_table_names() == global_before
    a_client, b_client = a.widget.client, b.widget.client
    assert a_client is not None and b_client is not None
    assert a_client.get_hosted_table_names() == [a_name]
    assert b_client.get_hosted_table_names() == [b_name]


def test_render_perspective_accepts_polars_dataframe(widget_session) -> None:
    pl = pytest.importorskip("polars")
    r = rw.render_perspective()
    with session_context(widget_session):
        assert render(r, pl.DataFrame({"a": [1, 2, 3]})) is not None
    assert isinstance(r.widget, PerspectiveWidget)
    table = r.widget.table
    assert table is not None
    assert table.size() == 3


def test_render_perspective_accepts_table(widget_session) -> None:
    r = rw.render_perspective()
    table = perspective.table({"a": [1, 2]})
    with session_context(widget_session):
        assert render(r, table) is not None
    assert isinstance(r.widget, PerspectiveWidget)
    assert r.widget.table is table


def test_render_perspective_accepts_widget(widget_session) -> None:
    r = rw.render_perspective()
    with session_context(widget_session):
        widget = PerspectiveWidget({"a": [1, 2]}, plugin="Datagrid")
        assert render(r, widget) is not None
    assert r.widget is widget


def test_render_perspective_rejects_unsupported_value(widget_session) -> None:
    class Unsupported:
        pass

    r = rw.render_perspective()
    with session_context(widget_session):
        with pytest.raises(TypeError, match="Don't know how to coerce"):
            render(r, Unsupported())


def test_render_perspective_dataframe_requires_perspective_widget(
    widget_session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(sys.modules, "perspective.widget", None)
    r = rw.render_perspective()
    with session_context(widget_session):
        with pytest.raises(
            ImportError, match=r"pip install 'shinywidgets\[perspective\]'"
        ):
            render(r, pd.DataFrame({"a": [1]}))
