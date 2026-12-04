# vizarr guide notes

- vizarr pins an older `zarr` major version than the rest of shinywidgets' test matrix; that's why it's a
  separate extra instead of bundled with the others. Revisit this pin whenever `zarr` or vizarr releases a
  compatible major version.
- A re-rendered `Viewer` resets the camera because vizarr's deck.gl view always re-fits itself to the whole
  image on mount and reports that *default* camera back to Python a moment later -- racing (and often beating)
  a `view_state` you set either before or immediately after construction. A correct fix needs to wait for that
  one-time default report per widget and then override it exactly once; that's enough undocumented,
  order-dependent machinery that the guide recommends accepting the reset instead of a timing-dependent
  workaround.
- `view_state` is debounced ~200ms, hardcoded in vizarr's own bundled JavaScript (`just-debounce-it`); not
  configurable from Python.
