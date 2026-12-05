from __future__ import annotations

import ast
import hashlib
import inspect
import re
import warnings
from functools import lru_cache, partial
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    Optional,
    Sequence,
    TypeVar,
    Union,
    cast,
)

from ipywidgets.widgets import HTML, Box, Layout
from ipywidgets.widgets.widget import Widget
from shiny.render.renderer import Jsonifiable, ValueFn
from shiny.session import get_current_session

from .._accessors import AccessorSpec, Emit, RatePolicy
from .._dependencies import is_pandas_dataframe
from .._render_widget_base import render_widget_base
from .._shinywidgets import foreign_or_closed_widget, is_process_global, ownership_error

if TYPE_CHECKING:
    import pandas as pd
    from mols2grid.molgrid import MolGrid
else:
    MolGrid = object


# String bound: mols2grid (and pandas) are optional dependencies.
Mols2GridValueT = TypeVar("Mols2GridValueT", bound="Union[MolGrid, pd.DataFrame]")


def _grid_widget_of(box: Widget) -> Any:
    """
    The MolGridWidget inside the composite Box that _as_widget() returns
    (Box([grid.widget, html])).

    Attach functions for render_mols2grid's accessors receive the composite
    Box, so they locate the bridge widget structurally; an isinstance check
    (rather than children[0]) fails loudly if the composite ever changes.
    """
    # local import: mols2grid is an optional extra
    from mols2grid.widget import MolGridWidget

    for child in getattr(box, "children", ()):
        if isinstance(child, MolGridWidget):
            return child
    raise RuntimeError(
        "render_mols2grid's composite widget does not hold a MolGridWidget; "
        "the Box structure in _as_widget() must have changed."
    )


def _parse_trait_dict(raw: object) -> object:
    # The selection/callback_kwargs traits are repr strings with unquoted
    # keys, not JSON, so parse them with ast.literal_eval, as mols2grid itself
    # does
    return ast.literal_eval(str(raw))


def _attach_selection(widget: Widget, emit: Emit) -> Callable[[], None]:
    grid_widget = _grid_widget_of(widget)

    def _on(change: Any) -> None:
        emit(change["new"])

    grid_widget.observe(_on, names=["selection"])
    # A state accessor reads correctly from mount: publish the current value
    # at attach, or selected() is None until the first checkbox toggle (and
    # after every re-render, since the runtime re-attaches)
    emit(grid_widget.selection)
    return lambda: grid_widget.unobserve(_on, names=["selection"])


def _attach_clicked(widget: Widget, emit: Emit) -> Callable[[], None]:
    grid_widget = _grid_widget_of(widget)

    def _on(change: Any) -> None:
        emit(change["new"])

    grid_widget.observe(_on, names=["callback_kwargs"])
    # No seeding: nothing to report until the first click
    return lambda: grid_widget.unobserve(_on, names=["callback_kwargs"])


def _noop_click_callback(data: object) -> None:
    # Enables mols2grid's per-cell click target (and so callback_kwargs
    # posts) when the user asks for clicks but supplies no callback of their
    # own; the clicks are consumed reactively via .clicked() instead
    pass


class render_mols2grid(render_widget_base[Mols2GridValueT, Widget]):
    """
    Reactively render a [mols2grid](https://mols2grid.readthedocs.io) molecule
    grid.

    `@render_mols2grid` is a decorator that creates a **render function** -- a
    function that returns the molecule grid to display and re-runs when the
    reactive values it reads change:

    ```python
    import pandas as pd

    from shinywidgets import render_mols2grid

    df = pd.DataFrame({"SMILES": ["CCO", "c1ccccc1"], "name": ["ethanol", "benzene"]})


    @render_mols2grid
    def grid():
        return df
    ```

    The render function may return either a `mols2grid.MolGrid`, or a
    `pandas.DataFrame` with a SMILES column (``smiles_col``, ``"SMILES"`` by
    default) or an RDKit molecule column (``mol_col``), which is coerced to a
    `MolGrid` (requires ``pip install 'shinywidgets[mols2grid]'``). Don't return
    the object returned by ``mols2grid.display()`` -- it's an IPython HTML
    object, not a grid.

    Extra keyword arguments are forwarded to mols2grid, split the way
    ``mols2grid.display()`` splits them: the rendering options (``subset``,
    ``tooltip``, ``sort_by``, ``n_items_per_page``, ``selection``,
    ``custom_css``, ``transform``, ``callback``, ...) go to the grid's
    rendering, and everything else goes to `MolGrid()` -- its constructor
    options (``size``, ``useSVG``, ``prerender``, ``cache_selection``,
    ``removeHs``, ``use_coords``, ``coordGen``, ``MolDrawOptions``, ``name``,
    ``rename``), or, for any other name, an RDKit draw option
    (``addStereoAnnotation=True``, ``addAtomIndices=True``, ...). The grid is
    always displayed in an iframe (``use_iframe=True``), so its JavaScript and
    styles stay isolated from your app's page.

    Note
    ---
    **Accessing the rendered widget**: the render function gains three
    read-only attributes: `.value`, the value it most recently returned,
    `.widget`, the rendered `ipywidgets.Box` holding the output, and `.grid`,
    the `MolGrid` instance backing it. The `MolGridWidget` that syncs
    selection state is `.grid.widget`.

    **Responding to user interaction**: ``grid.selected()`` gives the
    current molecule selection, and ``grid.clicked()`` the most recently
    clicked molecule's row data (with ``clicks=True``):

    * **Selection (browser -> Python):** ``grid.selected()`` gives the selected
      rows reactively, as a dict, e.g. ``{0: "CCO"}``. Row indices are
      positional against the rows *as rendered*. ``grid.grid.get_selection()``
      returns the selected rows as a DataFrame. (If you read the underlying
      ``grid.grid.widget.selection`` trait directly with `reactive_read()`,
      parse it with `ast.literal_eval` -- it's a repr string, not JSON.)
    * **Clicks (browser -> Python):** with ``clicks=True``, clicking a
      molecule's image (a distinct gesture from the selection checkbox)
      makes its row's data available reactively as ``grid.clicked()`` --
      the displayed columns plus ``mols2grid-id``, the cell's ``img``
      markup, the SMILES column, and any tooltip-only columns -- for
      click-to-inspect panels and drill-downs. The payload can be wide
      (``img`` alone is the full SVG markup), so pick the keys you
      display rather than stringifying the whole dict -- and
      ``clicked()`` raises without ``clicks=True`` or a Python
      ``callback``. ``clicked()`` is `None` until the first click and
      keeps its value across re-renders (the last click still happened,
      though its row data refers to the previous render's grid).
    **Mutating the widget**: ``grid.grid.filter(mask)`` (a boolean
      mask, Series, or list) hides non-matching molecules in the already
      rendered grid, without re-rendering. The mask is positional against the
      rows *as rendered* (mols2grid matches it up by each row's
      ``mols2grid-id``), so pass it in the DataFrame's row order -- a Series
      taken from a filtered or reordered frame hides the wrong molecules. Call
      it in response to user input: a filter issued while the grid is still
      loading is recorded on the widget's ``filter_mask`` trait but not applied
      by mols2grid's frontend (a mols2grid limitation), so a
      grid can't start out filtered: re-issue it once the grid is visible, and
      filter the DataFrame in the render function for a grid that is filtered
      from the start.
    * **Grid name**: mols2grid keys selections in a process-global registry,
      so grids coerced from a DataFrame get a name unique to the session and
      the output (a stable ``"shiny-<session>-<id>"`` slug, where the id is
      the output's *namespaced* id, so two module instances' ``grid`` outputs
      don't collide). Since the generated name is stable across re-renders,
      selections survive them (the renderer passes ``cache_selection=True``
      unless you say otherwise; with an explicit ``name`` it defers to
      mols2grid's default, since an explicit name may be deliberately
      shared across grids). A `MolGrid` you construct keeps its own
      ``name`` -- give it a unique one (a grid still named ``"default"``
      is rejected with an error, since it collides across sessions and
      across multiple grids on a page), and note that a `MolGrid` is
      itself process-global state, so construct it inside the render
      function, not at the top level of the app.
    * **Network access**: the grid's JavaScript (list.js, jQuery, RDKit
      MinimalLib, Bootstrap) loads from CDNs at render time, so the grid needs
      an internet connection (it renders empty, without an error, when the CDNs
      are unreachable). mols2grid hardcodes those URLs inside the iframe's
      document, so they can't be served from the app's own assets; if you need
      an offline or air-gapped deployment, please open an issue.
    * **Sizing**: the grid sizes its own height to fit its contents (mols2grid's
      ``fitIframe``), so it scrolls with the page rather than stretching to a
      filling container; an explicit ``height`` on the output acts as a viewport
      that clips the grid. Grid data is inlined into the iframe document
      (roughly 0.5-1 KB per molecule, depending on how many columns are
      shown), so a grid of tens of thousands of molecules makes each
      render a large server-to-browser message. No websocket limit
      rejects it (Shiny's 16 MiB ``--ws-max-size`` limit applies only to
      browser-to-server messages), so expect a slow first paint, not an
      error. To bound the *grid* rather than
      its container, pass ``iframe_height`` (e.g.
      ``render_mols2grid(iframe_height="400px")``): it sets the iframe element's
      height, which switches off mols2grid's auto-fit so the grid scrolls
      inside the iframe. ``iframe_height`` bounds the iframe, not the output,
      so pair it with ``fill=False`` to actually shrink the output in a
      filling container. (``iframe_width``, ``iframe_allow``, and
      ``iframe_sandbox`` are forwarded to the iframe the same way.)

    Parameters
    ----------
    smiles_col
        The DataFrame column holding SMILES strings. Set to ``None`` when
        using ``mol_col`` instead.
    mol_col
        The DataFrame column holding RDKit molecules (e.g., from
        ``mols2grid.sdf_to_dataframe()``, which produces both). With
        ``smiles_col=None``, a SMILES column named ``"SMILES"`` is generated
        from the molecules (mols2grid itself mis-renders a ``None`` SMILES
        column).
    clicks
        Whether clicking a molecule's image posts its row data for
        `.clicked()` to read. Adds a click target to each cell. Ignored when
        an explicit ``callback`` is passed: a Python callback enables the
        same channel on its own, while a JavaScript callback runs in the
        browser and posts nothing -- so in that combination `.clicked()` is
        unavailable (it raises, pointing here).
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
        ``reactive_read()`` only if ``rate_delay`` is given; in practice
        both are inert for this renderer -- no accessor declares a
        default policy, so ``rate_policy``/``rate_delay`` don't affect
        :meth:`selected` or :meth:`clicked` (each fires at most once per
        gesture), and the policy registers on the rendered `Box`, not
        the inner `MolGridWidget` whose ``selection``/``callback_kwargs``
        traits hold the state, so reads of those aren't rate-limited
        either.
    rate_delay
        The rate-limit window in seconds (default 0.25). ``0`` disables rate
        limiting.
    listen_to
        Accepted for consistency with other renderers, but not needed here:
        this renderer's accessors are always on (:meth:`clicked` needs
        ``clicks=True`` instead). Unknown names raise at decoration time.
    kwargs
        Extra keyword arguments forwarded to mols2grid (split between
        `MolGrid()` and its rendering, as described above). The split is by
        name and by mols2grid's own signatures: a name that the grid's
        rendering accepts (``subset``, ``tooltip``, ``sort_by``, ...) goes to
        the rendering, and any other name goes to `MolGrid()` -- so
        `render_mols2grid(addStereoAnnotation=True)` sets an RDKit draw option,
        the same passthrough ``mols2grid.display()`` provides.

    Examples
    --------
    ```python
    import mols2grid
    from shiny import App, reactive, render, ui
    from shinywidgets import output_widget, render_mols2grid

    mols = mols2grid.sdf_to_dataframe(mols2grid.datafiles.SOLUBILITY_SDF)

    app_ui = ui.page_fluid(
        output_widget("grid"),
        ui.output_text("n_selected"),
    )


    def server(input, output, session):
        @render_mols2grid(subset=["ID"], tooltip=["ID", "SOL"])
        def grid():
            return mols

        @render.text
        def n_selected():
            return f"{len(grid.selected() or {})} molecule(s) selected"


    app = App(app_ui, server)
    ```

    Each accessor can also be read by name -- ``out.read("selected")`` --
    which also accepts the widget's bare synced-trait names.

    See also
    --------
    :func:`~shinywidgets.output_widget`: in Shiny Core, the UI needs this to
    hold the output (Shiny Express displays it where the render function is
    defined).
    """

    _accessor_specs = (
        AccessorSpec(
            name="selected",
            kind="state",
            attach=_attach_selection,
            payload=_parse_trait_dict,
        ),
        AccessorSpec(
            name="clicked",
            kind="state",
            attach=_attach_clicked,
            payload=_parse_trait_dict,
        ),
    )

    def __init__(
        self,
        _fn: Optional[ValueFn[Mols2GridValueT]] = None,
        *,
        smiles_col: Optional[str] = "SMILES",
        mol_col: Optional[str] = None,
        clicks: bool = False,
        width: Optional[str] = None,
        height: Optional[str] = None,
        fill: Optional[bool] = None,
        fillable: Optional[bool] = None,
        rate_policy: Optional[RatePolicy] = None,
        rate_delay: Optional[int] = None,
        listen_to: Optional[Sequence[str]] = None,
        **kwargs: Any,
    ):
        # The click channel only exists when the grid document is rendered
        # with a Python callback (clicks=True injects a no-op one; a
        # JavaScript callback runs in the browser and posts nothing, so
        # clicks=True + a JS callback has no channel either -- _as_widget
        # skips the injection for any explicit callback), so the clicked()
        # accessor exists only then -- must be set before super().__init__()
        # builds the accessors from it
        callback = kwargs.get("callback")
        if not (callable(callback) or (clicks and not callback)):
            self._accessor_specs = tuple(
                s for s in self._accessor_specs if s.name != "clicked"
            )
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
        self.smiles_col = smiles_col
        self.mol_col = mol_col
        self.clicks = clicks
        # The rendering options (subset, tooltip, sort_by, ...) belong to the
        # grid's rendering, while everything else belongs to MolGrid(), whose
        # remaining **kwargs are RDKit draw options -- split them the way
        # mols2grid's own dispatch wrapper does, so that both
        # render_mols2grid(subset=[...]) and
        # render_mols2grid(addStereoAnnotation=True) just work
        render_params = _mols2grid_render_kwargs()
        self.render_kwargs: Dict[str, Any] = {
            key: val for key, val in kwargs.items() if key in render_params
        }
        self.grid_kwargs: Dict[str, Any] = {
            key: val for key, val in kwargs.items() if key not in render_params
        }
        self._grid: Optional[MolGrid] = None
        # Grid names this renderer has already registered a selection-registry
        # cleanup for (see _cleanup_selection_registry)
        self._selection_cleanup_names: set[str] = set()
        # Molecule-per-row fingerprint of the last DataFrame coerced to a grid,
        # so a cached selection is only restored while it refers to the same
        # molecules (see as_grid)
        self._row_fingerprint: Optional[str] = None

    # The session- and namespace-qualified output id, captured when the decorated
    # function is registered (see __call__ and _set_output_metadata). `output_id`
    # alone isn't unique: two module instances in one session can each have an
    # output named "grid"
    _grid_output_id: Optional[str] = None

    def __call__(
        self, _fn: ValueFn[Mols2GridValueT]
    ) -> "render_mols2grid[Mols2GridValueT]":
        super().__call__(_fn)
        self._capture_grid_output_id(self.output_id)
        return self

    def _set_output_metadata(self, *, output_id: str) -> None:
        super()._set_output_metadata(output_id=output_id)
        # The id captured in __call__ is only the function's name: @output(id=...)
        # assigns the final id afterwards, so capture it here too -- otherwise two
        # functions with the same name under different explicit ids would share a
        # grid name, cross-wiring their selections
        self._capture_grid_output_id(output_id)

    def _capture_grid_output_id(self, output_id: str) -> None:
        # A module's server function runs with its SessionProxy in context, so
        # that's where the namespace is known; rendering runs with the root
        # session, so this has to be captured at registration, not in as_grid()
        session = getattr(self, "_session", None) or get_current_session()
        if session is not None and not session.is_stub_session():
            self._grid_output_id = str(session.ns(output_id))

    @property
    def grid(self) -> Optional[MolGrid]:
        """
        The `mols2grid.MolGrid` most recently rendered (read-only). Read it
        reactively like `.value`/`.widget`; use `.grid.widget` (the
        `MolGridWidget`) for `reactive_read()`.
        """
        return self._get_reactive_obj(self._grid)

    @grid.setter
    def grid(self, grid: object):
        raise RuntimeError(
            "The `grid` attribute of a @render_mols2grid function is read only."
        )

    def selected(self) -> Optional[Dict[int, str]]:
        """
        The grid's current molecule selection, as ``{row_index: SMILES}``.

        Call it in a reactive context (a render function, ``@reactive.Calc``,
        or ``@reactive.Effect``) to be invalidated when the selection changes
        in the browser; outside a reactive context, it reads the current value
        without taking a dependency. Row indices are positional against the
        rows *as rendered* -- after the data changes, the same index can refer
        to a different molecule. For the selected rows as a DataFrame, use
        ``.grid.get_selection()``.
        """
        return cast(Optional[Dict[int, str]], self._read_accessor("selected"))

    def clicked(self) -> Optional[Dict[str, Any]]:
        """
        The row data of the molecule image most recently clicked, or `None`
        if no click has happened yet (requires ``clicks=True`` or a Python
        ``callback``).

        Unlike `.selected()` (the checkbox set), a click is retained
        last-click state: it carries the clicked row's data and keeps its
        value across re-renders until the user clicks the new grid. The
        payload holds every displayed column plus ``mols2grid-id``, and
        always also includes ``img`` (the cell's full SVG markup) and the
        SMILES column, even when they aren't displayed, as well as any
        tooltip-only columns. All values are
        strings except ``mols2grid-id`` (an int), and clicking the same
        molecule twice in a row does not re-fire (a mols2grid limitation:
        the trait only changes when the payload does). Raises without
        ``clicks=True`` or a Python ``callback``.
        """
        if "clicked" not in self._accessors.names():
            raise RuntimeError(
                "clicked() needs the grid's click channel, which the document "
                "only renders when asked: add clicks=True (or a Python "
                "callback=) to the @render_mols2grid decorator."
            )
        return cast(Optional[Dict[str, Any]], self._read_accessor("clicked"))

    async def _render(self) -> Jsonifiable | None:
        # Reset before rendering, so `.grid` mirrors `.value`/`.widget` (readers
        # are invalidated by the base render before a new grid is set)
        self._grid = None
        return await super()._render()

    def as_grid(self, value: Mols2GridValueT) -> MolGrid:
        try:
            from mols2grid import MolGrid
        except ImportError:
            raise ImportError(
                "Install the mols2grid package to use render_mols2grid with shinywidgets (pip install 'shinywidgets[mols2grid]')."
            )

        if isinstance(value, MolGrid):
            # A user-supplied MolGrid keeps its own name; mols2grid's default
            # name lives in a process-global selection registry, so it collides
            # across sessions (and across multiple grids on one page).
            # mols2grid 2.2.0 private trait: the 3.0 refactor
            # (https://github.com/cbouy/mols2grid/pull/71) renames `grid_id`
            # to `name`
            if value.widget.grid_id == "default":
                raise ValueError(
                    "This mols2grid.MolGrid uses the default grid name ('default'), "
                    "which mols2grid stores in a process-global selection registry: "
                    "other sessions (and other grids on the same page) using the "
                    "same name would overwrite its selection, and this grid would "
                    "read theirs. Either construct it with a name that is unique "
                    "per session and output (mols2grid.MolGrid(df, name=...)), or "
                    "return the DataFrame instead and pass any constructor options "
                    "to the decorator (e.g. @render_mols2grid(size=(150, 100))) -- "
                    "the decorator gives the grid a collision-free generated name "
                    "unless you override it with an explicit `name`."
                )
            # The base renderer rejects foreign/closed widgets, but only after
            # _as_widget() returns -- and the cleanup registration below is a
            # side effect on the owning session's state, so validate ownership
            # first: a rejected render must not touch another session's registry
            session = get_current_session()
            if session is not None and not session.is_stub_session():
                bad = foreign_or_closed_widget(value.widget, session.root_scope())
                if bad is not None:
                    raise ownership_error(bad)
            # A supplied grid's selection entry lives in the same process-global
            # registry, so prune it at session end too -- unless the grid is
            # process-global itself (deliberately shared across sessions), where
            # the one entry is bounded and still in use
            if not is_process_global(value.widget):
                self._cleanup_selection_registry(value.widget.grid_id)
            return value
        if not is_pandas_dataframe(value):
            raise TypeError(
                "A @render_mols2grid render function should return a "
                f"mols2grid.MolGrid or a pandas.DataFrame, not an object of type "
                f"'{type(value).__name__}'. (Note that mols2grid.display() returns "
                "an IPython HTML object, which can't be rendered; return the "
                "MolGrid or DataFrame instead.)"
            )
        # A name passed to the decorator overrides the default, which is
        # unique per session *and* output: two grids in the same session share
        # the window, so a shared name would cross-wire their selections
        # (mols2grid keys models and lists by name on window)
        # (_grid_output_id/output_id are only set once the renderer decorates a
        # function)
        output_id = self._grid_output_id or getattr(self, "output_id", "grid")
        raw_name = f"{grid_name()}-{output_id}"
        name = _MOLS2GRID_NAME_SLUG.sub("-", raw_name)
        if name != raw_name:
            # Sanitization was lossy: distinct ids can slug to the same name
            # (e.g. café and cafè both become caf-), which would cross-wire
            # their selections, so disambiguate with a stable digest
            digest = hashlib.sha256(raw_name.encode()).hexdigest()[:8]
            name = f"{name}-{digest}"
        grid_kwargs = {"name": name, **self.grid_kwargs}
        if "name" not in self.grid_kwargs:
            # The generated name is stable across re-renders of this output,
            # and mols2grid restores a same-named grid's selection only with
            # cache_selection=True (its default clears it), so selections
            # survive re-renders. Explicit names may be shared across grids,
            # so keep mols2grid's default there.
            grid_kwargs.setdefault("cache_selection", True)
        # An explicit `name` replaces the generated one above, so register the
        # selection-registry cleanup under the effective name -- otherwise the
        # session-end callback would pop the wrong entry (or none), retaining the
        # selection indefinitely
        self._cleanup_selection_registry(grid_kwargs["name"])
        smiles_col = self.smiles_col
        if smiles_col is None:
            if self.mol_col is None:
                raise ValueError(
                    "One of `smiles_col` or `mol_col` must be set for "
                    "@render_mols2grid."
                )
            # mols2grid 2.2.0 creates a column named NaN (which its rendering
            # then chokes on) when smiles_col is None, so name the SMILES it
            # generates from the molecules instead
            smiles_col = "SMILES"
        if grid_kwargs.get("cache_selection"):
            # A cached selection is positional ({0: "CCO"} refers to a row, not
            # a molecule), so restoring it is only sound while the
            # row-to-molecule mapping is unchanged. Fingerprint the columns
            # MolGrid will actually see: it applies a `rename` option in its
            # constructor, so a molecule column that only gets its expected
            # name via rename otherwise isn't found, leaving the fingerprint
            # constant while molecules change
            rename = grid_kwargs.get("rename")
            fp_value = value.rename(columns=rename) if rename else value
            fingerprint = _mols2grid_row_fingerprint(fp_value, smiles_col, self.mol_col)
            if (
                self._row_fingerprint is not None
                and fingerprint != self._row_fingerprint
            ):
                grid_kwargs["cache_selection"] = False
            self._row_fingerprint = fingerprint
        return MolGrid(
            value,
            smiles_col=smiles_col,
            mol_col=self.mol_col,
            **grid_kwargs,
        )

    def _cleanup_selection_registry(self, name: str) -> None:
        """
        Drop this grid's entry from mols2grid's process-global selection registry when
        the session ends.

        mols2grid keys selections in a module-level dict that it never prunes (and its
        entries hold the selected rows), so a long-running server would otherwise keep
        one selection dict per session and grid output, forever. The name is unique to
        this session and output, so no other session can be using the entry.
        """
        if name in self._selection_cleanup_names:
            return
        self._selection_cleanup_names.add(name)
        session = get_current_session()
        if session is None or session.is_stub_session():
            return
        # Private module path in mols2grid 2.2.0: the registry survives the 3.0
        # refactor (https://github.com/cbouy/mols2grid/pull/71), where
        # `register._init_grid` becomes `register.add_grid`
        from mols2grid.select import register

        session.on_ended(partial(register.SELECTIONS.pop, name, None))

    def _as_widget(self, value: Mols2GridValueT) -> Widget:
        grid = self.as_grid(value)
        self._grid = grid

        render_kwargs = dict(self.render_kwargs)
        if self.clicks and not render_kwargs.get("callback"):
            # mols2grid only renders the per-cell click target (and so only
            # posts callback_kwargs) when a Python callback is set; supply a
            # no-op so .clicked() has a channel without an imperative
            # callback. Any explicit callback is preserved: a Python one
            # already enables the same channel, and a JavaScript one (a raw
            # JS string, or a _JSCallback from mols2grid.callbacks) is
            # non-callable, so a `callable()` guard would clobber it
            render_kwargs["callback"] = _noop_click_callback
        if not render_kwargs.pop("use_iframe", True):
            warnings.warn(
                "@render_mols2grid always renders the grid in an iframe "
                "(use_iframe=True), so the `use_iframe` argument is ignored.",
                stacklevel=3,
            )

        # MolGridWidget's own frontend is a 0x0 element that only bridges
        # selection/filter state; the grid itself is a separate HTML document.
        # mols2grid's marimo integration displays the two stacked, and an
        # ipywidgets Box does the same here. display() (rather than render())
        # escapes the document for the iframe's srcdoc attribute.
        # mols2grid 2.2.0 internals: https://github.com/cbouy/mols2grid/pull/71
        # ignores `use_iframe` and makes the widget render the grid itself, so
        # render `grid.widget` directly instead of this stacking then.
        if callable(render_kwargs.get("callback")):
            _unobserve_mols2grid_callbacks(grid.widget)
        # mols2grid 2.2.0 private attr: display() renders checkbox state from
        # the constructor-time _cached_selection, but a supplied grid may have
        # been displayed before, with a newer selection on its widget -- sync
        # it, or the re-rendered document shows stale checkboxes while the
        # widget trait says otherwise (parsed like mols2grid's own handler)
        grid._cached_selection = ast.literal_eval(grid.widget.selection)
        iframe = grid.display(use_iframe=True, **render_kwargs)
        # The inner width hint is load-bearing: ipywidgets renders HTML as an
        # inline-flex container, so without it the iframe collapses to its
        # 300px replaced-element default instead of filling the output
        html = HTML(str(iframe.data), layout=Layout(width="100%"))
        return Box(
            [grid.widget, html],
            layout=Layout(width="100%", height="auto"),
        )


# What MolGrid's rendering accepts, per mols2grid 2.2.0 (the fallback for
# _mols2grid_render_kwargs() when mols2grid isn't importable yet, e.g. because
# the app is being rendered before the extra is installed)
_MOLS2GRID_RENDER_KWARGS_FALLBACK = frozenset(
    {
        "template",
        "subset",
        "tooltip",
        "tooltip_fmt",
        "tooltip_placement",
        "transform",
        "sort_by",
        "use_iframe",
        "truncate",
        "n_items_per_page",
        "selection",
        "substruct_highlight",
        "single_highlight",
        "border",
        "gap",
        "pad",
        "fontsize",
        "fontfamily",
        "textalign",
        "background_color",
        "hover_color",
        "custom_css",
        "style",
        "custom_header",
        "callback",
        "iframe_width",
        "iframe_height",
        "iframe_allow",
        "iframe_sandbox",
    }
)


@lru_cache(maxsize=1)
def _mols2grid_render_kwargs() -> frozenset[str]:
    """
    The kwargs that belong to a `MolGrid`'s *rendering*, rather than to `MolGrid()`
    itself.

    Derived from mols2grid's own signatures (rather than a hardcoded list, which a
    mols2grid upgrade would silently invalidate) so that everything else can be handed
    to `MolGrid()`, which is where its constructor options -- and, via its remaining
    ``**kwargs``, its RDKit draw options -- belong.
    """
    try:
        from mols2grid.molgrid import MolGrid
    except ImportError:
        return _MOLS2GRID_RENDER_KWARGS_FALLBACK

    # display() pops its own iframe options before forwarding to render(), which pops
    # `template` before forwarding to the matching to_<template>() method
    names: set[str] = {"template"}
    for member in ("display", "render", "to_interactive", "to_static"):
        fn = getattr(MolGrid, member, None)
        if fn is not None:
            names.update(set(inspect.signature(fn).parameters) - {"self", "kwargs"})
    return frozenset(names)


_MOLS2GRID_NAME_SLUG = re.compile(r"[^0-9a-zA-Z_-]+")


def _mols2grid_row_fingerprint(
    df: "pd.DataFrame", smiles_col: str, mol_col: Optional[str]
) -> str:
    """
    A digest of the molecule identity of each row of `df`, in row order.

    mols2grid selections are positional (``{0: "CCO"}`` refers to a row, not a
    molecule), so a cached selection stays valid only while the
    row-to-molecule mapping does.
    """
    if smiles_col in df.columns:
        col = df[smiles_col]
    elif mol_col is not None and mol_col in df.columns:
        # smiles_col=None: mols2grid generates the SMILES from the molecules,
        # so the molecules are the identity
        from rdkit import Chem

        # Missing molecules (None/NaN/pd.NA -- mols2grid drops them before
        # drawing) all fingerprint the same; only actual mols get hashed
        col = df[mol_col].map(
            lambda m: Chem.MolToSmiles(m) if isinstance(m, Chem.Mol) else ""
        )
    else:
        # Nothing to fingerprint (mols2grid will raise on the missing column);
        # an empty digest at least stays stable per renderer
        return ""
    # SMILES don't contain null bytes, so the joined values are unambiguous
    return hashlib.sha256("\x00".join(map(str, col)).encode()).hexdigest()


def _unobserve_mols2grid_callbacks(widget: Widget) -> None:
    """
    Remove the callback observers mols2grid's display() installed on `widget`.

    display() observes ``callback_kwargs`` with a fresh
    ``partial(callback_handler, callback)`` every time and never unobserves,
    so re-displaying a supplied grid would invoke the callback once per past
    display. Remove only those partials -- not application observers of the
    same trait (``unobserve_all()`` would also drop ``widget.observe()``
    subscriptions the app added itself).
    """
    # unobserve() needs the exact partial object, so read traitlets' notifier
    # registry (private, but stable across traitlets 5). mols2grid 2.2.0
    # private function: callback_handler is what to_interactive() partials in
    from mols2grid.utils import callback_handler

    notifiers = widget._trait_notifiers.get("callback_kwargs", {})  # pyright: ignore[reportPrivateUsage]
    for handlers in notifiers.values():
        for handler in list(handlers):
            if isinstance(handler, partial) and handler.func is callback_handler:
                widget.unobserve(handler, names=["callback_kwargs"])


def grid_name() -> str:
    """
    A stable, session-unique mols2grid grid name.

    mols2grid keys selections by a process-global registry, so two sessions
    using the default name (``"default"``) clobber each other's selection.
    Keying on the Shiny session keeps sessions isolated while staying stable
    across re-renders, so that registry doesn't grow without bound.
    """
    session = get_current_session()
    raw = "shiny" if session is None else f"shiny-{session.id}"
    return _MOLS2GRID_NAME_SLUG.sub("-", raw).strip("-")
