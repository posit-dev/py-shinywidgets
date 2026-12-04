# Maintainer notes: PyGWalker

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- "Any size dataset" / "Large data": measured with Playwright, comparing 500-row, 50,000-row, and
  1,000,000-row versions of the same app. Initial render (ESM bundle + schema, no data) was
  byte-for-byte identical at every size: 10,163,162 bytes, about 3.3s to an interactive Field List.
  One aggregated chart query (group by + sum) cost about 1.2 KB sent / 2.0 KB received / 2.8s wall
  time, also identical across row counts. pygwalker version not pinned at measurement time.
- Layout and sizing's fill-card vs. explicit-height behavior is covered by the existing Playwright
  suite at `tests/playwright/render_pygwalker`, which checks the fill-card height matches exactly and
  the explicit-height case has `scrollHeight > clientHeight`.

## Version notes

- Polars support (Gotchas: "A polars DataFrame needs a recent pygwalker") requires a pygwalker release
  new enough to support polars' dtype API; older releases raise `TypeError` from `render_pygwalker`
  pointing at `df.to_pandas()`. No specific minimum version was pinned down at writing time.
