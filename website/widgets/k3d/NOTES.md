This guide and the `render_k3d` renderer target `k3d` 3.2.0, the anywidget-based release. `shinywidgets` imports
`k3d.plot.Plot` and `k3d.factory.plot`, paths specific to K3D 3.x; the older, ipywidgets-comm-based 2.x releases
aren't supported.

`start_auto_play()`/`stop_auto_play()` reach the browser even when called directly in the render function (the
comm-not-open-yet case no longer drops the message upstream), but a call made before the k3d view has connected
in the browser is still dropped silently by k3d's own JS -- and the render function (or a bare startup effect) is
always that early. Calls from later effects (e.g. a button handler) work normally once the view is connected.

k3d 3.3.0 is capped out (`k3d<3.3` in the `k3d` extra, #558). Its loader imports `static/widget.mjs` from a `blob:` URL,
and the bundle runs `new URL("./", import.meta.url)` at load time, which throws "Invalid URL" for a `blob:` base. This
is upstream: importing `widget.mjs` from a blob in a blank page fails the same way. Lift the cap once a k3d release
loads; check with `make test-playwright` on `tests/playwright/render_k3d/`.
