"""Unit and currency conversions, with no user interface."""

import time

import requests

# How many base units (metre, kilogram, byte, second, m/s, m²) one of each unit is.
# Length, weight and area use the exact international definitions.
LINEAR_UNITS = {
    "Length": {
        "Meter (m)": 1.0,
        "Centimeter (cm)": 0.01,
        "Millimeter (mm)": 0.001,
        "Kilometer (km)": 1000.0,
        "Inch (in)": 0.0254,
        "Foot (ft)": 0.3048,
        "Yard (yd)": 0.9144,
        "Mile (mi)": 1609.344,
    },
    "Weight": {
        "Kilogram (kg)": 1.0,
        "Gram (g)": 0.001,
        "Milligram (mg)": 0.000001,
        "Pound (lb)": 0.45359237,
        "Ounce (oz)": 0.028349523125,
    },
    "Storage": {
        "Byte (B)": 1.0,
        "Kilobyte (KB)": 1024.0,
        "Megabyte (MB)": 1024.0**2,
        "Gigabyte (GB)": 1024.0**3,
        "Terabyte (TB)": 1024.0**4,
    },
    "Time": {
        "Second (s)": 1.0,
        "Minute (min)": 60.0,
        "Hour (h)": 3600.0,
        "Day (d)": 86400.0,
        "Week (wk)": 604800.0,
        "Month (30 days)": 2592000.0,
        "Year (365 days)": 31536000.0,
    },
    "Speed": {
        "m/s": 1.0,
        "km/h": 1000 / 3600,
        "mph": 0.44704,
        "ft/s": 0.3048,
        "knot": 1852 / 3600,
    },
    "Area": {
        "sq.m (m²)": 1.0,
        "sq.km (km²)": 1e6,
        "sq.cm (cm²)": 0.0001,
        "sq.mm (mm²)": 0.000001,
        "sq.ft (ft²)": 0.09290304,
        "sq.in (in²)": 0.00064516,
        "sq.yd (yd²)": 0.83612736,
        "acre": 4046.8564224,
        "hectare": 10000.0,
    },
}

TEMPERATURE_UNITS = ["Celsius (C)", "Fahrenheit (F)", "Kelvin (K)"]
CURRENCIES = [
    "USD",
    "EUR",
    "INR",
    "GBP",
    "JPY",
    "AUD",
    "CAD",
    "CHF",
    "CNY",
    "SGD",
    "HKD",
]

CATEGORIES = [*LINEAR_UNITS, "Temperature", "Currency"]
ABSOLUTE_ZERO_C = -273.15


class ConversionError(Exception):
    """A conversion that can't be done, with a message for the user."""


def units_for(category):
    if category in LINEAR_UNITS:
        return list(LINEAR_UNITS[category])
    if category == "Temperature":
        return list(TEMPERATURE_UNITS)
    if category == "Currency":
        return list(CURRENCIES)
    raise ValueError(f"Unknown category: {category}")


def to_celsius(value, unit):
    if unit == "Fahrenheit (F)":
        return (value - 32) * 5 / 9
    if unit == "Kelvin (K)":
        return value + ABSOLUTE_ZERO_C
    return value


def from_celsius(value, unit):
    if unit == "Fahrenheit (F)":
        return value * 9 / 5 + 32
    if unit == "Kelvin (K)":
        return value - ABSOLUTE_ZERO_C
    return value


def convert_temperature(value, from_unit, to_unit):
    celsius = to_celsius(value, from_unit)
    if celsius < ABSOLUTE_ZERO_C - 1e-9:
        raise ConversionError("That's below absolute zero.")
    return from_celsius(celsius, to_unit)


def convert(category, value, from_unit, to_unit):
    """Converts a value between two units of a category other than currency."""
    if category == "Temperature":
        return convert_temperature(value, from_unit, to_unit)
    units = LINEAR_UNITS[category]
    return value * units[from_unit] / units[to_unit]


def format_number(value):
    """Up to 10 significant digits, without trailing zeros, so tiny and huge results still show."""
    if value == 0:
        return "0"
    return f"{value:.10g}"


def short_name(unit):
    """ "Meter (m)" -> "Meter"."""
    return unit.split("(")[0].strip()


class ExchangeRates:
    """Live exchange rates, downloaded at most once an hour per base currency."""

    URL = "https://api.exchangerate-api.com/v4/latest/{base}"
    MAX_AGE_SECONDS = 3600
    TIMEOUT_SECONDS = 10

    def __init__(self, get=requests.get, clock=time.monotonic):
        self._get = get
        self._clock = clock
        self._cache = {}  # base -> (fetched_at, rates)

    def cached(self, base):
        """The rates for a base currency if they're fresh enough, otherwise None."""
        entry = self._cache.get(base)
        if entry and self._clock() - entry[0] < self.MAX_AGE_SECONDS:
            return entry[1]
        return None

    def fetch(self, base):
        """Downloads the rates for a base currency. Raises ConversionError if that fails."""
        try:
            response = self._get(self.URL.format(base=base), timeout=self.TIMEOUT_SECONDS)
            response.raise_for_status()
            rates = response.json()["rates"]
        except (requests.RequestException, ValueError, KeyError) as error:
            raise ConversionError("Couldn't get exchange rates. Check your internet connection.") from error
        self._cache[base] = (self._clock(), rates)
        return rates

    def convert(self, value, from_currency, to_currency):
        rates = self.cached(from_currency) or self.fetch(from_currency)
        if to_currency not in rates:
            raise ConversionError(f"No exchange rate for {to_currency}.")
        return value * rates[to_currency]
