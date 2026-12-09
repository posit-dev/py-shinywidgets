from __future__ import annotations

import pytest

from tests.examples.discovery import (
    REPO_ROOT,
    SLOW_ESM_PACKAGES,
    discover_examples,
    example_files,
    is_app_source,
    load_manifest,
    uses_slow_esm_package,
)


def test_every_example_file_is_app_or_manifested() -> None:
    overrides = load_manifest()
    problems: list[str] = []
    for rel in example_files():
        ov = overrides.get(rel)
        app = is_app_source(REPO_ROOT / rel)
        if app and ov is not None and ov.not_app is not None:
            problems.append(f"{rel}: marked not_app but looks like an app")
        if not app and (ov is None or ov.not_app is None):
            problems.append(f"{rel}: not an app; add a not_app manifest entry")
        if (
            not app
            and ov is not None
            and (
                ov.skip
                or ov.no_widget
                or ov.allowed_errors
                or ov.allowed_404s
                or ov.overlay
            )
        ):
            problems.append(f"{rel}: app-only override keys on a not_app file")
    assert not problems, "\n".join(problems)


def test_manifest_entries_reference_existing_files() -> None:
    existing = set(example_files())
    stale = [rel for rel in load_manifest() if rel not in existing]
    assert not stale, f"manifest entries for missing files: {stale}"


def test_manifest_reasons_are_nonempty() -> None:
    bad = [
        rel
        for rel, ov in load_manifest().items()
        if (ov.not_app is not None and not ov.not_app.strip())
        or (ov.skip is not None and not ov.skip.strip())
    ]
    assert not bad, f"manifest entries with empty reasons: {bad}"


def test_uses_slow_esm_package_detection() -> None:
    # Examples rendering these packages that the path check alone would miss
    # must still be detected (they need the anywidget-init xfail in tests/examples).
    detected = {
        ex.rel
        for ex in discover_examples()
        if uses_slow_esm_package(ex)
        and not any(pkg in ex.rel for pkg in SLOW_ESM_PACKAGES)
    }
    assert detected == {
        "website/guide/choosing-a-widget/examples/03_maps_location_vs_feature_pick.py",
        "website/widgets/mosaic/examples/11_linked_map.py",
        "website/guide/performance/examples/lifetimes/08_lifetimes_memory_persession.py",
        "website/guide/performance/examples/lifetimes/09_lifetimes_memory_shared.py",
        "website/guide/choosing-a-widget/examples/01_selection_three_libraries.py",
        "website/guide/layout-and-theming/examples/03_dark_mode.py",
        "website/guide/reacting-to-widgets/examples/02_not_rendered_none_state.py",
        "website/widgets/drawdata/examples/09_compare_distributions.py",
        "website/widgets/drawdata/examples/10_clustering.py",
    }


def test_is_app_source(tmp_path) -> None:
    express = tmp_path / "express.py"
    express.write_text("from shiny.express import ui\n")
    core = tmp_path / "core.py"
    core.write_text("from shiny import App, ui\napp = App(ui.page_fluid(), None)\n")
    helper = tmp_path / "helper.py"
    helper.write_text("import traitlets\n\nVALUE = 1\n")
    assert is_app_source(express)
    assert is_app_source(core)
    assert not is_app_source(helper)


def test_load_manifest_rejects_unknown_keys(tmp_path) -> None:
    manifest = tmp_path / "manifest.yml"
    manifest.write_text('"website/widgets/x/examples/a.py":\n  bogus: true\n')
    with pytest.raises(ValueError, match="bogus"):
        load_manifest(manifest)


def test_load_manifest_rejects_wrong_value_types(tmp_path) -> None:
    manifest = tmp_path / "manifest.yml"
    # A scalar string would silently become a tuple of characters
    manifest.write_text('"website/widgets/x/examples/a.py":\n  allowed_errors: oops\n')
    with pytest.raises(ValueError, match="allowed_errors"):
        load_manifest(manifest)
    # A quoted "false" is truthy
    manifest.write_text('"website/widgets/x/examples/a.py":\n  no_widget: "false"\n')
    with pytest.raises(ValueError, match="no_widget"):
        load_manifest(manifest)
