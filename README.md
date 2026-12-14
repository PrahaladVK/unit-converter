# Unit Converter

A small desktop app, written in Python with Tkinter, for converting length, weight, temperature, storage, time, speed, area and currency.

The result updates as you type. Press Enter or Convert to add it to the recent conversions list, which keeps the last 10. Currency uses live rates from [ExchangeRate-API](https://www.exchangerate-api.com/), downloaded in the background and kept for an hour, so it needs an internet connection.

Shortcuts: Enter converts, Ctrl+C copies the result (or the selected text in the value box), Ctrl+L clears the history, and Escape resets everything.

Length, weight and area use the exact international definitions (1 mile = 1.609344 km, 1 pound = 0.45359237 kg). Storage uses 1 KB = 1024 bytes, a month is 30 days and a year is 365 days.

## Running it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python unit_converter.py
```

## Building an .exe

```
pip install pyinstaller
pyinstaller unit_converter.spec
```

The program is written to `dist/unit_converter.exe`.

## Files

- `conversions.py`: the units, the conversions and the exchange rates, with no window
- `unit_converter.py`: the window
- `unit_converter.spec`: the PyInstaller build settings
- `tests/`: tests for the conversions and the window

## Checks

```
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
pytest
```

CI runs these on every push.

## License

[MIT](LICENSE)
