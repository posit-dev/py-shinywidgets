from __future__ import annotations

import importlib.metadata
import os
from dataclasses import dataclass

import pytest
from packaging.version import Version
from shiny.run import ShinyAppProc

# Same private helper shiny's own pytest plugin (create_app_fixture) uses; it
# handles port search, readiness waiting, and subprocess teardown.
from shiny.run._run import shiny_app_gen
from tests.examples.discovery import Example, discover_examples


@dataclass(frozen=True)
class RunningExample:
    proc: ShinyAppProc
    example: Example


# Examples whose package can't join the shared test group carry
# `overlay: <name>` in the manifest and are skipped unless the matching
# overlay run names it here (see the test-examples-* Makefile targets).
_OVERLAY_ENV = "SHINYWIDGETS_EXAMPLES_OVERLAY"

# anywidget <0.11.1 rejects a model's init after a hard-coded 2s and then
# drops all subsequent state updates (manzt/anywidget#1030, fixed by
# manzt/anywidget#1032). lonboard's and keplergl's multi-MB inline _esm trip
# that budget under CI-grade CPU contention, intermittently failing widget
# init. Mirrors ANYWIDGET_INIT_XFAIL in tests/playwright/conftest.py:
# non-strict, and lifts itself once anywidget 0.11.1+ is installed.
_BIG_ESM_PACKAGES = ("lonboard", "keplergl")
_ANYWIDGET_INIT_XFAIL = pytest.mark.xfail(
    Version(importlib.metadata.version("anywidget")) < Version("0.11.1"),
    reason="anywidget <0.11.1 can fail widget init under CPU contention (manzt/anywidget#1032)",
    strict=False,
)


def _params() -> list:
    params = []
    for example in discover_examples():
        override = example.override
        skip_reason = override.skip
        if skip_reason is None and override.overlay is not None:
            if override.overlay != os.environ.get(_OVERLAY_ENV):
                skip_reason = f"needs the {override.overlay} dependency overlay"
        marks = [pytest.mark.skip(reason=skip_reason)] if skip_reason else []
        if any(pkg in example.rel for pkg in _BIG_ESM_PACKAGES):
            marks.append(_ANYWIDGET_INIT_XFAIL)
        params.append(pytest.param(example, id=example.rel, marks=marks))
    return params


@pytest.fixture(params=_params())
def running_example(request):
    example: Example = request.param
    gen = shiny_app_gen(
        example.path,
        cwd=str(example.path.parent),
        timeout_secs=30,
        env={"SHINY_TESTMODE": "1"},
    )
    proc = next(gen)
    try:
        yield RunningExample(proc=proc, example=example)
    finally:
        proc.close()
