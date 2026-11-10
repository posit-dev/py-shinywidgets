from __future__ import annotations

import ast
import asyncio
import json
import sys
from typing import Any

import mols2grid
import pandas as pd
import pytest
import shinywidgets._render.render_mols2grid as rw
from mols2grid.molgrid import MolGrid
from mols2grid.widget import MolGridWidget
from shiny import Session
from shiny.session import session_context

DF = pd.DataFrame(
    {
        "SMILES": ["CCO", "c1ccccc1", "CCC(C)CC"],
        "ID": ["ethanol", "benzene", "isopentane"],
    }
)


def render(renderer: rw.render_mols2grid, fn: Any, session: Session) -> Any:
    renderer(fn)
    with session_context(session):
        return asyncio.run(renderer._render())


def test_render_mols2grid_coerces_dataframe(widget_session: Session) -> None:
    r = rw.render_mols2grid()
    res = render(r, lambda: DF, widget_session)

    assert isinstance(res, dict)
    # The widget's frontend renders the grid itself -- no Box stacking or
    # iframed HTML document
    assert isinstance(r.widget, MolGridWidget)

    assert isinstance(r.grid, MolGrid)
    assert r.grid.widget is r.widget
    # Sessions get their own grid name (mols2grid's selection registry is
    # process-global), never the collision-prone "default"
    assert r.grid._grid_id.startswith("shiny")
    assert r.grid._grid_id != "default"


def test_render_mols2grid_passes_through_molgrid(widget_session: Session) -> None:
    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF, name="my-grid")

    r = rw.render_mols2grid()
    render(r, lambda: grid, widget_session)

    assert r.grid is grid
    assert grid._grid_id == "my-grid"
    assert r.widget is grid.widget


def test_render_mols2grid_errors_on_default_grid_name(widget_session: Session) -> None:
    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF)

    r = rw.render_mols2grid()
    with pytest.raises(ValueError, match="default grid name"):
        render(r, lambda: grid, widget_session)


def test_render_kwargs_reach_the_widget(widget_session: Session) -> None:
    r = rw.render_mols2grid(subset=["ID"], tooltip=["ID"], n_items_per_page=2)
    render(r, lambda: DF, widget_session)

    assert isinstance(r.widget, MolGridWidget)
    # display() serializes the rendering options into the widget's `options`
    # trait for its frontend
    options = json.loads(r.widget.options)
    list_config = options["gridConfig"]["listConfig"]
    assert list_config["page"] == 2
    assert list_config["data"][0]["data-ID"] == "ethanol"


def test_grid_kwargs_reach_the_molgrid_constructor(widget_session: Session) -> None:
    r = rw.render_mols2grid(size=(150, 100), name="my-grid", cache_selection=True)
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    assert r.grid.img_size == (150, 100)
    # A name passed to the decorator overrides the session-unique default
    assert r.grid._grid_id == "my-grid"


def test_draw_options_reach_the_molgrid_constructor(widget_session: Session) -> None:
    # mols2grid.display() hands its leftover kwargs to MolGrid(), whose remaining
    # **kwargs are RDKit draw options; without the same split they'd be forwarded
    # to the renderer instead (and raise a TypeError)
    r = rw.render_mols2grid(addStereoAnnotation=True, subset=["ID"])
    assert r.grid_kwargs == {"addStereoAnnotation": True}
    assert r.render_kwargs == {"subset": ["ID"]}

    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    draw_opts = getattr(r.grid, "draw_opts")
    assert draw_opts["addStereoAnnotation"] is True
    # A rendering option must not leak into the drawing options
    assert "subset" not in draw_opts


def test_prerender_draw_options_reach_rdkit(widget_session: Session) -> None:
    # With prerender=True, MolGrid() applies its **kwargs to a real MolDrawOptions
    r = rw.render_mols2grid(prerender=True, addAtomIndices=True)
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    opts = getattr(r.grid, "MolDrawOptions")
    assert opts.addAtomIndices is True


def test_rendering_option_wins_when_a_name_is_ambiguous(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # mols2grid pops its rendering options first, so a name that both a MolGrid()
    # option and a rendering option would accept is treated as a rendering option
    monkeypatch.setattr(rw, "_mols2grid_render_kwargs", lambda: frozenset({"size"}))
    r = rw.render_mols2grid(size=(150, 100), subset=["ID"])

    assert r.render_kwargs == {"size": (150, 100)}
    assert r.grid_kwargs == {"subset": ["ID"]}


def test_kwarg_split_follows_mols2grid_signatures() -> None:
    # The split is derived from mols2grid's own signatures, so a mols2grid upgrade
    # can't silently misroute an option (e.g. by adding a MolGrid() constructor
    # option that this package still thinks is a rendering option)
    import inspect

    render_params = rw._mols2grid_render_kwargs()
    assert {"subset", "tooltip", "sort_by", "n_items_per_page"} <= render_params

    ctor_params = set(inspect.signature(MolGrid.__init__).parameters) - {
        "self",
        "df",
        "smiles_col",
        "mol_col",
        "kwargs",
    }
    assert not (ctor_params & render_params)


def test_prerender_inlines_svg_in_the_widget_options(widget_session: Session) -> None:
    r = rw.render_mols2grid(prerender=True)
    render(r, lambda: DF, widget_session)

    assert isinstance(r.widget, MolGridWidget)
    # prerender draws the molecules server-side, inlining SVG into the data
    options = json.loads(r.widget.options)
    data = options["gridConfig"]["listConfig"]["data"]
    assert "<?xml" in data[0]["data-img"]


@pytest.mark.parametrize("prerender", [True, False])
def test_static_template_is_rejected(widget_session: Session, prerender: bool) -> None:
    # The static template renders an HTML document (for printing), not a
    # widget, so it can't be a Shiny output. It must be rejected before
    # display() runs: with prerender=False, display() would otherwise raise
    # its own ValueError about enabling prerender first.
    r = rw.render_mols2grid(prerender=prerender, template="static")
    with pytest.raises(TypeError, match="static"):
        render(r, lambda: DF, widget_session)


def test_custom_smiles_col(widget_session: Session) -> None:
    df = DF.rename(columns={"SMILES": "smiles"})
    r = rw.render_mols2grid(smiles_col="smiles")
    render(r, lambda: df, widget_session)

    assert isinstance(r.grid, MolGrid)
    assert r.grid.smiles_col == "smiles"


def test_mol_col(widget_session: Session) -> None:
    from rdkit import Chem

    df = pd.DataFrame({"mol": [Chem.MolFromSmiles(s) for s in DF["SMILES"]]})
    # smiles_col=None with a mol_col would trip a mols2grid bug (it creates a
    # column named NaN); the renderer names the generated SMILES column instead
    r = rw.render_mols2grid(smiles_col=None, mol_col="mol")
    render(r, lambda: df, widget_session)

    assert isinstance(r.grid, MolGrid)
    assert "SMILES" in r.grid.dataframe.columns


def test_missing_smiles_column_raises(widget_session: Session) -> None:
    r = rw.render_mols2grid()
    with pytest.raises((KeyError, ValueError)):
        render(r, lambda: pd.DataFrame({"ID": ["a"]}), widget_session)


def test_render_mols2grid_rejects_bad_return_type(widget_session: Session) -> None:
    r = rw.render_mols2grid()

    @r
    def _():  # noqa: ANN202
        # mols2grid.display() returns the grid's widget, not a grid
        return mols2grid.display(DF)

    with session_context(widget_session):
        with pytest.raises(TypeError, match="MolGrid or a pandas.DataFrame"):
            asyncio.run(r._render())


def test_render_mols2grid_requires_mols2grid_package(
    widget_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(sys.modules, "mols2grid", None)
    r = rw.render_mols2grid()

    @r
    def _():  # noqa: ANN202
        return DF

    with session_context(widget_session):
        with pytest.raises(
            ImportError, match=r"pip install 'shinywidgets\[mols2grid\]'"
        ):
            asyncio.run(r._render())


def test_use_iframe_is_deprecated(widget_session: Session) -> None:
    r = rw.render_mols2grid(use_iframe=False)
    with pytest.warns(UserWarning, match="use_iframe"):
        render(r, lambda: DF, widget_session)

    assert isinstance(r.widget, MolGridWidget)


def test_selection_trait_parses_with_ast_literal_eval(
    widget_session: Session,
) -> None:
    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    # The selection trait is a repr string with unquoted keys, not JSON
    r.grid.widget.selection = str({0: "CCO", 2: "CCC(C)CC"})
    assert ast.literal_eval(r.grid.widget.selection) == {0: "CCO", 2: "CCC(C)CC"}
    with pytest.raises(json.JSONDecodeError):
        json.loads(r.grid.widget.selection)


def test_grid_is_read_only() -> None:
    r = rw.render_mols2grid()
    with pytest.raises(RuntimeError, match=r"`grid` attribute .* read only"):
        r.grid = object()  # type: ignore[misc]


def test_grid_is_none_before_render() -> None:
    r = rw.render_mols2grid()
    assert r.grid is None


def test_grid_names_are_unique_per_output_in_a_session(
    widget_session: Session,
) -> None:
    # Two grids in one session share the browser window, so a shared name
    # would cross-wire their selections (mols2grid keys its selection
    # registry by grid name)
    r1 = rw.render_mols2grid()
    r2 = rw.render_mols2grid()

    def grid_a():  # noqa: ANN202
        return DF

    def grid_b():  # noqa: ANN202
        return DF

    render(r1, grid_a, widget_session)
    render(r2, grid_b, widget_session)

    assert isinstance(r1.grid, MolGrid) and isinstance(r2.grid, MolGrid)
    assert r1.grid._grid_id != r2.grid._grid_id

    # A re-render of the same output keeps its name (so mols2grid's global
    # selection registry doesn't grow per render)
    first = r1.grid._grid_id
    render(r1, grid_a, widget_session)
    assert isinstance(r1.grid, MolGrid)
    assert r1.grid._grid_id == first


def test_session_end_prunes_the_mols2grid_selection_registry(
    widget_session: Session,
) -> None:
    from mols2grid.select import register

    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    name = r.grid._grid_id
    # mols2grid records selections in a module-level dict keyed by grid name, and
    # never prunes it; without the renderer's cleanup, one (potentially large)
    # selection dict would survive every session a server has ever served
    r.grid.widget.selection = str({0: "CCO"})
    assert register.SELECTIONS[name] == {0: "CCO"}

    asyncio.run(widget_session.close())

    assert name not in register.SELECTIONS


def test_grid_names_are_namespaced_per_module(widget_session: Session) -> None:
    # Output ids are only unique within their namespace: two module instances in one
    # session can each register an output named "grid", and they share a browser
    # window, so a name built from the bare output id would cross-wire them
    from shiny import module

    renderers: dict[str, rw.render_mols2grid] = {}

    @module.server
    def mod_server(input: Any, output: Any, session: Session) -> None:
        @rw.render_mols2grid()
        def grid():  # noqa: ANN202
            return DF

        renderers[str(session.ns)] = grid

    with session_context(widget_session):
        mod_server("mod_a")
        mod_server("mod_b")

    names: dict[str, str] = {}
    for mod, r in renderers.items():
        # Not the render() helper: re-decorating would recapture the output id
        # from the root session, rather than the module's namespace
        with session_context(widget_session):
            asyncio.run(r._render())
        assert isinstance(r.grid, MolGrid)
        names[mod] = r.grid._grid_id

    assert names["mod_a"] != names["mod_b"]
    assert "mod_a" in names["mod_a"]
    assert "mod_b" in names["mod_b"]


def test_grid_names_follow_explicit_output_ids(widget_session: Session) -> None:
    # @output(id=...) assigns the final output id after the renderer is created,
    # so two functions with the same name (e.g. `_`) registered under different
    # explicit ids must still get distinct grid names
    def _():  # noqa: ANN202
        return DF

    with session_context(widget_session):
        r1 = rw.render_mols2grid()(_)
        r2 = rw.render_mols2grid()(_)
        widget_session.output(id="grid_a")(r1)
        widget_session.output(id="grid_b")(r2)
        asyncio.run(r1._render())
        asyncio.run(r2._render())

    assert isinstance(r1.grid, MolGrid) and isinstance(r2.grid, MolGrid)
    # The registry key lives on the grid (the widget's `name` trait isn't
    # populated from it in mols2grid 3.0)
    assert "grid_a" in r1.grid._grid_id
    assert "grid_b" in r2.grid._grid_id


def test_grid_names_disambiguate_unicode_output_ids(widget_session: Session) -> None:
    # The name slug replaces non-ASCII with '-', so without a digest distinct
    # ids like café/cafè would collapse to the same name and cross-wire
    # their selections
    def _():  # noqa: ANN202
        return DF

    with session_context(widget_session):
        r1 = rw.render_mols2grid()(_)
        r2 = rw.render_mols2grid()(_)
        widget_session.output(id="café")(r1)
        widget_session.output(id="cafè")(r2)
        asyncio.run(r1._render())
        asyncio.run(r2._render())

    assert isinstance(r1.grid, MolGrid) and isinstance(r2.grid, MolGrid)
    assert r1.grid._grid_id != r2.grid._grid_id


def test_selection_survives_rerender_with_generated_name(
    widget_session: Session,
) -> None:
    # The generated name is stable across re-renders, and the renderer defaults
    # cache_selection=True so mols2grid restores the selection instead of
    # clearing it (its own default) when the grid is reconstructed
    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})

    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    # The restored selection is seeded as JSON (mols2grid 3.0's on-trait
    # format, which stringifies the row-index keys)
    assert json.loads(r.grid.widget.selection) == {"0": "CCO"}


def test_cached_selection_cleared_when_rows_change(
    widget_session: Session,
) -> None:
    # A cached selection is positional ({0: "CCO"} refers to a row, not a
    # molecule), so restoring it onto a different row-to-molecule mapping
    # would select the wrong molecules
    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})

    # Same rows, same order: preserved
    render(r, lambda: DF.copy(), widget_session)
    assert isinstance(r.grid, MolGrid)
    assert json.loads(r.grid.widget.selection) == {"0": "CCO"}

    # Reordered rows: the cached selection would now point at benzene
    render(r, lambda: DF.iloc[::-1].reset_index(drop=True), widget_session)
    assert isinstance(r.grid, MolGrid)
    assert json.loads(r.grid.widget.selection) == {}


def test_stale_cached_selection_does_not_return_when_rows_stay_changed(
    widget_session: Session,
) -> None:
    # Changed rows disable the cache for that render, but upstream leaves the
    # previous rows' registry entry intact; a later cacheable render of the
    # changed rows must not restore those row positions onto different
    # molecules, and get_selection() must not expose the stale entry in the
    # meantime
    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})

    changed = DF.iloc[::-1].reset_index(drop=True)
    render(r, lambda: changed, widget_session)
    assert isinstance(r.grid, MolGrid)
    assert json.loads(r.grid.widget.selection) == {}
    assert r.grid.get_selection().empty

    # Same changed rows again: caching re-enables, but there is nothing
    # (valid) to restore
    render(r, lambda: changed.copy(), widget_session)
    assert isinstance(r.grid, MolGrid)
    assert json.loads(r.grid.widget.selection) == {}


def test_selected_accessor_reads_parsed_selection(
    widget_session: Session,
) -> None:
    from shiny.types import SilentException

    r = rw.render_mols2grid()
    # Before the first render there is no value to read: the accessor
    # req()s, like reading a not-yet-rendered output in a reactive context
    with pytest.raises(SilentException):
        r.selected()

    render(r, lambda: DF, widget_session)
    # Reading outside a reactive context returns the current value without
    # taking a dependency (matching .value/.widget)
    assert r.selected() == {}

    # The accessor parses the widget's repr-string trait into a dict
    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})
    assert r.selected() == {0: "CCO"}


def test_selected_accessor_seeds_current_value_on_reattach(
    widget_session: Session,
) -> None:
    # A state accessor must publish the trait's current value at attach
    # time, or a re-render would reset the readable selection to None until
    # the next checkbox toggle
    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})
    assert r.selected() == {0: "CCO"}

    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    # mols2grid 3 serializes the selection trait as JSON
    assert json.loads(r.grid.widget.selection) == {"0": "CCO"}
    assert r.selected() == {0: "CCO"}


def test_selected_accessor_reactively_invalidates(
    widget_session: Session,
) -> None:
    from shiny import reactive

    r = rw.render_mols2grid()
    render(r, lambda: DF, widget_session)

    reads: list[Any] = []

    with session_context(widget_session):

        @reactive.Effect
        def _() -> None:
            reads.append(r.selected())

        async def main() -> None:
            await reactive.flush()
            assert reads == [{}]
            assert isinstance(r.grid, MolGrid)
            r.grid.widget.selection = str({0: "CCO"})
            await reactive.flush()
            # The trait change must invalidate the dependency .selected took
            assert reads == [{}, {0: "CCO"}]

        asyncio.run(main())


def test_cached_selection_cleared_when_rows_change_via_rename(
    widget_session: Session,
) -> None:
    # MolGrid applies `rename` in its constructor, so the fingerprint must be
    # computed against the renamed columns -- otherwise the molecule column
    # isn't found, the fingerprint is constant, and a stale positional
    # selection is restored onto different molecules
    df = DF.rename(columns={"SMILES": "sm"})
    r = rw.render_mols2grid(rename={"sm": "SMILES"})
    render(r, lambda: df, widget_session)

    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})

    # Same columns, but row 0 is now ethane: the cached selection must clear
    df2 = df.copy()
    df2["sm"] = ["CC", "c1ccccc1", "CCC(C)CC"]
    render(r, lambda: df2, widget_session)

    assert isinstance(r.grid, MolGrid)
    assert r.grid.widget.selection == "{}"


def test_redisplay_does_not_accumulate_callback_observers(
    widget_session: Session,
) -> None:
    # mols2grid's display() observes callback_kwargs with a new partial every
    # time and never unobserves, so re-displaying a supplied grid would
    # invoke the callback once per past display
    calls: list[Any] = []

    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF, name="callback-dedupe-grid")

    r = rw.render_mols2grid(callback=calls.append)
    render(r, lambda: grid, widget_session)
    render(r, lambda: grid, widget_session)
    render(r, lambda: grid, widget_session)

    grid.widget.callback_kwargs = str({"idx": 0})

    assert calls == [{"idx": 0}]


def test_redisplay_with_new_callback_retires_the_old_one(
    widget_session: Session,
) -> None:
    calls1: list[Any] = []
    calls2: list[Any] = []

    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF, name="callback-change-grid")

    r1 = rw.render_mols2grid(callback=calls1.append)
    render(r1, lambda: grid, widget_session)
    r2 = rw.render_mols2grid(callback=calls2.append)
    render(r2, lambda: grid, widget_session)

    grid.widget.callback_kwargs = str({"idx": 2})

    assert calls1 == []
    assert calls2 == [{"idx": 2}]


def test_foreign_supplied_grid_raises_before_cleanup_registration(
    widget_session: Session,
) -> None:
    from mols2grid.select import register
    from shiny import App, ui
    from shiny._connection import MockConnection

    from tests.unit.conftest import widget_test_server

    # A grid owned by session A can't be rendered in session B; the rejection
    # must happen before any side effect on A's selection registry entry
    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF, name="foreign-grid")
    render(rw.render_mols2grid(), lambda: grid, widget_session)
    grid.widget.selection = str({0: "CCO"})
    assert register.SELECTIONS["foreign-grid"] == {0: "CCO"}

    session_b = App(ui.page_fluid(), widget_test_server)._create_session(
        MockConnection()
    )
    with pytest.raises(RuntimeError, match="displayed"):
        render(rw.render_mols2grid(), lambda: grid, session_b)

    asyncio.run(session_b.close())
    assert register.SELECTIONS["foreign-grid"] == {0: "CCO"}


def test_row_fingerprint_tolerates_missing_molecules() -> None:
    # Missing molecules (None/NaN/pd.NA) must not break the fingerprint
    # (mols2grid 2.2.0's own mol->SMILES coercion raises on them, but that's
    # upstream behavior -- the fingerprint just can't add a failure of its own)
    from rdkit import Chem

    df = pd.DataFrame({"mol": [Chem.MolFromSmiles("CCO"), None, float("nan"), pd.NA]})
    fingerprint = rw._mols2grid_row_fingerprint(df, "SMILES", "mol")
    assert fingerprint
    assert rw._mols2grid_row_fingerprint(df, "SMILES", "mol") == fingerprint
    assert rw._mols2grid_row_fingerprint(df.iloc[::-1], "SMILES", "mol") != (
        fingerprint
    )


def test_cache_selection_explicitly_disabled_clears_on_rerender(
    widget_session: Session,
) -> None:
    r = rw.render_mols2grid(cache_selection=False)
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})

    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    assert r.grid.widget.selection == "{}"


def test_explicit_name_keeps_mols2grid_cache_default(
    widget_session: Session,
) -> None:
    # An explicit name may be deliberately shared across grids, so the
    # renderer must not force cache_selection on it
    r = rw.render_mols2grid(name="no-forced-cache-grid")
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})

    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    assert r.grid.widget.selection == "{}"


def test_session_end_prunes_selection_registry_for_supplied_grid(
    widget_session: Session,
) -> None:
    from mols2grid.select import register

    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF, name="supplied-cleanup-grid")

    r = rw.render_mols2grid()
    render(r, lambda: grid, widget_session)

    grid.widget.selection = str({0: "CCO"})
    assert register.SELECTIONS["supplied-cleanup-grid"] == {0: "CCO"}

    asyncio.run(widget_session.close())

    assert "supplied-cleanup-grid" not in register.SELECTIONS


def test_session_scoped_grid_renders_again_after_invalidation(
    widget_session: Session,
) -> None:
    # A MolGrid held in session state (e.g. via session_lifetime()) and
    # returned from a re-rendering output: invalidation closes the widget
    # display() created, and the next render must replace it, not fail the
    # ownership check (foreign or user-closed widgets are still rejected)
    import shinywidgets._shinywidgets as sw

    with session_context(widget_session):
        grid = mols2grid.MolGrid(DF, name="reused-grid")

    r = rw.render_mols2grid()
    render(r, lambda: grid, widget_session)
    w1 = grid.widget
    with session_context(widget_session):
        sw.close_widget(w1)

    render(r, lambda: grid, widget_session)
    assert isinstance(grid.widget, MolGridWidget)
    assert grid.widget is not w1


def test_session_end_prunes_selection_registry_for_explicit_name(
    widget_session: Session,
) -> None:
    from mols2grid.select import register

    # An explicit `name` replaces the generated one, so the session-end cleanup
    # has to be registered under the effective name, not the generated one
    r = rw.render_mols2grid(name="explicit-name-cleanup-grid")
    render(r, lambda: DF, widget_session)

    assert isinstance(r.grid, MolGrid)
    r.grid.widget.selection = str({0: "CCO"})
    assert register.SELECTIONS["explicit-name-cleanup-grid"] == {0: "CCO"}

    asyncio.run(widget_session.close())

    assert "explicit-name-cleanup-grid" not in register.SELECTIONS


def test_grid_name_stable_within_and_unique_across_sessions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeSession:
        def __init__(self, id: str) -> None:
            self.id = id

    monkeypatch.setattr(rw, "get_current_session", lambda: FakeSession("a b/c"))
    assert rw.grid_name() == "shiny-a-b-c"
    # Stable across re-renders of the same session (so mols2grid's global
    # selection registry doesn't grow per render)
    assert rw.grid_name() == rw.grid_name()

    monkeypatch.setattr(rw, "get_current_session", lambda: FakeSession("d"))
    assert rw.grid_name() != "shiny-a-b-c"

    monkeypatch.setattr(rw, "get_current_session", lambda: None)
    assert rw.grid_name() == "shiny"


def test_clicked_needs_the_click_channel_enabled() -> None:
    # The clicked() accessor only exists when the grid document was rendered
    # with the click channel (clicks=True or a Python callback -- a JS
    # callback runs in the browser and posts nothing to Python)
    r = rw.render_mols2grid()
    assert "clicked" not in r._accessors.names()
    with pytest.raises(RuntimeError, match="clicks=True"):
        r.clicked()

    assert "clicked" in rw.render_mols2grid(clicks=True)._accessors.names()
    assert (
        "clicked" in rw.render_mols2grid(callback=lambda *args: None)._accessors.names()
    )
    assert (
        "clicked"
        not in rw.render_mols2grid(callback="console.log('clicked')")._accessors.names()
    )


def test_clicked_absent_when_clicks_true_meets_a_js_callback() -> None:
    # clicks=True normally keeps clicked(), but with a JavaScript callback
    # the document never posts to Python (clicks=True's injected no-op is
    # skipped for any explicit callback), so there is no click channel
    r = rw.render_mols2grid(clicks=True, callback="console.log('clicked')")
    assert "clicked" not in r._accessors.names()
    with pytest.raises(RuntimeError, match="clicks=True"):
        r.clicked()


def test_clicked_accessor_reads_clicked_row(widget_session: Session) -> None:
    # Clicking a molecule's image (not its checkbox) posts the whole row to
    # the callback_kwargs trait; .clicked() parses it reactively
    r = rw.render_mols2grid(clicks=True)
    render(r, lambda: DF, widget_session)

    # No click has happened yet
    assert r.clicked() is None

    assert isinstance(r.grid, MolGrid)
    row = {"mols2grid-id": 0, "ID": "ethanol", "SMILES": "CCO"}
    r.grid.widget.callback_kwargs = str(row)
    assert r.clicked() == row


def test_clicked_accessor_is_retained_on_rerender(widget_session: Session) -> None:
    # A re-render keeps the last click (it still happened) until the user
    # clicks the new grid
    r = rw.render_mols2grid(clicks=True)
    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    r.grid.widget.callback_kwargs = str({"mols2grid-id": 0, "ID": "ethanol"})
    assert r.clicked() is not None

    render(r, lambda: DF, widget_session)
    assert r.clicked()["ID"] == "ethanol"


def test_clicked_accessor_reactively_invalidates(widget_session: Session) -> None:
    from shiny import reactive

    r = rw.render_mols2grid(clicks=True)
    render(r, lambda: DF, widget_session)

    reads: list[Any] = []

    with session_context(widget_session):

        @reactive.Effect
        def _() -> None:
            reads.append(r.clicked())

        async def main() -> None:
            await reactive.flush()
            assert reads == [None]
            assert isinstance(r.grid, MolGrid)
            r.grid.widget.callback_kwargs = str({"mols2grid-id": 1, "ID": "benzene"})
            await reactive.flush()
            assert reads == [None, {"mols2grid-id": 1, "ID": "benzene"}]

        asyncio.run(main())


def test_clicks_true_renders_the_click_target(widget_session: Session) -> None:
    # mols2grid only renders a per-cell click target (and so only posts
    # callback_kwargs) when a Python callback is set; clicks=True supplies a
    # no-op one so the channel exists without an imperative callback.
    # (The needle is the element in the cell template, not the bare class
    # name: the frontend's CSS styles .m2g-callback whether or not a
    # callback is set)
    r = rw.render_mols2grid(clicks=True)
    render(r, lambda: DF, widget_session)
    assert isinstance(r.widget, MolGridWidget)
    opts = json.loads(r.widget.options)
    assert opts["gridConfig"]["callback"]["callbackType"] == "python"
    assert "m2g-callback" in opts["gridConfig"]["listConfig"]["item"]

    r2 = rw.render_mols2grid()
    render(r2, lambda: DF, widget_session)
    assert isinstance(r2.widget, MolGridWidget)
    opts2 = json.loads(r2.widget.options)
    assert opts2["gridConfig"]["callback"]["callbackFn"] is None
    assert "m2g-callback" not in opts2["gridConfig"]["listConfig"]["item"]


def test_clicks_true_does_not_clobber_explicit_callback(
    widget_session: Session,
) -> None:
    # An explicit callback already enables the click target; clicks=True must
    # not replace it with the no-op
    calls: list[Any] = []
    r = rw.render_mols2grid(clicks=True, callback=calls.append)
    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    r.grid.widget.callback_kwargs = str({"mols2grid-id": 0})
    assert calls == [{"mols2grid-id": 0}]


def test_clicks_true_does_not_clobber_js_callback(
    widget_session: Session,
) -> None:
    # mols2grid also accepts a JavaScript callback (a raw JS string, or a
    # _JSCallback from mols2grid.callbacks) -- non-callable, so a
    # "not callable" guard would mistake it for no callback and replace it
    # with the no-op
    r = rw.render_mols2grid(clicks=True, callback="onCellClick(data);")
    render(r, lambda: DF, widget_session)
    assert isinstance(r.widget, MolGridWidget)
    opts = json.loads(r.widget.options)
    callback = opts["gridConfig"]["callback"]
    # The JS callback itself is kept...
    assert callback["callbackType"] == "js"
    assert callback["callbackFn"] == "onCellClick(data);"
    # ...and, like any explicit callback, it enables the click target
    assert "m2g-callback" in opts["gridConfig"]["listConfig"]["item"]


def test_clicked_accessor_observes_before_first_read(
    widget_session: Session,
) -> None:
    # The clicked accessor attaches at render (not on first read):
    # with no seeding, a click that lands before the first .clicked() read
    # would otherwise never be emitted, and the read would return None
    r = rw.render_mols2grid(clicks=True)
    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    row = {"mols2grid-id": 0, "ID": "ethanol"}
    r.grid.widget.callback_kwargs = str(row)
    assert r.clicked() == row


def test_none_render_does_not_raise(widget_session: Session) -> None:
    # A render function returning None renders nothing; the render-time
    # clicked attach must not choke on the absent widget -- neither on a
    # first render to None, nor on a re-render to None after a successful
    # render
    r = rw.render_mols2grid(clicks=True)
    assert render(r, lambda: None, widget_session) is None

    render(r, lambda: DF, widget_session)
    assert isinstance(r.grid, MolGrid)
    assert render(r, lambda: None, widget_session) is None
    assert r.grid is None


def test_listen_to_not_routed_to_widget_kwargs() -> None:
    # listen_to is a renderer kwarg: it must not leak into the **kwargs split
    # between MolGrid() and the grid's rendering
    r = rw.render_mols2grid(listen_to=["selected"])
    assert "listen_to" not in r.render_kwargs
    assert "listen_to" not in r.grid_kwargs
    with pytest.raises(ValueError, match="bogus"):
        rw.render_mols2grid(listen_to=["bogus"])
