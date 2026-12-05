from __future__ import annotations

import warnings
from typing import TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    # duckdb ships with the embedding-atlas extra, so it may be absent
    import duckdb  # pyright: ignore[reportMissingImports]


def duckdb_settings(con: duckdb.DuckDBPyConnection) -> Tuple[bool, bool]:
    """DuckDB's ``(enable_external_access, lock_configuration)`` for `con`."""
    # Read via a cursor: results on `con` itself would clobber (be clobbered
    # by) a pending result the app left there for another callback to fetch
    settings = (
        con.cursor()
        .execute(
            "SELECT current_setting('enable_external_access'),"
            " current_setting('lock_configuration')"
        )
        .fetchone()
    )
    assert settings is not None  # the query always returns its two settings
    external_access, locked = settings
    return bool(external_access), bool(locked)


def restrict_duckdb_connection(con: duckdb.DuckDBPyConnection) -> None:
    """
    Lock down a DuckDB connection, so SQL run on it can't reach server files or
    change the connection's configuration. A connection whose configuration is
    already locked is left untouched: its owner took control of its settings,
    and a locked connection rejects further SET commands. A locked connection
    that still allows external access (`read_csv()` etc. still work) is likely
    an accidental misconfiguration, though, so it earns a warning.
    """
    external_access, locked = duckdb_settings(con)
    if locked:
        if external_access:
            warnings.warn(
                "This widget's DuckDB connection has `lock_configuration = true` "
                "but `enable_external_access` is still on, so SQL sent by the "
                "browser can still read server files (e.g., `read_csv()`). "
                "Shinywidgets leaves author-locked connections untouched, and "
                "a locked connection rejects further SET commands, so if "
                "keeping external access on isn't deliberate, recreate the "
                "connection and run `SET enable_external_access = false` "
                "before locking its configuration.",
                stacklevel=2,
            )
        return
    # SET via a cursor for the same reason duckdb_settings() reads through
    # one; the settings apply to (and lock) the connection itself
    cur = con.cursor()
    cur.execute("SET enable_external_access = false")
    cur.execute("SET lock_configuration = true")
