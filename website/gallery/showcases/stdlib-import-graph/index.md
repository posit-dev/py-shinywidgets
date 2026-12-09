---
title: Python stdlib import graph
summary: Click a module in an ipysigma graph (built by statically parsing the interpreter's
  own standard library with ast) and it recolors to show what it imports and what imports it.
bucket: showcase
widgets: [ipysigma]
hero: img/hero.webp
run: uv run shiny run app.py
data: ast-parsed import statements from ~80 curated pure-Python stdlib modules in this
  interpreter's own standard library (no downloads, no network)
description: "Click a module in an ipysigma graph (built by statically parsing the interpreter's own standard library with ast) and it recolors to show what it imports and what imports it."
image: "img/card.webp"
categories: ["Networks"]
---

A directed graph of ~80 curated Python standard-library modules, built entirely by
statically parsing each module's own source with `ast.walk()` -- no downloads, no network,
just the interpreter running the app. Clicking a node (or typing into the sidebar) recolors
the graph: red/halo for the focused module, orange for what it imports, blue for what
imports it. Node size is in-degree (how many other modules depend on it). The camera is
carried across every re-render, so clicking around doesn't reset your pan/zoom.

![Before clicking](img/hero.webp){fig-alt="Directed graph of about 80 Python standard-library modules before any module is clicked, with no node highlighted"}
![After clicking os](img/after_select.webp){fig-alt="The same graph after clicking the os module, which is highlighted in red with its imports in orange and dependents in blue"}

## Run it

```sh
git clone --depth 1 https://github.com/posit-dev/py-shinywidgets
cd py-shinywidgets/website/gallery/showcases/stdlib-import-graph
uv run shiny run app.py
```

Source: [app.py](app.py) · [Open in Shinylive](app.py){.sw-shinylive-link}

## Try this

- Click a node: the sidebar updates to match, and the graph recolors around it.
- Type a module name into the sidebar's **Module** selectize (or use ipysigma's own built-in
  search box): same effect, the other direction.
- Pan and zoom freely -- it survives every click, since each click just re-renders with a
  different `raw_node_color` map and the same `camera_state` fed back in from Python.

## Accessors demonstrated

- `graph.read("selected_node")` -- ipysigma's own trait for "what node is currently selected,"
  read here (since `render_ipysigma` has no dedicated click accessor) to drive the sidebar's
  selectize two-way. `.read()` is the taught fallback for a renderer output's bare synced
  traits, replacing `reactive_read(graph.widget, ...)`.
- `graph.read("camera_state")` -- read on every render and fed back into the
  next `Sigma(..., camera_state=cam)` construction, which is what makes re-renders preserve
  pan/zoom instead of resetting the view.
