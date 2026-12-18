import decimal
import importlib
import json
import sys
from datetime import date, datetime, timedelta, timezone

import meteorjson
import numpy as np
import orjson
import pytest
import shinywidgets._serialization as ser
from jupyter_client.session import orjson_packer as jupyter_packer
from shiny.types import JsonFragment
from shinywidgets._serialization import json_default, json_packer


def _stdlib_pack(obj: object) -> str:
    """The stdlib fallback inside json_packer."""
    return json.dumps(obj, default=json_default, allow_nan=False)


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
    assert json_default(b"hi") == "aGk="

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
        datetime(2020, 1, 2, 3, 4, 5),
        datetime(2020, 1, 2, 3, 4, 5, 123456, tzinfo=timezone.utc),
        datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone(timedelta(hours=5))),
        date(2020, 1, 2),
        b"hi",
        np.float64(1.5),
        np.int64(7),
        (1, 2, 3),
        {"a": [1.5, None, "x"], "b": {"c": True}},
        {"a": float("nan"), "b": float("inf")},
    ],
    ids=[
        "datetime_naive",
        "datetime_utc",
        "datetime_offset",
        "date",
        "bytes",
        "np.float64",
        "np.int64",
        "tuple",
        "nested",
        "non_finite",
    ],
)
def test_json_packer_matches_jupyter(value: object) -> None:
    # jupyter_packer is jupyter_client's own orjson-based packer (its wire format,
    # not ours); comparing against it, rather than reimplementing it with
    # meteorjson, is what actually proves our output matches what a Jupyter
    # kernel would send.
    assert json_packer(value) == jupyter_packer(value).decode()


def test_json_packer_naive_datetime_is_utc() -> None:
    assert json_packer(datetime(2020, 1, 2, 3, 4, 5)) == '"2020-01-02T03:04:05Z"'


def test_json_packer_encodes_decimal_unlike_jupyter() -> None:
    """Jupyter can't serialize Decimal; we send it as a float (#138)."""
    assert json_packer(decimal.Decimal("1.5")) == "1.5"


@pytest.mark.parametrize(
    "value",
    [
        {1: "a"},  # non-str dict key
        2**64,  # int beyond meteorjson's 64-bit range
        "\ud800",  # lone surrogate
    ],
    ids=["non_str_key", "big_int", "lone_surrogate"],
)
def test_json_packer_falls_back_to_stdlib_for_values_meteorjson_rejects(
    value: object,
) -> None:
    """meteorjson rejects these even though stdlib json accepts them; the packer
    must fall back and produce the same output as before."""
    new = json_packer(value)
    old = _stdlib_pack(value)
    assert new == old


@pytest.mark.parametrize(
    "value",
    [{1: "é"}, 2**64, "a\ud800b"],
    ids=["non_str_key", "big_int", "lone_surrogate"],
)
def test_json_packer_fallback_output_embeds_as_fragment(value: object) -> None:
    """Comm messages are sent as a JsonFragment, which must be valid UTF-8."""
    packed = json_packer(value)
    embedded = JsonFragment.from_python([JsonFragment(packed)])
    assert json.loads(embedded.to_bytes()) == [json.loads(packed)]


def test_json_packer_nan_and_inf_become_null() -> None:
    packed = json_packer({"a": float("nan"), "b": float("inf"), "c": float("-inf")})
    assert json.loads(packed) == {"a": None, "b": None, "c": None}


def test_json_packer_encodes_numpy_bool_unlike_jupyter() -> None:
    # np.bool_ isn't a numbers.Integral, so Jupyter's packer raises on it
    assert json_packer({"a": np.bool_(True), "b": np.bool_(False)}) == (
        '{"a":true,"b":false}'
    )
    assert json_default(np.bool_(True)) is True


def test_uses_meteorjson() -> None:
    assert ser.jsonlib is meteorjson


def test_uses_pyodides_bundled_orjson_on_emscripten(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "platform", "emscripten")
    try:
        assert importlib.reload(ser).jsonlib is orjson
    finally:
        monkeypatch.undo()
        importlib.reload(ser)
