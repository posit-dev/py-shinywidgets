# Writing a widget guide

How `website/widgets/<slug>/index.md` pages should read. `website/widgets/plotly/index.md` is the reference
implementation: read it before writing or restructuring a guide. These are principles, not a form to fill in.
Deviate from the structure when it genuinely serves a library better, and say why.

## Who it's for

A Shiny user deciding whether to use this widget, then building with it. Every sentence should help them do
something or decide something. The page is not a record of how it was written or tested.

## Order: payoff first, then build up

- Lead with the most exciting, most-needed material; move power-user and niche material later. Broad coverage
  is good, as long as it's ordered by importance.
- Build concepts in order: a section may rely on earlier sections, not later ones (e.g. don't say "every
  accessor works with this" before accessors are introduced).
- State each fact once, where the reader first needs it. Don't restate it in a later section or in Gotchas.
- For concepts shared by all widgets (reading on demand, rate limiting, `.read()`, re-render vs. in-place),
  link the concept guide in `website/guide/` and keep only what's specific to this widget.

## Section titles

Use these, in this order, dropping any that don't apply, so guides read alike:

1. **Installation**
2. **Quick start**
3. **Overview**: a grid of 8–12 linked thumbnails (below)
4. **Reacting to interaction**: the one or two interactions most readers want, as complete apps
5. **Updating in place**
6. **Linking widgets**
7. **Accessor reference**: the table (accessor | returns | before any interaction | across re-render |
   default rate policy), then one subsection per accessor, titled by its name alone (`### \`hover()\``)
8. **Tuning accessors**: reading on demand, rate limiting, `.read()`; widget-specific points only
9. **Large data**
10. **Layout and sizing**
11. **Gotchas**: verified, still-true items not already stated above; delete the section if empty
12. **In the gallery**
13. **Learn more**

Subsection titles are short (two to five words). Under "Accessor reference" they're the accessor names.

A library with no accessors has no sections 4, 7, and 8; its own features may deserve a section instead (for a
table: formatting, grouping). That's a fine deviation.

## Opening

- The front matter `description` renders as the page subtitle. The opening paragraph must not repeat it: one
  to three sentences that add something (what the library is, why you'd pick it).
- Hero caption: one short italic line saying what the screenshot shows. If the hero is one of the guide's own
  apps, link it (`[Try the app](gallery/showcase_x.py)`).
- No "choose X when..." comparisons in the opening; related guides go in **Learn more**.

## Overview grid

```markdown
## Overview

A look at what you can build. Click any of them to open the app, with its code, in Shinylive.

::: {.sw-tour}
[![](img/facets.webp) Small multiples with trendlines](examples/02_facets.py)
[![](img/scatter3d.webp) A 3D scatter plot](examples/03_scatter3d.py)
:::
```

- One card per runnable app: anything under the guide's `examples/` or `gallery/`. Use the existing
  screenshots, prefer an "after interaction" shot when there is one, and lead with the most striking.
- Card titles are short phrases that say what the app does ("Lasso points into a table"), not file names.
- Cards may point at apps the page explains later and at apps it doesn't explain at all (the old
  "What you can build" examples belong here). Don't claim the rest of the page walks through all of them.
- Fewer than about four runnable apps: skip the grid rather than padding it.

## Examples and screenshots

- Don't cut examples to shorten a page. Remove one only when it duplicates another on the same page, and then
  also remove its screenshots; search the repo for the file names first (`website/_tools/make_landing_images.py`
  uses some screenshots).
- Code blocks are byte-checked against their files by `website/_tools/check_docs.py`. Move whole blocks; don't
  edit an example file unless it's wrong. A block can be an excerpt (a contiguous run of the file's lines).
- An example whose code is mainly plain upstream API (chart types, styling) can live only in the Overview grid
  instead of inline.
- Back-to-back images (one per line, no blank line between) render as tabs labeled by each image's
  `![text]`. Write that text as a short tab label ("Before hovering" / "Hovering Afghanistan"), and drop the
  lead-in sentence that only announced "before, and after".
- A single image's `![text]` is alt text only, never shown. Anything the reader must know goes in prose.

## Apps beyond the page

- Replace "More examples" sections. The guide's own `gallery/` apps go in the Overview grid, and where the
  prose already discusses what one does, link it there.
- If any website gallery app (`website/gallery/*/*/index.md`) lists the widget in `widgets:`, end with
  **In the gallery**: copy the `listing:` front matter and the `#gallery-apps` div from the plotly guide,
  changing `include: {widgets: ...}` and the lead-in line. Otherwise omit the section.

## Voice

- Outcomes users can rely on and actions they can take; not the machinery (shims, monkey-patches, CSS
  remapping, comm/protocol details, private traits, internal class names).
- No process residue: test transcripts, numbers that only show a test ran, "verified on ...", "measured
  this pass". The evidence goes in the page's `NOTES.md`, which is never published.
- No editorializing about upstream projects (maintenance status, release cadence).
- Plain and concise. No hype, no bolded lead-in on every bullet, no "In this guide we'll...".
- Say "Shiny", not "Shiny for Python".
