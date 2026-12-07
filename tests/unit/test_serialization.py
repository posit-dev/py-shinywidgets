import decimal
import json
from datetime import date, datetime, timezone

import numpy as np
import pytest
import shinywidgets._serialization as ser
from shinywidgets._serialization import json_default, json_packer


def _stdlib_pack(obj: object) -> str:
    """The pre-orjson packer, used to pin cases where output must not change."""
    return json.dumps(obj, default=json_default, ensure_ascii=False, allow_nan=False)


def test_json_default_datetime_aware_utc_endswith_z() -> None:
    dt = datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    out = json_default(dt)
    assert isinstance(out, str)
    assert out.endswith("Z")
    assert "+00:00" not in out


def test_json_default_datetime_naive_warns_and_uses_local_tz(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Make this deterministic across developer machines/CI.
    monkeypatch.setattr(ser, "tzlocal", lambda: timezone.utc)

    dt = datetime(2020, 1, 2, 3, 4, 5)
    with pytest.warns(DeprecationWarning):
        out = json_default(dt)

    assert isinstance(out, str)
    assert out.endswith("Z")


def test_json_default_date_bytes_iterable_and_numbers() -> None:
    assert json_default(date(2020, 1, 2)) == "2020-01-02"
    assert json_default(b"hi") == "aGk=\n"

    gen = (x for x in [1, 2])
    assert json_default(gen) == [1, 2]

    assert json_default(1) == 1
    assert json_default(1.25) == 1.25
    assert json_default(decimal.Decimal("1.5")) == 1.5

    with pytest.raises(TypeError) as excinfo:
        json_default(object())
    assert "is not JSON serializable" in str(excinfo.value)


def test_json_packer_returns_str_and_round_trips() -> None:
    packed = json_packer({"a": 1})
    assert isinstance(packed, str)
    assert json.loads(packed) == {"a": 1}


@pytest.mark.parametrize(
    "value",
    [
        datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
        date(2020, 1, 2),
        b"hi",
        np.float64(1.5),
        np.int64(7),
        decimal.Decimal("1.5"),
        (1, 2, 3),
    ],
    ids=["datetime_utc", "date", "bytes", "np.float64", "np.int64", "Decimal", "tuple"],
)
def test_json_packer_matches_stdlib_output_for_pinned_cases(value: object) -> None:
    """These cases must keep producing the same JSON (apart from whitespace) now
    that orjson does the encoding, since the JS side relies on the exact shape
    (e.g. bytes as base64 with a trailing newline, datetimes with a `Z` suffix)."""
    new = json_packer(value)
    old = _stdlib_pack(value)
    assert new.replace(" ", "") == old.replace(" ", "")


def test_json_packer_naive_datetime_matches_stdlib_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ser, "tzlocal", lambda: timezone.utc)
    dt = datetime(2020, 1, 2, 3, 4, 5)

    with pytest.warns(DeprecationWarning):
        new = json_packer(dt)
    with pytest.warns(DeprecationWarning):
        old = _stdlib_pack(dt)

    assert new.replace(" ", "") == old.replace(" ", "")


def test_json_packer_non_str_keys_match_stdlib_output() -> None:
    value = {2: "a", 1.5: "b", False: "c", None: "d"}
    assert json_packer(value).replace(" ", "") == _stdlib_pack(value).replace(" ", "")


def test_json_packer_nan_with_non_str_keys_becomes_null() -> None:
    """e.g. pandas `df.to_dict()` with an integer index and missing values."""
    packed = json_packer({"x": {0: 1.0, 1: float("nan")}})
    assert json.loads(packed) == {"x": {"0": 1.0, "1": None}}


@pytest.mark.parametrize(
    "value",
    [
        2**64,  # int beyond orjson's 64-bit range
        "\ud800",  # lone surrogate
    ],
    ids=["big_int", "lone_surrogate"],
)
def test_json_packer_falls_back_to_stdlib_for_values_orjson_rejects(
    value: object,
) -> None:
    """orjson rejects these even though stdlib json accepts them; the packer
    must fall back and produce the same output as before."""
    new = json_packer(value)
    old = _stdlib_pack(value)
    assert new == old


def test_json_packer_nan_and_inf_become_null() -> None:
    """Unlike the old stdlib-only packer (allow_nan=False raised ValueError),
    the orjson path encodes non-finite floats as JSON null, matching Jupyter's
    behavior when orjson is installed."""
    packed = json_packer({"a": float("nan"), "b": float("inf"), "c": float("-inf")})
    assert json.loads(packed) == {"a": None, "b": None, "c": None}
