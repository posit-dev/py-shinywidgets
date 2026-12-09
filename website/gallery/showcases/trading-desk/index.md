---
title: Live trading desk
summary: One streaming perspective table feeds a blotter grid and a treemap at once; value
  boxes recompute server-side from exactly the grid's current browser-set filter.
bucket: showcase
widgets: [perspective]
hero: img/hero.webp
run: uv run shiny run app.py
data: synthesized in-process (random-walk trades across four sectors, 12 symbols)
description: "One streaming perspective table feeds a blotter grid and a treemap at once; value boxes recompute server-side from exactly the grid's current browser-set filter."
image: "img/card.webp"
categories: ["Tables & grids"]
---

A single Perspective server-side `table` (a rolling window, capped at 3,000 rows) feeds two
`PerspectiveWidget` viewers, both in Perspective's dark theme: a blotter/pivot/heatmap grid
on the left, and a sector treemap on the right. A background effect streams new trades into
the table twice a second (~80 trades/s at the default rate); three value boxes above the
viewers recompute, server-side, from exactly the blotter's *current* filter -- so pivoting,
grouping, or typing a filter into the grid's own settings panel immediately changes what the
value boxes count, with no extra code to keep them in sync.

![Blotter view](img/hero.webp){fig-alt="Streaming Perspective blotter grid and sector treemap side by side, with value boxes above tracking the grid’s current filter"}
![Pivot view](img/after_pivot.webp){fig-alt="The same Perspective viewers after pivoting and grouping the grid, with the value boxes and treemap updated to match the new filter"}

## Run it

```sh
git clone --depth 1 https://github.com/posit-dev/py-shinywidgets
cd py-shinywidgets/website/gallery/showcases/trading-desk
uv run shiny run app.py
```

Source: [app.py](app.py) · [Open in Shinylive](app.py){.sw-shinylive-link}

## Try this

- Watch the value boxes update live as trades stream in.
- Switch **Left viewer layout** between Blotter / Pivot / Heatmap: the whole preset (plugin,
  grouping, columns, column styling) is swapped in one `hold_sync()` batch.
- Open the grid's own settings panel (the `«` affordance) and add a filter (e.g. `sector ==
  "Tech"`): the value boxes above immediately recompute to match.

## Accessors demonstrated

- `grid.view_config()` -- the blotter viewer's live configuration (plugin, group/split-by,
  sort, and critically `filter`), read both by the **config** code panel and by the
  `in_view()` calc that drives the three value boxes. This is the accessor that makes
  "the boxes always match whatever the user is looking at" possible without re-deriving the
  filter logic in Python.
