"""Desktop unit and currency converter. Run it with: python unit_converter.py"""

import queue
import threading
import tkinter as tk
from tkinter import ttk

import pyperclip

from conversions import (
    CATEGORIES,
    ConversionError,
    ExchangeRates,
    convert,
    format_number,
    short_name,
    units_for,
)

# What someone may have typed so far on the way to a number.
PARTIAL_NUMBERS = {"", "-", "+", ".", "-.", "+."}
MAX_HISTORY = 10


class UnitConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🌈 Unit & Currency Converter")
        self.geometry("620x720")
        self.configure(bg="#191d2b")
        self.resizable(False, False)
        self.history = []
        self.status_message = tk.StringVar()
        self.status_after_id = None
        self.rates = ExchangeRates()
        self.fetching = set()  # base currencies being downloaded
        self.rate_results = queue.Queue()  # (base, error) from the download threads
        self.save_when_ready = False

        # --- Colors
        self.fg_main = "#FFFFFF"
        self.fg_accent = "#c7d2fe"
        self.fg_result = "#34d399"
        self.fg_label = "#fde68a"
        self.fg_error = "#f87171"
        self.fg_status = "#facc15"
        self.bg_entry = "#262b4a"
        self.bg_listbox = "#F9FAFB"  # light background for the listbox
        self.fg_listbox = "#181d2b"  # black/dark text for readability
        self.bg_button = "#6366f1"
        self.fg_button = "#fff"
        self.bg_active = "#7dd3fc"

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "TLabel",
            font=("Segoe UI", 15),
            background="#191d2b",
            foreground=self.fg_main,
        )
        style.configure(
            "Title.TLabel",
            font=("Segoe UI", 23, "bold"),
            background="#191d2b",
            foreground=self.fg_accent,
        )
        style.configure(
            "Result.TLabel",
            font=("Segoe UI", 20, "bold"),
            background="#191d2b",
            foreground=self.fg_result,
        )
        style.configure(
            "Label.TLabel",
            font=("Segoe UI", 15, "bold"),
            background="#191d2b",
            foreground=self.fg_label,
        )
        style.configure(
            "Err.TLabel",
            font=("Segoe UI", 15, "bold"),
            background="#191d2b",
            foreground=self.fg_error,
        )
        style.configure(
            "TButton",
            font=("Segoe UI", 16, "bold"),
            background=self.bg_button,
            foreground=self.fg_button,
            padding=8,
            borderwidth=0,
        )
        style.map(
            "TButton",
            background=[("active", self.bg_active), ("pressed", self.bg_active)],
            foreground=[("active", self.fg_main)],
        )
        style.configure(
            "TCombobox",
            font=("Segoe UI", 16),
            fieldbackground="#F1F5F9",
            background="#F1F5F9",
            foreground="#1e293b",
            selectforeground="#111827",
        )

        self.create_widgets()
        self.update_units()
        self.val_entry.focus()
        self.bind("<Return>", lambda e: self.convert_and_save())
        self.bind("<Control-c>", self.copy_shortcut)
        self.bind("<Control-l>", lambda e: self.clear_history())
        self.bind("<Escape>", lambda e: self.reset_all())
        self.check_rate_results()

    def create_widgets(self):
        ttk.Label(self, text="🌈 Unit & Currency Converter", style="Title.TLabel").place(
            relx=0.5, y=36, anchor="center"
        )

        ttk.Label(self, text="Category:", style="Label.TLabel").place(x=54, y=95)
        self.cat_var = tk.StringVar(value="Length")
        self.cat_cb = ttk.Combobox(
            self,
            textvariable=self.cat_var,
            values=CATEGORIES,
            width=18,
            state="readonly",
            style="TCombobox",
        )
        self.cat_cb.place(x=200, y=95)
        self.cat_cb.bind("<<ComboboxSelected>>", lambda e: self.update_units())

        ttk.Label(self, text="From Unit:", style="Label.TLabel").place(x=54, y=163)
        self.from_var = tk.StringVar()
        self.from_cb = ttk.Combobox(
            self,
            textvariable=self.from_var,
            width=18,
            state="readonly",
            style="TCombobox",
        )
        self.from_cb.place(x=200, y=163)
        self.from_cb.bind("<<ComboboxSelected>>", lambda e: self.preview())

        ttk.Label(self, text="To Unit:", style="Label.TLabel").place(x=54, y=213)
        self.to_var = tk.StringVar()
        self.to_cb = ttk.Combobox(
            self,
            textvariable=self.to_var,
            width=18,
            state="readonly",
            style="TCombobox",
        )
        self.to_cb.place(x=200, y=213)
        self.to_cb.bind("<<ComboboxSelected>>", lambda e: self.preview())

        swap_btn = ttk.Button(self, text="⇄ Swap", command=self.swap_units)
        swap_btn.place(x=440, y=188, width=110, height=44)

        ttk.Label(self, text="Value:", style="Label.TLabel").place(x=54, y=270)
        self.val_var = tk.StringVar()
        self.val_entry = tk.Entry(
            self,
            width=22,
            font=("Segoe UI", 18, "bold"),
            fg="#191d2b",
            bg="#fff",
            insertbackground="#4f46e5",
            relief="solid",
            bd=3,
            textvariable=self.val_var,
        )
        self.val_entry.place(x=200, y=270, height=46)
        self.val_entry.bind("<KeyRelease>", lambda e: self.preview())

        self.result_lbl = ttk.Label(self, text="Result:", style="Label.TLabel")
        self.result_lbl.place(x=54, y=348)
        self.result_val = ttk.Label(self, text="", style="Result.TLabel")
        self.result_val.place(x=200, y=348)

        self.error_val = ttk.Label(self, text="", style="Err.TLabel")
        self.error_val.place(x=200, y=384)

        convert_btn = ttk.Button(self, text="🚀 Convert", command=self.convert_and_save)
        convert_btn.place(x=200, y=425, width=135, height=50)

        copy_btn = ttk.Button(self, text="📋 Copy Result", command=self.copy_result)
        copy_btn.place(x=345, y=425, width=175, height=50)

        clearh_btn = ttk.Button(self, text="🗑️ Clear History", command=self.clear_history)
        clearh_btn.place(x=200, y=490, width=170, height=43)

        reset_btn = ttk.Button(self, text="🔄 Reset All", command=self.reset_all)
        reset_btn.place(x=380, y=490, width=140, height=43)

        ttk.Label(self, text="Recent Conversions:", style="Label.TLabel").place(x=54, y=555)

        self.history_box = tk.Listbox(
            self,
            width=42,
            height=5,
            font=("Segoe UI", 14, "bold"),
            bg=self.bg_listbox,
            fg=self.fg_listbox,
            selectbackground="#6366f1",
            selectforeground="#fff",
            borderwidth=2,
            highlightthickness=2,
            relief="solid",
        )
        self.history_box.place(x=54, y=590)

        self.status = ttk.Label(
            self,
            textvariable=self.status_message,
            font=("Segoe UI", 14, "italic"),
            background="#191d2b",
            foreground=self.fg_status,
            anchor="center",
        )
        self.status.place(relx=0.5, rely=0.987, anchor="s", width=620)

    def update_units(self):
        units = units_for(self.cat_var.get())
        self.from_cb["values"] = units
        self.to_cb["values"] = units
        self.from_var.set(units[0])
        self.to_var.set(units[1])
        self.preview()

    def swap_units(self):
        from_unit, to_unit = self.from_var.get(), self.to_var.get()
        self.from_var.set(to_unit)
        self.to_var.set(from_unit)
        self.preview()

    def calculate(self):
        """The result for the current input as (value, text), or None if there's nothing to show yet.

        Shows an error for input that isn't a number. For currency, starts
        downloading the rates if they aren't cached yet, and returns None until
        they arrive.
        """
        self.error_val.config(text="")
        text = self.val_var.get().strip()
        if text in PARTIAL_NUMBERS:
            self.result_val.config(text="")
            return None
        try:
            value = float(text)
        except ValueError:
            self.show_error("Please enter a valid number.")
            self.result_val.config(text="")
            return None

        category, from_unit, to_unit = (
            self.cat_var.get(),
            self.from_var.get(),
            self.to_var.get(),
        )
        try:
            if category == "Currency":
                if self.rates.cached(from_unit) is None:
                    self.start_fetching(from_unit)
                    self.result_val.config(text="")
                    return None
                result = self.rates.convert(value, from_unit, to_unit)
                unit = to_unit
            else:
                result = convert(category, value, from_unit, to_unit)
                unit = short_name(to_unit)
        except ConversionError as error:
            self.show_error(str(error))
            self.result_val.config(text="")
            return None

        self.result_val.config(text=f"{format_number(result)} {unit}")
        return value, result

    def preview(self):
        """Shows the result while typing, without adding it to the history."""
        self.calculate()

    def convert_and_save(self):
        calculated = self.calculate()
        if calculated:
            self.save_history(*calculated)
        else:
            # A currency result is saved once its rates arrive.
            self.save_when_ready = self.cat_var.get() == "Currency"

    def start_fetching(self, base):
        if base in self.fetching:
            return
        self.fetching.add(base)
        self.status_message.set(f"Getting {base} exchange rates...")
        threading.Thread(target=self.fetch_rates, args=(base,), daemon=True).start()

    def fetch_rates(self, base):
        # Runs in a background thread, so the window doesn't freeze. Tk may only
        # be used from the main thread, so the result goes through a queue.
        try:
            self.rates.fetch(base)
            self.rate_results.put((base, None))
        except ConversionError as error:
            self.rate_results.put((base, error))

    def check_rate_results(self):
        while True:
            try:
                base, error = self.rate_results.get_nowait()
            except queue.Empty:
                break
            self.fetching.discard(base)
            if error:
                self.save_when_ready = False
                self.show_error(str(error))
            elif self.cat_var.get() == "Currency" and self.from_var.get() == base:
                self.set_status("Exchange rates updated.", ok=True)
                if self.save_when_ready:
                    self.save_when_ready = False
                    self.convert_and_save()
                else:
                    self.preview()
        self.after(100, self.check_rate_results)

    def save_history(self, value, result):
        category, from_unit, to_unit = (
            self.cat_var.get(),
            self.from_var.get(),
            self.to_var.get(),
        )
        entry = (
            f"[{category}] {format_number(value)} {short_name(from_unit)} → "
            f"{format_number(result)} {short_name(to_unit)}"
        )
        if self.history and self.history[0] == entry:
            return
        self.history.insert(0, entry)
        del self.history[MAX_HISTORY:]
        self.history_box.delete(0, tk.END)
        for item in self.history:
            self.history_box.insert(tk.END, item)

    def copy_shortcut(self, event):
        # Ctrl+C copies selected text in the value box as usual; otherwise it copies the result.
        if self.val_entry.selection_present():
            return
        self.copy_result()

    def copy_result(self):
        text = self.result_val.cget("text").strip()
        if not text:
            return
        try:
            pyperclip.copy(text)
        except pyperclip.PyperclipException:
            self.clipboard_clear()
            self.clipboard_append(text)
        self.set_status("Result copied to the clipboard.", ok=True)

    def clear_history(self):
        self.history.clear()
        self.history_box.delete(0, tk.END)
        self.set_status("History cleared.", ok=True)

    def reset_all(self):
        self.val_var.set("")
        self.cat_var.set(CATEGORIES[0])
        self.update_units()
        self.val_entry.focus()
        self.set_status("Fields reset.", ok=True)

    def show_error(self, message):
        self.error_val.config(text=message)
        self.set_status(message, ok=False)

    def set_status(self, message, ok=True):
        if self.status_after_id:
            self.after_cancel(self.status_after_id)
        self.status_message.set(message)
        self.status.config(foreground=self.fg_result if ok else self.fg_error)
        self.status_after_id = self.after(4000, lambda: self.status_message.set(""))


if __name__ == "__main__":
    UnitConverterApp().mainloop()
