from __future__ import annotations

from playwright.sync_api import Page, expect
from tests.examples.conftest import RunningExample
from tests.playwright.conftest import assert_no_unexpected_errors, collect_errors

# Generous first-paint budget: CI runners under xdist contention are slow, and
# some widgets pull large JS bundles on first load.
WIDGET_TIMEOUT_MS = 30_000


def test_example_boots_and_renders(page: Page, running_example: RunningExample) -> None:
    override = running_example.example.override
    errors, failed_requests = collect_errors(page)
    page.goto(running_example.proc.url)

    if not override.no_widget:
        expect(page.locator(".lm-Widget").first).to_be_visible(
            timeout=WIDGET_TIMEOUT_MS
        )

    assert_no_unexpected_errors(
        errors,
        failed_requests,
        allowed_404s=override.allowed_404s,
        allowed_errors=override.allowed_errors,
    )
