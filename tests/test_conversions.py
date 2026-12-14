import pytest
import requests

from conversions import (
    CATEGORIES,
    LINEAR_UNITS,
    ConversionError,
    ExchangeRates,
    convert,
    format_number,
    short_name,
    units_for,
)


@pytest.mark.parametrize(
    ("category", "value", "from_unit", "to_unit", "expected"),
    [
        ("Length", 1, "Mile (mi)", "Kilometer (km)", 1.609344),
        ("Length", 12, "Inch (in)", "Foot (ft)", 1),
        ("Weight", 1, "Pound (lb)", "Gram (g)", 453.59237),
        ("Weight", 16, "Ounce (oz)", "Pound (lb)", 1),
        ("Speed", 3.6, "km/h", "m/s", 1),
        ("Speed", 1, "knot", "km/h", 1.852),
        ("Area", 1, "acre", "sq.ft (ft²)", 43560),
        ("Storage", 1, "Gigabyte (GB)", "Megabyte (MB)", 1024),
        ("Time", 1, "Week (wk)", "Day (d)", 7),
        ("Temperature", 100, "Celsius (C)", "Fahrenheit (F)", 212),
        ("Temperature", 32, "Fahrenheit (F)", "Kelvin (K)", 273.15),
        ("Temperature", 0, "Kelvin (K)", "Celsius (C)", -273.15),
    ],
)
def test_convert(category, value, from_unit, to_unit, expected):
    assert convert(category, value, from_unit, to_unit) == pytest.approx(expected)


@pytest.mark.parametrize("category", list(LINEAR_UNITS) + ["Temperature"])
def test_round_trip(category):
    units = units_for(category)
    for unit in units:
        there = convert(category, 42.5, units[0], unit)
        assert convert(category, there, unit, units[0]) == pytest.approx(42.5)


def test_below_absolute_zero_is_an_error():
    with pytest.raises(ConversionError):
        convert("Temperature", -500, "Celsius (C)", "Kelvin (K)")
    with pytest.raises(ConversionError):
        convert("Temperature", -1, "Kelvin (K)", "Celsius (C)")


def test_every_category_has_at_least_two_units():
    for category in CATEGORIES:
        assert len(units_for(category)) >= 2


def test_format_number_keeps_tiny_and_huge_values():
    assert format_number(convert("Storage", 1, "Byte (B)", "Terabyte (TB)")) == "9.094947018e-13"
    assert format_number(12300.0) == "12300"
    assert format_number(0.1 + 0.2) == "0.3"
    assert format_number(0) == "0"


def test_short_name():
    assert short_name("Meter (m)") == "Meter"
    assert short_name("km/h") == "km/h"


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError(str(self.status))

    def json(self):
        return self.payload


class FakeGet:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def __call__(self, url, timeout):
        self.calls.append(url)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_rates_are_cached_for_an_hour():
    get = FakeGet(FakeResponse({"rates": {"EUR": 0.5, "USD": 1}}))
    clock = Clock()
    rates = ExchangeRates(get=get, clock=clock)

    assert rates.cached("USD") is None
    assert rates.convert(10, "USD", "EUR") == 5
    assert rates.convert(4, "USD", "EUR") == 2
    assert len(get.calls) == 1
    assert get.calls[0].endswith("/USD")

    clock.now = 3601
    assert rates.cached("USD") is None
    rates.convert(1, "USD", "EUR")
    assert len(get.calls) == 2


@pytest.mark.parametrize(
    "response",
    [
        requests.ConnectionError("offline"),
        FakeResponse({}, status=500),
        FakeResponse({"no": "rates"}),
    ],
)
def test_rate_download_failures_give_a_readable_error(response):
    rates = ExchangeRates(get=FakeGet(response))
    with pytest.raises(ConversionError, match="internet"):
        rates.convert(1, "USD", "EUR")


def test_missing_currency_is_an_error():
    rates = ExchangeRates(get=FakeGet(FakeResponse({"rates": {"EUR": 0.5}})))
    with pytest.raises(ConversionError, match="INR"):
        rates.convert(1, "USD", "INR")
