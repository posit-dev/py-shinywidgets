# Maintainer notes: PyVista

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- "Performance: cache the mesh, gate expensive re-renders" and "Large data": measured against pyvista
  0.49.2 and trame-pyvista 0.3.x. A trivial unchanged mesh cost about 12 KB to re-send per re-render; a
  39,000-triangle isosurface (the knee-CT example at threshold 80, 38,748 triangles) cost about 800 KB
  per change. Re-check these after a pyvista or trame-pyvista major version bump.
