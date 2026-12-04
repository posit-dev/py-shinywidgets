# Maintainer notes: quak

Not published. Context for whoever next edits or re-checks this page.

## Upstream bugs

- Gotchas: "A `timedelta`/duration column or a very large `int64` column can crash the table, upstream."
  Reproduced directly on current quak: a `timedelta`/duration column throws `Unsupported type: INTERVAL`
  and blanks the whole table; an `int64` column with values above 2^53 throws `BigInt exceeds integer
  number representation` and also blanks the table. Re-check both against a newer quak release before
  removing this gotcha.
