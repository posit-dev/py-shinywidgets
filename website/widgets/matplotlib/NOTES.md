# Maintainer notes: Matplotlib

Not published. Context for whoever next edits or re-checks this page.

## Findings behind the page's claims

- `limits()` debounce: a zoom-to-rectangle drag fires roughly a dozen `xlim_changed`/`ylim_changed` events.
  Panning the same distance in the rate-limiting example: the debounced panel recomputed twice (initial seed,
  then the settled value); `rate_delay=0` recomputed 16 times, once per intermediate event.
- Driving animation/streaming from a `reactive.effect` + `reactive.invalidate_later(dt)` delivers updates to the
  browser immediately on Shiny >= 1.9 (self-requesting flush). On older Shiny there can be an ordering gap; see
  the project's own notes on Shiny's auto output flush if this regresses.

## Screenshots

- `rate_limiting.webp`: the debounced-vs-`rate_delay=0` comparison above.
