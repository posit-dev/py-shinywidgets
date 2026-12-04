# Maintainer notes: ITables

Not published. Context for whoever next edits or re-checks this page.

## Restructure (2026-12), against the plotly model

- Converted every inline code block to the full example file (imports, data setup, everything), matching the
  plotly guide's convention -- the old page mixed full files with partial excerpts (just the inner function).
- Added a "Table features" section (a named deviation the brief allows) for itables' own DataTables catalog
  (search/filters, SearchPanes, export, styling, Styler, polars): these are plain itables/DataTables config,
  not Shiny-specific, so they sit between Overview and Reacting to interaction rather than inside it.
- Added a standalone "ITables vs. `render.data_frame`" section (another deviation) carrying the detailed
  feature-by-feature comparison table that used to open the page as a "choose X when..." paragraph. The
  high-level version of this same choice already lives in `guide/choosing-a-widget`; this page's table is more
  granular and itables-specific, so it stays, just moved out of the opening and off to the side before "In the
  gallery".
- Dropped the duplicate "`ITable.update(df)` drops options you don't re-pass" bullet from Gotchas -- it's
  stated once now, in "Swapping the data" (Updating in place), where the reader first needs it.

## Screenshots

- `img/gallery_showcase_gapminder_dashboard_before.webp` isn't used by the page. The gallery app's "after" shot
  now serves as both the hero and its Overview card; the old inline "More examples" prose (which showed
  before/after) was replaced by the Overview grid entry per the brief.
