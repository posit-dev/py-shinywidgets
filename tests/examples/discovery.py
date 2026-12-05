"""Discovery of runnable website example apps for the smoke-test suite.

Shared by the browser suite (`tests/examples/`) and the manifest guardrail
(`tests/unit/test_examples_manifest.py`). A file under an examples/ dir is a
runnable Shiny app when it builds one inline (Express) or constructs one
explicitly (core); everything else must carry a `not_app` manifest entry.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_GLOBS = ("website/widgets/*/examples/*.py", "website/guide/*/examples/*.py")
MANIFEST_PATH = Path(__file__).parent / "manifest.yml"

APP_MARKERS = ("from shiny.express", "App(")

_OVERRIDE_KEYS = {"not_app", "skip", "no_widget", "allowed_errors", "allowed_404s"}


@dataclass(frozen=True)
class Override:
    # not_app: why this file isn't a runnable app (helper module, script).
    # skip: why this app can't run in CI. no_widget: app renders no .lm-Widget.
    not_app: str | None = None
    skip: str | None = None
    no_widget: bool = False
    allowed_errors: tuple[str, ...] = ()
    allowed_404s: tuple[str, ...] = ()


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
        if "no_widget" in entry and not isinstance(entry["no_widget"], bool):
            raise ValueError(f"{rel}: no_widget must be a boolean")
        overrides[rel] = Override(
            not_app=entry.get("not_app"),
            skip=entry.get("skip"),
            no_widget=bool(entry.get("no_widget", False)),
            allowed_errors=tuple(entry.get("allowed_errors", ())),
            allowed_404s=tuple(entry.get("allowed_404s", ())),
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
