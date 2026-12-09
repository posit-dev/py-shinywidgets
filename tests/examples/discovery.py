"""Discovery of runnable website example apps for the smoke-test suite.

Shared by the browser suite (`tests/examples/`) and the manifest guardrail
(`tests/unit/test_examples_manifest.py`). A file under an examples/ dir is a
runnable Shiny app when it builds one inline (Express) or constructs one
explicitly (core); everything else must carry a `not_app` manifest entry.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_GLOBS = (
    "website/widgets/*/examples/**/*.py",
    "website/guide/*/examples/**/*.py",
)
MANIFEST_PATH = Path(__file__).parent / "manifest.yml"

APP_MARKERS = ("from shiny.express", "App(")

# Widget packages whose _esm can take longer than anywidget's 2s init budget
# to load: lonboard's and keplergl's are multi-MB inline bundles, and altair's
# imports vega-embed from esm.sh. tests/examples applies a version-conditioned
# xfail to examples rendering them (see _ANYWIDGET_INIT_XFAIL there).
SLOW_ESM_PACKAGES = ("lonboard", "keplergl", "altair")

_PACKAGES_RE = "|".join(SLOW_ESM_PACKAGES)
_SLOW_ESM_USAGE_RE = re.compile(
    rf"(?:from|import)\s+(?:{_PACKAGES_RE})\b|\brender_(?:{_PACKAGES_RE})\b"
)


def uses_slow_esm_package(example: Example) -> bool:
    # Path alone misses examples that render these packages without naming
    # them (e.g. lifetimes/08_*.py renders lonboard), so scan the source
    # for imports/renderer usage too.
    if any(pkg in example.rel for pkg in SLOW_ESM_PACKAGES):
        return True
    return bool(_SLOW_ESM_USAGE_RE.search(example.path.read_text(encoding="utf-8")))


_OVERRIDE_KEYS = {
    "not_app",
    "skip",
    "no_widget",
    "allowed_errors",
    "allowed_404s",
    "wait_selector",
    "allow_output_error",
    "overlay",
}


@dataclass(frozen=True)
class Override:
    # not_app: why this file isn't a runnable app (helper module, script).
    # skip: why this app can't run in CI. no_widget: app renders no .lm-Widget.
    not_app: str | None = None
    skip: str | None = None
    no_widget: bool = False
    allowed_errors: tuple[str, ...] = ()
    allowed_404s: tuple[str, ...] = ()
    # wait_selector: wait for this CSS selector instead of a widget view
    # (widget-less apps). allow_output_error: the app intentionally renders a
    # .shiny-output-error (e.g. the render_pydeck deprecation demo)
    wait_selector: str | None = None
    allow_output_error: bool = False
    # overlay: name of the dependency overlay this example needs (e.g.
    # "reactable"); skipped in the shared run, run by the matching
    # SHINYWIDGETS_EXAMPLES_OVERLAY overlay run
    overlay: str | None = None


@dataclass(frozen=True)
class Example:
    path: Path  # absolute
    rel: str  # repo-relative POSIX path (manifest key and test id)
    override: Override


def is_app_source(path: Path) -> bool:
    src = path.read_text(encoding="utf-8")
    return any(marker in src for marker in APP_MARKERS)


def example_files(root: Path = REPO_ROOT) -> list[str]:
    files: list[str] = []
    for pattern in EXAMPLE_GLOBS:
        files.extend(p.relative_to(root).as_posix() for p in sorted(root.glob(pattern)))
    return sorted(files)


def load_manifest(path: Path = MANIFEST_PATH) -> dict[str, Override]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    overrides: dict[str, Override] = {}
    for rel, entry in raw.items():
        unknown = set(entry) - _OVERRIDE_KEYS
        if unknown:
            raise ValueError(f"{rel}: unknown manifest keys: {sorted(unknown)}")
        for key in ("allowed_errors", "allowed_404s"):
            if key in entry and not isinstance(entry[key], list):
                raise ValueError(f"{rel}: {key} must be a list")
        for key in ("no_widget", "allow_output_error"):
            if key in entry and not isinstance(entry[key], bool):
                raise ValueError(f"{rel}: {key} must be a boolean")
        if "wait_selector" in entry and not isinstance(entry["wait_selector"], str):
            raise ValueError(f"{rel}: wait_selector must be a string")
        if "overlay" in entry and not isinstance(entry["overlay"], str):
            raise ValueError(f"{rel}: overlay must be a string")
        overrides[rel] = Override(
            not_app=entry.get("not_app"),
            skip=entry.get("skip"),
            no_widget=bool(entry.get("no_widget", False)),
            allowed_errors=tuple(entry.get("allowed_errors", ())),
            allowed_404s=tuple(entry.get("allowed_404s", ())),
            wait_selector=entry.get("wait_selector"),
            allow_output_error=bool(entry.get("allow_output_error", False)),
            overlay=entry.get("overlay"),
        )
    return overrides


def discover_examples(
    root: Path = REPO_ROOT, manifest_path: Path = MANIFEST_PATH
) -> list[Example]:
    overrides = load_manifest(manifest_path)
    examples: list[Example] = []
    for rel in example_files(root):
        override = overrides.get(rel, Override())
        if override.not_app is not None or not is_app_source(root / rel):
            continue
        examples.append(Example(path=root / rel, rel=rel, override=override))
    return examples
