# Notes for maintainers

- **narwhals pin**: `mosaic-widget` 0.34.0 under-declares its `narwhals` requirement, so a fresh install can leave
  a `narwhals` version too old for it, and `import mosaic_widget` then raises `ImportError`. The page's
  Installation section just gives the fix (`pip install -U narwhals`); re-check this against the installed
  `mosaic-widget` version before dropping the note, and bump/remove it once upstream declares the dependency
  correctly.
