from __future__ import annotations

from playwright.sync_api import Page, expect
from tests.examples.conftest import RunningExample
from tests.playwright.conftest import assert_no_unexpected_errors, collect_errors

# Generous first-paint budget: CI runners under xdist contention are slow, and
# some widgets pull large JS bundles on first load.
WIDGET_TIMEOUT_MS = 30_000

# "A widget rendered" = the output binding attached a view. `.lm-Widget` is
# NOT universal: only lumino-based views carry it, so raw-DOM views (pythreejs,
# drawdata, ...) would never match. The output div always exists in the static
# UI; a child element appears only once a view's `el` is attached. ANY output
# counts: one output can legitimately stay empty while a sibling renders
# (e.g. an itables table gated on a remote fetch next to a map that isn't).
VIEW_ATTACHED_JS = """() =>
  Array.from(document.querySelectorAll('.shiny-ipywidget-output'))
    .some((el) => el.childElementCount > 0)"""

# anywidget logs this when a widget's ESM takes over 2s (hard-coded) to load,
# e.g. altair's JupyterChart fetching vega-embed from esm.sh on a slow CDN
# response. The view still renders once the ESM arrives, and a genuinely
# broken ESM logs its own error, so this message alone is CDN latency noise.
# manzt/anywidget#1032 removes the timeout; drop this once a release ships it
# (it's not in 0.11.0).
ALLOWED_ERRORS = ("[anywidget] Failed to initialize model.",)


def test_example_boots_and_renders(page: Page, running_example: RunningExample) -> None:
    override = running_example.example.override
    errors, failed_requests = collect_errors(page)

    # collect_errors only sees HTTP responses; transport-level failures
    # (DNS, connection refused) produce none. ERR_ABORTED is excluded: it
    # fires for ordinary cancelled requests (e.g. navigated-away prefetches).
    transport_failures: list[str] = []
    page.on(
        "requestfailed",
        lambda req: (
            transport_failures.append(req.url)
            if "ERR_ABORTED" not in (req.failure or "")
            else None
        ),
    )

    page.goto(running_example.proc.url)

    if override.wait_selector is not None:
        expect(page.locator(override.wait_selector).first).to_be_visible(
            timeout=WIDGET_TIMEOUT_MS
        )
    elif not override.no_widget:
        page.wait_for_function(VIEW_ATTACHED_JS, timeout=WIDGET_TIMEOUT_MS)

    # Widget init errors and failed requests can land just after the view
    # attaches (or, for no_widget apps, after first paint)
    page.wait_for_timeout(1000)

    # A Python render error surfaces as a .shiny-output-error div, not a
    # console error, and a working sibling widget would let it pass otherwise
    if not override.allow_output_error:
        expect(page.locator(".shiny-output-error")).to_have_count(0)

    assert_no_unexpected_errors(
        errors,
        failed_requests,
        allowed_404s=override.allowed_404s,
        allowed_errors=ALLOWED_ERRORS + override.allowed_errors,
    )

    unexpected_transport = [
        url
        for url in transport_failures
        if not any(allowed in url for allowed in override.allowed_404s)
    ]
    assert not unexpected_transport, (
        f"transport-level request failures: {unexpected_transport}"
    )
