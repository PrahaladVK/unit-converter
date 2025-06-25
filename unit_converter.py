import tkinter as tk
from tkinter import ttk, messagebox
import requests
import pyperclip

LENGTH_UNITS = {'Meter (m)': 1.0, 'Centimeter (cm)': 0.01, 'Millimeter (mm)': 0.001, 'Kilometer (km)': 1000.0, 'Inch (in)': 0.0254, 'Foot (ft)': 0.3048, 'Yard (yd)': 0.9144, 'Mile (mi)': 1609.34}
WEIGHT_UNITS = {'Kilogram (kg)': 1.0, 'Gram (g)': 0.001, 'Milligram (mg)': 0.000001, 'Pound (lb)': 0.453592, 'Ounce (oz)': 0.0283495}
TEMP_UNITS = ['Celsius (C)', 'Fahrenheit (F)', 'Kelvin (K)']
STORAGE_UNITS = {'Byte (B)': 1.0, 'Kilobyte (KB)': 1024.0, 'Megabyte (MB)': 1024.0**2, 'Gigabyte (GB)': 1024.0**3, 'Terabyte (TB)': 1024.0**4}
TIME_UNITS = {'Second (s)': 1.0, 'Minute (min)': 60.0, 'Hour (h)': 3600.0, 'Day (d)': 86400.0, 'Week (wk)': 604800.0, 'Month (mo,30d)': 2592000.0, 'Year (yr)': 31536000.0}
SPEED_UNITS = {'m/s': 1.0, 'km/h': 0.277778, 'mph': 0.44704, 'ft/s': 0.3048, 'knot': 0.514444}
AREA_UNITS = {'sq.m (m²)': 1.0, 'sq.km (km²)': 1e6, 'sq.cm (cm²)': 0.0001, 'sq.mm (mm²)': 0.000001, 'sq.ft (ft²)': 0.092903, 'sq.in (in²)': 0.00064516, 'sq.yd (yd²)': 0.836127, 'acre': 4046.86, 'hectare': 10000}
CURRENCY_UNITS = ["USD", "EUR", "INR", "GBP", "JPY", "AUD", "CAD", "CHF", "CNY", "SGD", "HKD"]

CATEGORIES = {
    "Length": LENGTH_UNITS,
    "Weight": WEIGHT_UNITS,
    "Temperature": TEMP_UNITS,
    "Storage": STORAGE_UNITS,
    "Time": TIME_UNITS,
    "Speed": SPEED_UNITS,
    "Area": AREA_UNITS,
    "Currency": CURRENCY_UNITS
}

def convert_length(val, from_unit, to_unit):
    return val * LENGTH_UNITS[from_unit] / LENGTH_UNITS[to_unit]
def convert_weight(val, from_unit, to_unit):
    return val * WEIGHT_UNITS[from_unit] / WEIGHT_UNITS[to_unit]
def convert_storage(val, from_unit, to_unit):
    return val * STORAGE_UNITS[from_unit] / STORAGE_UNITS[to_unit]
def convert_time(val, from_unit, to_unit):
    return val * TIME_UNITS[from_unit] / TIME_UNITS[to_unit]
def convert_speed(val, from_unit, to_unit):
    return val * SPEED_UNITS[from_unit] / SPEED_UNITS[to_unit]
def convert_area(val, from_unit, to_unit):
    return val * AREA_UNITS[from_unit] / AREA_UNITS[to_unit]
def convert_temp(val, from_unit, to_unit):
    if from_unit == to_unit:
        return val
    if from_unit == 'Fahrenheit (F)':
        val = (val - 32) * 5 / 9
    elif from_unit == 'Kelvin (K)':
        val = val - 273.15
    if to_unit == 'Fahrenheit (F)':
        return val * 9 / 5 + 32
    elif to_unit == 'Kelvin (K)':
        return val + 273.15
    return val

def convert_currency(val, from_cur, to_cur):
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_cur}"
        response = requests.get(url, timeout=5)
        rates = response.json()["rates"]
        rate = rates[to_cur]
        return val * rate
    except Exception:
        raise Exception("Currency conversion failed. (Check internet connection.)")

class UnitConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🌈 Unit & Currency Converter")
        self.geometry("620x720")
        self.configure(bg="#191d2b")
        self.resizable(False, False)
        self.recent_conversions = []
        self.status_message = tk.StringVar()
        self.after_id = None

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
        style.configure("TLabel", font=("Segoe UI", 15), background="#191d2b", foreground=self.fg_main)
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), background="#191d2b", foreground=self.fg_accent)
        style.configure("Result.TLabel", font=("Segoe UI", 20, "bold"), background="#191d2b", foreground=self.fg_result)
        style.configure("Label.TLabel", font=("Segoe UI", 15, "bold"), background="#191d2b", foreground=self.fg_label)
        style.configure("Err.TLabel", font=("Segoe UI", 15, "bold"), background="#191d2b", foreground=self.fg_error)
        style.configure("TButton", font=("Segoe UI", 16, "bold"),
                        background=self.bg_button, foreground=self.fg_button, padding=8, borderwidth=0)
        style.map("TButton",
            background=[('active', self.bg_active), ('pressed', self.bg_active)],
            foreground=[('active', self.fg_main)]
        )
        style.configure("TCombobox", font=("Segoe UI", 16), fieldbackground="#F1F5F9",
                        background="#F1F5F9", foreground="#1e293b", selectforeground="#111827")

        self.create_widgets()
        self.update_units()
        self.val_entry.focus()
        self.bind('<Return>', lambda e: self.do_convert())
        self.bind('<Control-c>', lambda e: self.copy_result())
        self.bind('<Control-l>', lambda e: self.clear_history())
        self.bind('<Escape>', lambda e: self.reset_all())

    def create_widgets(self):
        ttk.Label(self, text="🌈 Unit & Currency Converter", style="Title.TLabel").place(relx=0.5, y=36, anchor="center")

        ttk.Label(self, text="Category:", style="Label.TLabel").place(x=54, y=95)
        self.cat_var = tk.StringVar(value="Length")
        self.cat_cb = ttk.Combobox(self, textvariable=self.cat_var, values=list(CATEGORIES.keys()), width=18, state="readonly", style="TCombobox")
        self.cat_cb.place(x=200, y=95)
        self.cat_cb.bind("<<ComboboxSelected>>", lambda e: self.update_units())

        ttk.Label(self, text="From Unit:", style="Label.TLabel").place(x=54, y=163)
        self.from_var = tk.StringVar()
        self.from_cb = ttk.Combobox(self, textvariable=self.from_var, width=18, state="readonly", style="TCombobox")
        self.from_cb.place(x=200, y=163)
        self.from_cb.bind("<<ComboboxSelected>>", lambda e: self.auto_convert())

        ttk.Label(self, text="To Unit:", style="Label.TLabel").place(x=54, y=213)
        self.to_var = tk.StringVar()
        self.to_cb = ttk.Combobox(self, textvariable=self.to_var, width=18, state="readonly", style="TCombobox")
        self.to_cb.place(x=200, y=213)
        self.to_cb.bind("<<ComboboxSelected>>", lambda e: self.auto_convert())

        swap_btn = ttk.Button(self, text="⇄ Swap", command=self.swap_units)
        swap_btn.place(x=440, y=188, width=110, height=44)

        ttk.Label(self, text="Value:", style="Label.TLabel").place(x=54, y=270)
        self.val_var = tk.StringVar()
        self.val_entry = tk.Entry(self, width=22, font=("Segoe UI", 18, "bold"),
                                   fg="#191d2b", bg="#fff", insertbackground="#4f46e5", relief="solid", bd=3,
                                   textvariable=self.val_var)
        self.val_entry.place(x=200, y=270, height=46)
        self.val_entry.bind("<KeyRelease>", lambda e: self.auto_convert())

        self.result_lbl = ttk.Label(self, text="Result:", style="Label.TLabel")
        self.result_lbl.place(x=54, y=348)
        self.result_val = ttk.Label(self, text="", style="Result.TLabel")
        self.result_val.place(x=200, y=348)

        self.error_val = ttk.Label(self, text="", style="Err.TLabel")
        self.error_val.place(x=200, y=384)

        convert_btn = ttk.Button(self, text="🚀 Convert", command=self.do_convert)
        convert_btn.place(x=200, y=425, width=135, height=50)

        copy_btn = ttk.Button(self, text="📋 Copy Result", command=self.copy_result)
        copy_btn.place(x=345, y=425, width=175, height=50)

        clearh_btn = ttk.Button(self, text="🗑️ Clear History", command=self.clear_history)
        clearh_btn.place(x=200, y=490, width=170, height=43)

        reset_btn = ttk.Button(self, text="🔄 Reset All", command=self.reset_all)
        reset_btn.place(x=380, y=490, width=140, height=43)

        ttk.Label(self, text="Recent Conversions:", style="Label.TLabel").place(x=54, y=555)

        self.history_box = tk.Listbox(self, width=68, height=6, font=("Segoe UI", 16, "bold"),
                                      bg=self.bg_listbox, fg=self.fg_listbox, selectbackground="#6366f1",
                                      selectforeground="#fff", borderwidth=2, highlightthickness=2, relief="solid")
        self.history_box.place(x=54, y=590)

        self.status = ttk.Label(self, textvariable=self.status_message, font=("Segoe UI", 14, "italic"),
                                background="#191d2b", foreground=self.fg_status, anchor="center")
        self.status.place(relx=0.5, rely=0.987, anchor="s", width=620)

    def update_units(self):
        cat = self.cat_var.get()
        if cat == "Temperature":
            units = TEMP_UNITS
        elif cat == "Currency":
            units = CURRENCY_UNITS
        else:
            units = list(CATEGORIES[cat].keys())
        self.from_cb['values'] = units
        self.to_cb['values'] = units
        self.from_var.set(units[0])
        self.to_var.set(units[1] if len(units) > 1 else units[0])
        self.auto_convert()

    def swap_units(self):
        from_unit, to_unit = self.from_var.get(), self.to_var.get()
        self.from_var.set(to_unit)
        self.to_var.set(from_unit)
        self.auto_convert()

    def do_convert(self, *_):
        cat = self.cat_var.get()
        self.error_val.config(text="")
        try:
            val = float(self.val_entry.get())
            from_unit = self.from_var.get()
            to_unit = self.to_var.get()
            if from_unit == "" or to_unit == "":
                self.show_error("Select units!")
                self.result_val.config(text="")
                return
            if cat == "Length":
                result = convert_length(val, from_unit, to_unit)
            elif cat == "Weight":
                result = convert_weight(val, from_unit, to_unit)
            elif cat == "Temperature":
                result = convert_temp(val, from_unit, to_unit)
            elif cat == "Storage":
                result = convert_storage(val, from_unit, to_unit)
            elif cat == "Time":
                result = convert_time(val, from_unit, to_unit)
            elif cat == "Speed":
                result = convert_speed(val, from_unit, to_unit)
            elif cat == "Area":
                result = convert_area(val, from_unit, to_unit)
            elif cat == "Currency":
                self.status_message.set("Fetching live exchange rate...")
                self.update_idletasks()
                result = convert_currency(val, from_unit, to_unit)
                self.status_message.set("Currency rates updated.")
            else:
                result = "Unsupported"
            if isinstance(result, float):
                result = round(result, 6)
            display_unit = to_unit.split("(")[0].strip() if cat != "Currency" else to_unit
            self.result_val.config(text=f"{result} {display_unit}")
            self.error_val.config(text="")
            self.save_history(val, from_unit, result, to_unit, cat)
        except ValueError:
            self.show_error("Please enter a valid number.")
            self.result_val.config(text="")
        except Exception as e:
            self.show_error(str(e))
            self.result_val.config(text="")

    def save_history(self, val, from_u, result, to_u, cat):
        entry = f"[{cat}] {val} {from_u.split('(')[0].strip()} → {result} {to_u.split('(')[0].strip()}"
        self.recent_conversions.insert(0, entry)
        self.history_box.delete(0, tk.END)
        for item in self.recent_conversions[:10]:
            self.history_box.insert(tk.END, item)

    def copy_result(self, *_):
        txt = self.result_val.cget("text")
        if txt.strip():
            try:
                pyperclip.copy(txt)
                self.set_status("Result copied to clipboard! (Ctrl+C)", ok=True)
            except Exception:
                self.clipboard_clear()
                self.clipboard_append(txt)
                self.set_status("Result copied (alt method)!", ok=True)

    def clear_history(self, *_):
        self.recent_conversions.clear()
        self.history_box.delete(0, tk.END)
        self.set_status("History cleared.", ok=True)

    def reset_all(self, *_):
        self.val_var.set("")
        self.result_val.config(text="")
        self.error_val.config(text="")
        self.update_units()
        self.val_entry.focus()
        self.set_status("Fields reset.", ok=True)

    def show_error(self, msg):
        self.error_val.config(text=msg)
        self.set_status(msg, ok=False)

    def set_status(self, msg, ok=True):
        if self.after_id:
            self.after_cancel(self.after_id)
        self.status_message.set(msg)
        color = self.fg_result if ok else self.fg_error
        self.status.config(foreground=color)
        self.after_id = self.after(4000, lambda: self.status_message.set(""))

    def auto_convert(self, *_):
        try:
            if self.val_var.get():
                self.do_convert()
            else:
                self.result_val.config(text="")
                self.error_val.config(text="")
        except:
            pass

if __name__ == "__main__":
    app = UnitConverterApp()
    app.mainloop()
