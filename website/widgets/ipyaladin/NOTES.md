# Maintainer notes: ipyaladin

Not published. Context for whoever next edits or re-checks this page.

## Measurements

- Rate limiting section ("Rate limiting" / `examples/09_rate_limiting.py`): a 10-step synthetic drag against
  an undebounced `target()`/`fov()` read moved a plain counter from 2 to 13 -- every intermediate mouse
  position republished. The same 10-step drag against the debounced example
  (`rate_policy="debounce"`, `rate_delay=0.3`) published 4 updates instead of 11. Measured against ipyaladin's
  Aladin Lite JS widget via a synthetic Playwright-driven drag; re-check if ipyaladin's event-dispatch rate or
  shinywidgets' debounce implementation changes materially.
