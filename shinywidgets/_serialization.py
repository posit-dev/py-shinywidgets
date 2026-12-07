import decimal
import json
import numbers
import warnings
from binascii import b2a_base64
from datetime import date, datetime
from typing import Iterable

import orjson
from dateutil.tz import tzlocal


# Like jupyter_client.session's orjson_packer (jupyter_client >= 8.8), with a
# stdlib json fallback for the values orjson rejects that stdlib accepts (ints
# beyond 64 bits, lone surrogates). The fallback still raises on NaN/inf, as
# the pre-orjson packer did. Returns a string, not bytes, since that's what
# Shiny's custom-message channel sends.
# OPT_NON_STR_KEYS stringifies keys the way stdlib does, so int-keyed dicts
# (e.g. pandas `to_dict()`) stay on the orjson path and get NaN -> null.
# OPT_PASSTHROUGH_DATETIME keeps datetimes going through json_default (which
# treats naive datetimes as local time), rather than jupyter_client's
# OPT_NAIVE_UTC | OPT_UTC_Z, which would treat them as UTC instead.
def json_packer(obj: object) -> str:
    try:
        return orjson.dumps(
            obj,
            default=json_default,
            option=orjson.OPT_PASSTHROUGH_DATETIME | orjson.OPT_NON_STR_KEYS,
        ).decode()
    except orjson.JSONEncodeError:
        return json.dumps(
            obj,
            default=json_default,
            ensure_ascii=False,
            allow_nan=False,
        )


def json_default(obj: object) -> object:
    if isinstance(obj, datetime):
        obj = _ensure_tzinfo(obj)
        return obj.isoformat().replace("+00:00", "Z")

    if isinstance(obj, date):
        return obj.isoformat()

    if isinstance(obj, bytes):
        return b2a_base64(obj).decode("ascii")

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
