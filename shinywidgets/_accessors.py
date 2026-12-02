from __future__ import annotations

import asyncio
import weakref
from dataclasses import dataclass
from typing import (
    Any,
    Callable,
    Dict,
    FrozenSet,
    List,
    Literal,
    Optional,
    Sequence,
    Tuple,
)

from shiny import Session, reactive, req
from shiny.reactive._core import (
    get_current_context,  # pyright: ignore[reportPrivateImportUsage]
)
from shiny.session import get_current_session

from ._config import native_events_enabled

RatePolicy = Literal["debounce", "throttle"]

# (delay in seconds, fn) -> cancel
Schedule = Callable[[float, Callable[[], None]], Callable[[], None]]

Emit = Callable[[object], None]

# (widget, emit) -> detach. The widget is typed Any so that each attach can
# annotate the concrete widget class it expects (Callable params are
# contravariant, so `Callable[[Widget, ...], ...]` would reject those).
Attach = Callable[[Any, Emit], Callable[[], None]]


def identity(x: object) -> object:
    return x


def never_ready_check(raw: object) -> bool:
    return False


@dataclass(frozen=True)
class AccessorSpec:
    """
    Declares one accessor on a renderer.

    Parameters
    ----------
    name
        The renderer method's name.
    kind
        "state" retains the last reported value (it is never reset on
        re-render) -- the user-facing norm. "event" resets to `None` on
        re-render; it is internal plumbing for triggers that must not
        carry state across renders (bokeh's `source_data`), not a
        user-facing kind. Every accessor attaches at render: a handler
        registered later could miss interactions that happen first.
    attach
        Registers the library hook on a freshly rendered widget, calling `emit`
        with each raw value, and returns a function that removes the hook.
    payload
        Builds the user-facing value from a raw one; runs lazily, once per
        published raw value.
    priority
        "input" ignores a raw value equal to the previous one; "event"
        re-publishes it (so repeated identical clicks each fire).
    rate_policy, rate_delay
        Default rate limit (`rate_delay` in seconds), overridable by the
        renderer's kwargs.
    not_ready
        True for raw values that mean "the widget hasn't reported yet"; reads
        then cancel (`req(False)`) instead of returning a value.
    opt_in
        Opt-in accessors only attach (and only read) when the renderer is
        created with `listen_to=[name, ...]`; use for accessors whose payloads
        are unbounded or stream continuously, so default apps don't pay for
        events they never read.
    muted_trait
        The widget's own synced trait this accessor reads, which the
        renderer mutes (stops the browser syncing to Python) unless the
        accessor is listened to -- the trait's traffic is the accessor's
        payload, so nothing else should pay for it. `None` (the default)
        for accessors backed by shinywidgets' own bridges, which are
        unaffected by muting.
    aliases
        Other `listen_to` names that enable this same accessor -- e.g.
        plotly's `selected_rows()` reads the `selected` accessor, so
        `SELECTED`'s spec sets `aliases=("selected_rows",)`, letting
        `listen_to=["selected_rows"]` turn it on too. Both spellings stay
        valid, and passing both has no extra effect.
    """

    name: str
    kind: Literal["state", "event"]
    attach: Attach
    payload: Callable[[Any], object] = identity
    priority: Literal["input", "event"] = "input"
    rate_policy: Optional[RatePolicy] = None
    rate_delay: float = 0.25
    not_ready: Callable[[Any], bool] = never_ready_check
    opt_in: bool = False
    muted_trait: Optional[str] = None
    aliases: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.name == "value":
            raise ValueError(
                "An accessor can't be named `value`: renderers already use it for the rendered object."
            )
        if self.name.startswith("_"):
            raise ValueError(
                f"Accessor name {self.name!r} can't start with an underscore."
            )


def resolve_aliases(
    listen_to: Sequence[str], specs: Sequence[AccessorSpec]
) -> FrozenSet[str]:
    """
    Maps each `listen_to` name to its accessor's canonical name, resolving
    `AccessorSpec.aliases` (e.g. "selected_rows" -> "selected"). A name that
    matches neither a canonical name nor an alias passes through unchanged,
    for the caller to validate (or, for dynamic accessors, to resolve later).
    """
    alias_to_name = {alias: spec.name for spec in specs for alias in spec.aliases}
    return frozenset(alias_to_name.get(name, name) for name in listen_to)


def known_names(specs: Sequence[AccessorSpec]) -> List[str]:
    """Canonical accessor names and their aliases, for `listen_to` error messages."""
    names = {spec.name for spec in specs}
    names.update(alias for spec in specs for alias in spec.aliases)
    return sorted(names)


# (accessor name) -> spec, for accessors named at read time (e.g.,
# render_panel's `param(name)`); returns None when the name isn't supported
DynamicSpecs = Callable[[str], Optional[AccessorSpec]]


def register_rate_policy(
    widget: object, policy: Optional[RatePolicy], delay: Optional[float]
) -> None:
    """
    Rate-limit `reactive_read()` on `widget`, as the renderer that rendered it
    asked (`policy=None` removes the limit).
    """
    key = id(widget)
    delay = 0.25 if delay is None else delay
    current = RATE_POLICIES.get(key)
    if policy is None:
        RATE_POLICIES.pop(key, None)
    elif current is None or (current.policy, current.delay) != (policy, delay):
        if current is None:
            # Keyed by id, since widgets may be unhashable (plotly's
            # FigureWidget defines __eq__ without __hash__)
            weakref.finalize(widget, RATE_POLICIES.pop, key, None)
        RATE_POLICIES[key] = WidgetRate(policy, delay)


def rate_policy_for(widget: object) -> Optional[WidgetRate]:
    return RATE_POLICIES.get(id(widget))


class WidgetRate:
    """
    One widget's rate limit for `reactive_read()`, shared by every reader so
    that a throttle window outlives the reactive re-runs it causes.

    A shared widget's readers span sessions, so its timers belong to none of
    them (a session's queued work is dropped when it ends, which would leave a
    window open for good); each delayed invalidation goes through its reader's
    own session instead.
    """

    def __init__(self, policy: RatePolicy, delay: float) -> None:
        self.policy: RatePolicy = policy
        self.delay = delay
        self._pending: Dict[int, Tuple[Callable[[], None], Optional[Session]]] = {}
        self._calling = False
        self._limiter = RateLimiter(
            self._fire, policy=policy, delay=delay, schedule=timer_schedule
        )

    def invalidate(
        self, key: int, fn: Callable[[], None], session: Optional[Session]
    ) -> None:
        """Run `fn` (invalidating a reader in `session`) as the rate allows."""
        self._pending[key] = (fn, session)
        self._calling = True
        try:
            self._limiter.call()
        finally:
            self._calling = False

    def discard(self, key: int) -> None:
        self._pending.pop(key, None)

    def _fire(self) -> None:
        pending = list(self._pending.values())
        self._pending.clear()
        for fn, session in pending:
            if self._calling or session is None or session.is_stub_session():
                fn()  # the leading edge, inside the cycle that changed the trait
            else:
                session.root_scope().run_once_when_idle(fn)


RATE_POLICIES: Dict[int, WidgetRate] = {}


@dataclass
class Box:
    """
    Wraps each published raw value. `reactive.Value.set()` ignores a value
    identical to the current one, and event-priority accessors must re-fire
    on identical raws, so every publish stores a fresh box.
    """

    raw: object


class Accessors:
    """
    The runtime behind one renderer's accessors: one `reactive.Value` per
    accessor, attached to each newly rendered widget.

    `dynamic_specs` builds a spec the first time an undeclared accessor name
    is read (for accessors whose names aren't known ahead of time, like
    `render_panel`'s `param(name)`); the resulting slot then behaves exactly
    like a declared one. It returns None for names it doesn't support, and
    the spec it returns must keep the requested name.
    """

    def __init__(
        self,
        specs: Sequence[AccessorSpec],
        *,
        dynamic_specs: Optional[DynamicSpecs] = None,
        rate_policy: Optional[RatePolicy] = None,
        rate_delay: Optional[float] = None,
        schedule: Optional[Schedule] = None,
        listen_to: Optional[Sequence[str]] = None,
    ) -> None:
        self._widget: object = None
        # Bumped on each render, so emits from an old widget's handlers are
        # dropped even if its detach failed to remove them.
        self._generation = 0
        self._dynamic_specs = dynamic_specs
        self._slots: Dict[str, Slot] = {}
        self.values: Dict[str, reactive.Value[Box]] = {}
        # Declared (not inferred) so `self._rate_policy or policy` in
        # _add_slot keeps the Literal type instead of widening to str
        self._rate_policy: Optional[RatePolicy] = rate_policy
        self._rate_delay = rate_delay
        self._schedule = schedule
        self._listen_to = resolve_aliases(listen_to or (), specs)
        for spec in specs:
            self._add_slot(spec)
        # Dynamic specs (render_panel's param()) are named at read time, so
        # their names can't be validated here
        if dynamic_specs is None:
            unknown = self._listen_to.difference(self._slots)
            if unknown:
                raise ValueError(
                    f"listen_to names unknown accessor(s) {sorted(unknown)}; "
                    f"this renderer's accessors are {known_names(specs)}."
                )

    def _add_slot(self, spec: AccessorSpec) -> Slot:
        slot = Slot(spec)
        policy = spec.rate_policy
        if policy is not None:
            slot.limiter = RateLimiter(
                lambda slot=slot: self._publish(slot),
                policy=self._rate_policy or policy,
                delay=spec.rate_delay if self._rate_delay is None else self._rate_delay,
                schedule=self._schedule,
            )
        self._slots[spec.name] = slot
        self.values[spec.name] = reactive.Value(Box(None))
        return slot

    def names(self) -> Tuple[str, ...]:
        return tuple(self._slots)

    def _listened(self, slot: "Slot") -> bool:
        if not slot.spec.opt_in or slot.spec.name in self._listen_to:
            return True
        # With native events on app-wide, a native-trait-backed accessor's
        # payload flows anyway, so gating its read would be a double-gate
        return slot.spec.muted_trait is not None and native_events_enabled()

    def on_render(self, widget: object) -> None:
        self._generation += 1
        self._widget = widget
        for slot in self._slots.values():
            slot.release()
            if slot.spec.kind == "event":
                self._reset(slot)
            else:
                # Drop a value the limiter was holding: the new widget reports
                # its own state, which must not be deduped against it.
                slot.latest = self._published(slot)
            if widget is not None and self._listened(slot):
                try:
                    self._attach(slot)
                except Exception:
                    # e.g. a layout this accessor doesn't support: render it
                    # anyway, and let the next read retry the attach and raise.
                    # Re-publish so existing readers make that read, rather
                    # than keep the previous widget's value.
                    self._publish(slot)

    def read(
        self, name: str, *, raw: bool = False, call: Optional[str] = None
    ) -> object:
        slot = self._slots.get(name)
        if slot is None:
            slot = self._resolve_dynamic(name)
        if not self._listened(slot):
            # `call`, when given, is the method the user actually wrote (e.g.
            # plotly's `selected_rows()` reading the `selected` accessor) and
            # is itself a valid listen_to name (typically a registered
            # alias), so both the displayed method and the suggestion come
            # from it: write what you read.
            called = call or name
            raise RuntimeError(
                f"`{called}()` requires opting in: pass "
                f'`listen_to=["{called}"]` to the renderer. Its payload can grow '
                "without bound or stream continuously, so it's off unless declared."
            )
        if self._widget is not None and slot.detach is None:
            # Attach before taking the dependency, so a value the attach
            # emits right away doesn't invalidate this reader.
            self._attach(slot)
        value = self.values[name]
        if has_current_context():
            box = value.get()
        else:
            with reactive.isolate():
                box = value.get()
        if self._widget is None or slot.spec.not_ready(box.raw):
            req(False)
        if box.raw is None or raw:
            return box.raw
        if slot.memo_box is not box:
            slot.memo = slot.spec.payload(box.raw)
            slot.memo_box = box
        return slot.memo

    def _resolve_dynamic(self, name: str) -> Slot:
        spec = self._dynamic_specs(name) if self._dynamic_specs is not None else None
        if spec is None:
            raise KeyError(name)
        return self._add_slot(spec)

    def close(self) -> None:
        self._generation += 1
        self._widget = None
        for slot in self._slots.values():
            slot.release()

    def _attach(self, slot: Slot) -> None:
        generation = self._generation

        def emit(raw: object) -> None:
            if generation != self._generation:
                return
            if slot.spec.priority == "input" and payloads_equal(raw, slot.latest):
                return
            slot.latest = raw
            # A value reported while attaching is the widget's current state,
            # not part of a stream, so it shouldn't wait out a debounce.
            if slot.limiter is None or attaching:
                self._publish(slot)
            else:
                slot.limiter.call()

        attaching = True
        try:
            slot.detach = slot.spec.attach(self._widget, emit)
        finally:
            attaching = False

    def _publish(self, slot: Slot) -> None:
        self.values[slot.spec.name].set(Box(slot.latest))

    def _reset(self, slot: Slot) -> None:
        slot.latest = None
        if self._published(slot) is not None:
            self.values[slot.spec.name].set(Box(None))

    def _published(self, slot: Slot) -> object:
        with reactive.isolate():
            return self.values[slot.spec.name].get().raw


class Slot:
    """Per-accessor bookkeeping for `Accessors`."""

    def __init__(self, spec: AccessorSpec) -> None:
        self.spec = spec
        self.limiter: Optional[RateLimiter] = None
        self.detach: Optional[Callable[[], None]] = None
        # The last raw value emitted (published, or waiting on the limiter).
        self.latest: object = None
        self.memo_box: Optional[Box] = None
        self.memo: object = None

    def release(self) -> None:
        if self.detach is not None:
            detach, self.detach = self.detach, None
            detach()
        if self.limiter is not None:
            self.limiter.cancel()


class RateLimiter:
    """
    Runs `fn` on `call()`, immediately or rate-limited. Debounce is
    trailing-only; throttle runs on the leading edge and once more when the
    window closes if calls arrived inside it.
    """

    def __init__(
        self,
        fn: Callable[[], None],
        *,
        policy: Optional[RatePolicy],
        delay: float,
        schedule: Optional[Schedule] = None,
    ) -> None:
        self._fn = fn
        self._policy = policy if delay > 0 else None
        self._delay = delay
        self._schedule = schedule or loop_schedule
        self._cancel_timer: Optional[Callable[[], None]] = None
        self._pending = False

    def call(self) -> None:
        if self._policy is None:
            self._fn()
        elif self._policy == "debounce":
            self.cancel()
            self._cancel_timer = self._schedule(self._delay, self._debounce_fire)
        elif self._cancel_timer is None:
            self._fn()
            self._open_window()
        else:
            self._pending = True

    def cancel(self) -> None:
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
        self._pending = False

    def _debounce_fire(self) -> None:
        self._cancel_timer = None
        self._fn()

    def _open_window(self) -> None:
        self._cancel_timer = self._schedule(self._delay, self._close_window)

    def _close_window(self) -> None:
        self._cancel_timer = None
        if self._pending:
            self._pending = False
            self._fn()
            self._open_window()


def timer_schedule(delay: float, fn: Callable[[], None]) -> Callable[[], None]:
    handle = asyncio.get_running_loop().call_later(delay, fn)
    return handle.cancel


def loop_schedule(delay: float, fn: Callable[[], None]) -> Callable[[], None]:
    cancelled = False

    def run() -> None:
        if not cancelled:
            fn()

    session = get_current_session()
    if session is not None and not session.is_stub_session():
        # A timer fires outside the session's cycle, where py-shiny only lets
        # reactive state change at the start of the next one.
        root = session.root_scope()
        handle = asyncio.get_running_loop().call_later(
            delay, lambda: root.run_once_when_idle(run)
        )
    else:
        handle = asyncio.get_running_loop().call_later(delay, run)

    def cancel() -> None:
        nonlocal cancelled
        cancelled = True
        handle.cancel()

    return cancel


def _numpy() -> Any:
    # numpy is optional, so import it lazily (and only once); returns the
    # module, or None when it isn't installed
    global _NUMPY
    if _NUMPY is _UNTRIED:
        try:
            import numpy as np
        except ImportError:
            _NUMPY = None
        else:
            _NUMPY = np
    return _NUMPY


_UNTRIED = object()
_NUMPY: Any = _UNTRIED


def payloads_equal(a: object, b: object) -> bool:
    if a is b:
        return True
    # Arrays compare elementwise, and bool() of the result warns (numpy < 2,
    # where equal empties would then republish) or raises, so compare them
    # with np.array_equal before the generic equality below.
    np = _numpy()
    if np is not None and isinstance(a, np.ndarray) and isinstance(b, np.ndarray):
        return bool(np.array_equal(a, b))
    try:
        return bool(a == b)
    except (ValueError, TypeError):
        # Other array-likes (pandas) compare elementwise, and their truth
        # value is ambiguous.
        return False


def has_current_context() -> bool:
    try:
        get_current_context()
        return True
    except RuntimeError:
        return False
