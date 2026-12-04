pythreejs auto-creates a `DirectionalLight`'s `target`/`shadow` in the browser if they're missing, which is what
the console error in Gotchas traces back to; giving both explicitly in Python avoids it entirely.

The `rotation` (Euler) trait not rendering is an upstream bug: writes echo a `TraitError` back per write.
`OrbitControls(autoRotate=True)` is separately inert in the three.js build pythreejs bundles. Both were last
confirmed against the pinned pythreejs/three.js versions in `pyproject.toml`; re-check on an upstream bump.
