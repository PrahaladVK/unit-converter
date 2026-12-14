import os
import tkinter as tk

import pytest

import unit_converter


@pytest.fixture
def app():
    try:
        window = unit_converter.UnitConverterApp()
    except tk.TclError as error:  # no display
        pytest.skip(f"Tk isn't available: {error}")
    window.withdraw()
    window.rates = unit_converter.ExchangeRates(get=lambda url, timeout: FakeRates())
    yield window
    window.destroy()


class FakeRates:
    def raise_for_status(self):
        pass

    def json(self):
        return {"rates": {"USD": 1, "EUR": 0.5}}


def type_text(app, text):
    for character in text:
        app.val_var.set(app.val_var.get() + character)
        app.preview()


def test_typing_previews_without_filling_the_history(app):
    type_text(app, "123")
    assert app.result_val.cget("text") == "12300 Centimeter"
    assert app.history_box.size() == 0

    app.convert_and_save()
    assert app.history_box.get(0, "end") == ("[Length] 123 Meter → 12300 Centimeter",)

    app.convert_and_save()  # the same conversion again isn't repeated
    assert app.history_box.size() == 1


def test_half_typed_numbers_are_not_errors(app):
    type_text(app, "-")
    assert app.error_val.cget("text") == ""
    type_text(app, "x")
    assert app.error_val.cget("text") == "Please enter a valid number."


def test_history_keeps_the_last_ten(app):
    for number in range(15):
        app.val_var.set(str(number))
        app.convert_and_save()
    assert app.history_box.size() == 10
    assert app.history_box.get(0).startswith("[Length] 14 ")


def test_currency_is_fetched_in_the_background_and_then_saved(app):
    app.cat_var.set("Currency")
    app.update_units()
    app.val_var.set("10")
    app.convert_and_save()
    assert app.result_val.cget("text") == ""  # still downloading

    for _ in range(50):
        app.update()
        if app.history_box.size():
            break
        app.after(20)
    assert app.result_val.cget("text") == "5 EUR"
    assert app.history_box.get(0) == "[Currency] 10 USD → 5 EUR"


def test_reset_goes_back_to_the_first_category(app):
    app.cat_var.set("Weight")
    app.update_units()
    app.val_var.set("5")
    app.reset_all()
    assert app.cat_var.get() == "Length"
    assert app.val_var.get() == ""
    assert app.result_val.cget("text") == ""


@pytest.mark.skipif(os.name != "nt" and not os.environ.get("DISPLAY"), reason="needs a display")
def test_swap(app):
    app.val_var.set("1")
    app.swap_units()
    assert app.from_var.get() == "Centimeter (cm)"
    assert app.result_val.cget("text") == "0.01 Meter"
