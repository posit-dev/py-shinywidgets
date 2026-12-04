# Maintainer notes: keplergl

Verified on current main (keplergl 0.4.x, shinywidgets) unless noted.

- `shinywidgets[keplergl]` requires `keplergl>=0.4`; `@render_keplergl` raises a clear install-hint
  error on older versions.
- `config` syncs browser-to-Python on every store dispatch, often 100s of KB per message (pan/zoom
  frame, filter drag, playback frame). That's why the accessor is opt-in.
- Every freshly rendered `KeplerGl` widget ships kepler.gl's ~13 MB JavaScript bundle (anywidget
  inlines `_esm` in the comm payload; Jupyter pays the same cost per widget). `.widget.data = ...`
  in place sends the full replacement data (every dataset in the dict) but not the bundle.
- keplergl 0.4.0's config-set path hardcodes kepler.gl's `keepExistingConfig` merge: incoming
  `value`s for filters that already exist are ignored, and a config containing an explicit `layers`
  entry duplicates the layer in kepler's panel in addition to breaking it. Camera-only restore
  (stripping `visState.layers`) works around both.
- `examples/10_time_window_table.py`: 67 of 3,229 rows match the initial one-week window; playback
  moves the window to early September.
