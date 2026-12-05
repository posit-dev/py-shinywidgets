from __future__ import annotations

from playwright.sync_api import Page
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


def test_example_boots_and_renders(page: Page, running_example: RunningExample) -> None:
    override = running_example.example.override
    errors, failed_requests = collect_errors(page)
    page.goto(running_example.proc.url)

    if not override.no_widget:
        page.wait_for_function(VIEW_ATTACHED_JS, timeout=WIDGET_TIMEOUT_MS)

    assert_no_unexpected_errors(
        errors,
        failed_requests,
        allowed_404s=override.allowed_404s,
        allowed_errors=override.allowed_errors,
    )
