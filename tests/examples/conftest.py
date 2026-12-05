from __future__ import annotations

import os
from dataclasses import dataclass

import pytest
from shiny.run import ShinyAppProc

# Same private helper shiny's own pytest plugin (create_app_fixture) uses; it
# handles port search, readiness waiting, and subprocess teardown.
from shiny.run._run import shiny_app_gen
from tests.examples.discovery import Example, discover_examples


@dataclass(frozen=True)
class RunningExample:
    proc: ShinyAppProc
    example: Example


# Overlay runs (make test-examples-reactable/-leafmap/-vizarr) set this so
# their examples' manifest skips don't apply; the shared run honors them.
_INCLUDE_SKIPPED = os.environ.get("SHINYWIDGETS_EXAMPLES_INCLUDE_SKIPPED") == "1"


def _params() -> list:
    params = []
    for example in discover_examples():
        marks = (
            [pytest.mark.skip(reason=example.override.skip)]
            if example.override.skip and not _INCLUDE_SKIPPED
            else []
        )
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
