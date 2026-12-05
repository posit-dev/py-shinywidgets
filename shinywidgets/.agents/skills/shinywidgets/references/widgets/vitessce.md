# Vitessce (`render_vitessce`)

## Overview

`pip install 'shinywidgets[vitessce]'`. Coordinated multi-view exploration
of single-cell and spatial-omics data (spatial views, embeddings, heatmaps,
cell-set legends) via
[vitessce-python](https://github.com/vitessce/vitessce-python). Accepts a
`vitessce.VitessceConfig` (`.widget()` is called for you) or a
`vitessce.widget.VitessceWidget` — return the widget yourself
(`config.widget(theme=..., height=..., proxy=..., custom_js_url=...)`) to
control those options. Requires an internet connection: the viewer's
JavaScript (~12 MB) loads from CDNs at render time (pass `custom_js_url=`
for a self-hosted bundle).

The vitessce extra needs `zarr>=3`, so it can't be installed alongside the
vizarr extra (`zarr<3`).

## Quick start

```python
from shinywidgets import render_vitessce
from vitessce import VitessceConfig
from vitessce import ViewType as vt


@render_vitessce
def vit():
    vc = VitessceConfig(schema_version="1.0.15", name="My data")
    dataset = vc.add_dataset(name="d").add_file(
        url="https://example.com/my_data.h5ad.zarr",
        file_type="anndata.zarr",
    )
    spatial = vc.add_view(vt.SPATIAL, dataset=dataset)
    sets = vc.add_view(vt.OBS_SETS, dataset=dataset)
    # Without .layout(), each view defaults to 1/12 of the grid width
    vc.layout(spatial | sets)
    return vc
```

All three data modes work unmodified: remote URLs are fetched by the
browser directly; local files (AnnData, zarr, OME-TIFF) are served by an
embedded server in the Python process (works when the browser is on the
same host; don't pass `port=` in multi-session apps — it's auto-allocated
from 8000 up); in-memory zarr stores travel chunk-by-chunk over the widget
comm with no server at all.

## Accessors

None dedicated — every interaction (pan, zoom, lasso, gene/cell-set
selection) syncs the entire view config back to the `_config` trait.
Despite the underscore, upstream designs this trait as the
interaction-sync channel (the public `.config` is the originating
`VitessceConfig` and goes stale on the first interaction). Read it with
`reactive_read(vit.widget, "_config")` in a `reactive.calc` and extract
the `coordinationSpace` values you need (the dict carries everything). The
whole config syncs on every interaction frame, pan/zoom included, so calcs
on it invalidate at that rate — keep them cheap and gate expensive work
behind explicit input.

## Updating in place

Reassigning `.widget._config` only takes effect when the config's
top-level `uid` changes (the viewer keys on it).
`VitessceConfig.to_dict()` doesn't emit one, but the viewer adds a `uid`
on mount and echoes it back to `_config`, so any config you read back from
the widget has one: deep-copy the synced config, edit the
`coordinationSpace`, set a fresh `uid`, and reassign. By default the new
config is adopted with a full remount, resetting the view state (zoom,
selections). With `config.widget(remount_on_uid_change=False)` the viewer
adopts the new config *in place*, preserving the viewport — the better
pattern for coordination edits like recoloring by a selected gene. Three
caveats to the in-place pattern: derive the edit from the *synced*
`_config` (a pristine, never-mounted config can crash the in-place
adoption path — upstream bug vitessce/vitessce#2684); the whole config is
replaced, so a user interaction landing between your read and the
write-back is silently dropped; and every `uid` bump re-keys the viewer's
data cache, so views refetch their data on each update. Either way, don't
write `_config` from an immediate effect at render time — the viewer
echoes an upgraded config back on mount, which can clobber an early write.
Write on user input instead:

```python
from shiny import reactive


@reactive.effect
@reactive.event(input.recolor)
def _recolor():
    cfg = copy.deepcopy(vit.widget._config)
    # ... edit cfg["coordinationSpace"] ...
    cfg["uid"] = str(uuid.uuid4())
    vit.widget._config = cfg
```

## Gotchas

- **Sizing**: the widget's `height` is pixels, read once at mount, and
  width is responsive. Pick `config.widget(height=...)` to match
  `output_widget(height=...)` (defaults are 600px and filling,
  respectively); setting `.widget.height` after mount does nothing.
- **Remount cost**: a `uid`-bump update remounts the viewer, resetting
  zoom/selections and refetching data (warm from cache) — unsuitable for
  high-frequency updates.

**More:** <https://shinywidgets.org/widgets/vitessce/>

Written against `vitessce` 3.x.
