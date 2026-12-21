import decimal
import json
import numbers
import sys
import warnings
from binascii import b2a_base64
from datetime import date, datetime
from typing import Iterable

from dateutil.tz import tzlocal

# Pyodide (e.g. Shinylive) has no meteorjson build, but bundles orjson, which has
# the same API. `sys.platform` matches the pyproject.toml dependency markers.
if sys.platform == "emscripten":
    import orjson as jsonlib
else:
    import meteorjson as jsonlib


# Matches jupyter_client.session's orjson_packer (Jupyter's default packer
# since jupyter_client 8.8), including its fallback to stdlib json for the
# values meteorjson (Trail of Bits' API-compatible, actively maintained fork
# of orjson) rejects (non-str dict keys, ints beyond 64 bits, lone
# surrogates). Unlike Jupyter's fallback, ours doesn't run the deprecated
# json_clean() step, so e.g. NaN in a fallback payload raises instead of
# becoming the string "nan". json_default also handles Decimal (#138), which
# Jupyter's doesn't. ShinyComm sends the result as a shiny.types.JsonFragment,
# so Shiny embeds it in its message as-is instead of encoding it again.
def json_packer(obj: object) -> str:
    try:
        return jsonlib.dumps(
            obj,
            default=json_default,
            option=jsonlib.OPT_NAIVE_UTC | jsonlib.OPT_UTC_Z,
        ).decode()
    except jsonlib.JSONEncodeError:
        # Keep the default ensure_ascii=True: it escapes lone surrogates, which
        # can't be encoded as UTF-8, so a JsonFragment holding one can't be sent
        return json.dumps(obj, default=json_default, allow_nan=False)


def json_default(obj: object) -> object:
    if isinstance(obj, datetime):
        obj = _ensure_tzinfo(obj)
        return obj.isoformat().replace("+00:00", "Z")

    if isinstance(obj, date):
        return obj.isoformat()

    if isinstance(obj, bytes):
        return b2a_base64(obj, newline=False).decode("ascii")

    if isinstance(obj, Iterable):
        return list(
            obj  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
        )

    if isinstance(obj, numbers.Integral):
        return int(obj)

    if isinstance(obj, numbers.Real):
        return float(obj)

    if isinstance(obj, decimal.Decimal):
        return float(obj)

    # np.bool_ isn't a numbers.Integral. Look numpy up rather than import it: a
    # value can only be an np.bool_ if numpy is already imported.
    numpy = sys.modules.get("numpy")
    if numpy is not None and isinstance(obj, numpy.bool_):
        return bool(obj)

    raise TypeError("%r is not JSON serializable" % obj)


def _ensure_tzinfo(dt: datetime) -> datetime:
    """Ensure a datetime object has tzinfo (if none is present, add it)"""
    if not dt.tzinfo:
        # No more naïve datetime objects!
        warnings.warn(
            "Interpreting naive datetime as local %s. Please add timezone info to timestamps."
            % dt,
            DeprecationWarning,
            stacklevel=4,
        )
        dt = dt.replace(tzinfo=tzlocal())
    return dt
