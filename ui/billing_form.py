from email.policy import default
import customtkinter as ctk
import datetime
import tkinter as tk
import tkinter.messagebox as messagebox
from tkcalendar import DateEntry
import json
import os
import sys
import subprocess

# Fallback for num2words since pip install is tricky offline
def num_to_words(n):
    if n == 0: return "Zero"
    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
    teens = ["Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    
    def convert(num):
        if num == 0: return ""
        elif num < 10: return units[int(num)]
        elif num < 20: return teens[int(num) - 10]
        elif num < 100: return tens[int(num // 10)] + (" " + units[int(num % 10)] if num % 10 != 0 else "")
        elif num < 1000: return units[int(num // 100)] + " Hundred" + (" and " + convert(num % 100) if num % 100 != 0 else "")
        elif num < 100000: return convert(num // 1000) + " Thousand" + (" " + convert(num % 1000) if num % 1000 != 0 else "")
        elif num < 10000000: return convert(num // 100000) + " Lakh" + (" " + convert(num % 100000) if num % 100000 != 0 else "")
        else: return convert(num // 10000000) + " Crore" + (" " + convert(num % 10000000) if num % 10000000 != 0 else "")
        
    int_part = int(n)
    frac_part = round((n - int_part) * 100)
    
    res = convert(int_part) + " Rupees"
    if frac_part > 0:
        res += " and " + convert(frac_part) + " Paise"
    return res + " Only."

# ══════════════════════════════════════════════════════════════════
#  Direct OS Print Sub-Engine
# ══════════════════════════════════════════════════════════════════
def print_pdf_directly(pdf_path):
    """Sends a PDF file straight to the default system printer without blocking."""
    if not os.path.exists(pdf_path):
        return
        
    try:
        if sys.platform.startswith('win32'):
            os.startfile(pdf_path, "print")
        elif sys.platform.startswith('darwin'):
            subprocess.Popen(["lp", pdf_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        else:
            subprocess.Popen(["lpr", pdf_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except Exception as e:
        messagebox.showerror("Printing Error", f"Could not connect to system printer: {e}")

# ══════════════════════════════════════════════════════════════════
#  Hidden Items Management (Persists removed dropdown items locally)
# ══════════════════════════════════════════════════════════════════
HIDDEN_ITEMS_FILE = "hidden_dropdown_items.json"

def load_hidden_items():
    if os.path.exists(HIDDEN_ITEMS_FILE):
        try:
            with open(HIDDEN_ITEMS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_hidden_item(combo_id, item):
    hidden = load_hidden_items()
    if combo_id not in hidden:
        hidden[combo_id] = []
    if item not in hidden[combo_id]:
        hidden[combo_id].append(item)
        try:
            with open(HIDDEN_ITEMS_FILE, "w") as f:
                json.dump(hidden, f)
        except Exception:
            pass

# ══════════════════════════════════════════════════════════════════
#  DeletableCombo — CTkComboBox replacement with ✕ per list item
# ══════════════════════════════════════════════════════════════════
class DeletableCombo(ctk.CTkFrame):
    """
    A ComboBox-like widget whose dropdown rows each carry a small ✕ button.
    Removing an item from the dropdown hides the entry.
    Automatically adjusts width to fit longest item and collapses on scroll.
    """

    def __init__(self, master, variable, values, width=140, command=None,
                 on_delete=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._var        = variable
        self._values     = list(values)          
        self._all_values = list(values)          
        self._command    = command
        self._on_delete  = on_delete
        self._width      = width
        self._popup      = None                  
        self._last_rooty = None                  

        self._entry = ctk.CTkEntry(self, textvariable=self._var, width=width - 30, height=32)
        self._entry.grid(row=0, column=0, sticky="w")

        self._btn = ctk.CTkButton(
            self, text="▾", width=28, height=32,
            fg_color=("#3B8ED0", "#1F6AA5"), hover_color=("#2977B5", "#194F82"),
            command=self._toggle_popup
        )
        self._btn.grid(row=0, column=1, sticky="w", padx=(1, 0))

        self._entry.bind("<KeyRelease>", self._on_key_release)
        self._entry.bind("<FocusIn>",    lambda e: self._open_popup())
        self._entry.bind("<Return>",     lambda e: self._close_popup())

    def get(self):
        return self._var.get()

    def set(self, value):
        self._var.set(value)

    def configure(self, **kwargs):
        if "values" in kwargs:
            new_vals = kwargs.pop("values")
            self._all_values = list(new_vals)
            self._values     = list(new_vals)
        if kwargs:
            super().configure(**kwargs)

    def _toggle_popup(self):
        if self._popup and self._popup.winfo_exists():
            self._close_popup()
        else:
            self._open_popup()

    def _open_popup(self):
        if self._popup and self._popup.winfo_exists():
            self._refresh_popup_rows()
            return

        self._popup = tk.Toplevel(self)
        self._popup.overrideredirect(True)
        self._popup.attributes("-topmost", True)
        self._popup.configure(bg="#cbd5e1") 

        self.update_idletasks()
        self._last_rooty = self.winfo_rooty()
        self._monitor_scroll()

        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        w = self._width + 10
        self._popup.geometry(f"{w}x1+{x}+{y}")   

        canvas = tk.Canvas(self._popup, bg="#ffffff", highlightthickness=0)
        scrollbar = tk.Scrollbar(self._popup, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        self._popup_inner = tk.Frame(canvas, bg="#ffffff")
        self._popup_window_id = canvas.create_window((0, 0), window=self._popup_inner, anchor="nw")

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self._canvas    = canvas
        self._scrollbar = scrollbar

        self._popup_inner.bind("<Configure>", self._on_inner_configure)
        self._refresh_popup_rows()

        self._popup.bind("<FocusOut>", self._on_popup_focus_out)
        self.winfo_toplevel().bind("<Button-1>", self._on_root_click, add="+")

    def _monitor_scroll(self):
        if not (self._popup and self._popup.winfo_exists()):
            return
        
        current_y = self.winfo_rooty()
        if hasattr(self, '_last_rooty') and self._last_rooty is not None and self._last_rooty != current_y:
            self._close_popup()
            return
            
        self._last_rooty = current_y
        self.after(50, self._monitor_scroll)

    def _on_inner_configure(self, event=None):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        inner_h = self._popup_inner.winfo_reqheight()
        inner_w = self._popup_inner.winfo_reqwidth()
        
        popup_h = min(inner_h, 220)
        w = max(self._width + 10, inner_w + 30)
        
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        self._popup.geometry(f"{w}x{max(popup_h, 1)}+{x}+{y}")

    def _refresh_popup_rows(self):
        for w in self._popup_inner.winfo_children():
            w.destroy()

        search = self._var.get().lower()
        shown = [v for v in self._all_values if search in v.lower()] if search else self._all_values

        if not shown:
            lbl = tk.Label(self._popup_inner, text="  No results", bg="#ffffff",
                           fg="#888888", font=("Segoe UI", 12), anchor="w")
            lbl.pack(fill="x", pady=2)
        else:
            for val in shown:
                self._make_row(val)

        self._popup_inner.update_idletasks()
        self._on_inner_configure()

    def _make_row(self, val):
        row_frame = tk.Frame(self._popup_inner, bg="#ffffff", cursor="hand2")
        row_frame.pack(fill="x", pady=1)

        lbl = tk.Label(
            row_frame, text=f"  {val}", bg="#ffffff", fg="#000000",
            font=("Segoe UI", 13), anchor="w"
        )
        lbl.pack(side="left", fill="x", expand=True, ipady=3)
        lbl.bind("<Button-1>", lambda e, v=val: self._select(v))
        lbl.bind("<Enter>",    lambda e, f=row_frame: f.configure(bg="#f1f5f9") or
                                                      [c.configure(bg="#f1f5f9") for c in f.winfo_children()])
        lbl.bind("<Leave>",    lambda e, f=row_frame: f.configure(bg="#ffffff") or
                                                      [c.configure(bg="#ffffff") for c in f.winfo_children()])

        if val.strip():
            x_btn = tk.Label(
                row_frame, text=" ✕ ", bg="#ffffff", fg="#e74c3c",
                font=("Segoe UI", 12, "bold"), cursor="hand2"
            )
            x_btn.pack(side="right", padx=2, ipady=3)
            x_btn.bind("<Button-1>", lambda e, v=val: self._delete_item(v))
            x_btn.bind("<Enter>",    lambda e, w=x_btn: w.configure(fg="#ff6b6b") or w.configure(bg="#f1f5f9"))
            x_btn.bind("<Leave>",    lambda e, w=x_btn: w.configure(fg="#e74c3c") or w.configure(bg="#ffffff"))

    def _select(self, val):
        self._var.set(val)
        self._close_popup()
        if self._command:
            self._command(val)

    def _delete_item(self, val):
        if val in self._all_values:
            self._all_values.remove(val)
        if val in self._values:
            self._values.remove(val)
            
        if self._var.get() == val:
            self._var.set("")
        if self._on_delete:
            self._on_delete(val)
        self._refresh_popup_rows()

    def _on_key_release(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        self._open_popup()
        self._refresh_popup_rows()

    def _close_popup(self):
        if self._popup and self._popup.winfo_exists():
            self.winfo_toplevel().unbind("<Button-1>")
            self._popup.destroy()
        self._popup = None

    def _on_popup_focus_out(self, event):
        self.after(150, self._close_popup)

    def _on_root_click(self, event):
        widget = event.widget
        if self._popup and self._popup.winfo_exists():
            try:
                if not (str(widget).startswith(str(self._popup)) or
                        str(widget).startswith(str(self))):
                    self._close_popup()
            except Exception:
                pass


# ══════════════════════════════════════════════════════════════════
#  BillingForm
# ══════════════════════════════════════════════════════════════════
class BillingForm(ctk.CTkFrame):
    def __init__(self, master, db, firm_name):
        super().__init__(master)
        self.db = db
        self.firm_name = firm_name

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        container = ctk.CTkScrollableFrame(self)
        container.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # ── Load reference data ──────────────────────────────────────
        self.buyers      = [""] + self.db.get_buyers()
        self.buyers_data = {}
        self._reload_buyers_data()

        self.brokers     = [""] + self.db.get_brokers()
        self.items_data  = {
            row['name']: {
                'hsn':      row['hsn_code'],
                'capacity': row['bag_capacity'],
                'brand':    row['brand_name'],
            }
            for row in self.db.get_items_master()
        }
        self.items_list  = [""] + list(self.items_data.keys())
        self.brands_list = [""] + self.db.get_brands()

        # Combo search state
        self.combo_boxes     = {}
        self.original_values = {}

        # Deal-date state
        self.deal_dates           = []
        self.extra_deal_date_rows = []

        # ── StringVars ──────────────────────────────────────────────
        today = datetime.date.today().strftime("%d%m%Y")

        self.date_var           = ctk.StringVar(value=today)
        self.party_var          = ctk.StringVar(value="")
        self.party_mobile_var   = ctk.StringVar(value="")
        self.city_var           = ctk.StringVar(value="")
        self.gstin_var          = ctk.StringVar(value="")
        self.extra_no_var       = ctk.StringVar(value="")

        self.items_list_data       = []
        self.current_item_var      = ctk.StringVar(value="")
        self.current_brand_var     = ctk.StringVar(value="")
        self.current_hsn_var       = ctk.StringVar(value="")
        self.current_bags_var      = ctk.StringVar(value="")
        self.current_capacity_var  = ctk.StringVar(value="")
        self.current_weight_var    = ctk.StringVar(value="0")
        self.current_rate_var      = ctk.StringVar(value="")
        self.current_amount_var    = ctk.StringVar(value="0")

        self.cgst_var              = ctk.StringVar(value="0")
        self.sgst_var              = ctk.StringVar(value="0")
        self.insurance_var         = ctk.StringVar(value="0")
        self.transport_charges_var = ctk.StringVar(value="0")
        self.transport_adv_var     = ctk.StringVar(value="0")
        self.total_var             = ctk.StringVar(value="0")
        self.total_words_var       = ctk.StringVar(value="Zero Rupees Only")

        self.truck_var         = ctk.StringVar(value="")
        self.transporter_var   = ctk.StringVar(value="")
        self.freight_rs_var    = ctk.StringVar(value="0")
        self.freight_adv_var   = ctk.StringVar(value="0")
        self.driver_var        = ctk.StringVar(value="")
        self.driver_mobile_var = ctk.StringVar(value="")
        self.dl_no_var         = ctk.StringVar(value="")

        self.broker_var        = ctk.StringVar(value="")
        self.broker_mobile_var = ctk.StringVar(value="")

        self._build_ui(container)

        # Trace callbacks
        self.current_bags_var.trace_add("write", self.calculate_current_item)
        self.current_capacity_var.trace_add("write", self.calculate_current_item)
        self.current_rate_var.trace_add("write", self.calculate_current_item)
        self.cgst_var.trace_add("write", self.calculate_totals)
        self.sgst_var.trace_add("write", self.calculate_totals)
        self.transport_charges_var.trace_add("write", self.calculate_totals)
        self.transport_toggle_var.trace_add("write", self.calculate_totals)

    # ────────────────────────────────────────────────────────────────
    # DATA HELPERS
    # ────────────────────────────────────────────────────────────────

    def _reload_buyers_data(self):
        self.buyers_data = {}
        for name in self.db.get_buyers():
            details = self.db.get_buyer_details(name)
            if details:
                self.buyers_data[name] = details

    def _get_preview_bill_no(self):
        from core.firm_manager import FirmManager
        cfg = FirmManager.get_firm_config(self.firm_name)
        try:
            start_no = int(cfg.get("start_bill_no", 1))
        except ValueError:
            start_no = 1
        return self.db.get_continuous_bill_serial(start_no)

    # ────────────────────────────────────────────────────────────────
    # UI BUILDER
    # ────────────────────────────────────────────────────────────────

    def _build_ui(self, parent):
        title_row = ctk.CTkFrame(parent, fg_color="transparent")
        title_row.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(10, 4))
        title_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(title_row, text="New Sale Invoice", font=("Arial", 26, "bold")).grid(
            row=0, column=0, sticky="w", padx=8)

        next_bill  = self._get_preview_bill_no()
        bill_badge = ctk.CTkFrame(title_row, fg_color="#fee2e2", corner_radius=8, 
                                  border_width=1, border_color="#fca5a5")
        bill_badge.grid(row=0, column=1, sticky="e", padx=8)

        ctk.CTkLabel(bill_badge, text="Current Bill No.: ", font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#ef4444").pack(side="left", padx=(10, 2), pady=6)
        self.bill_no_label = ctk.CTkLabel(
            bill_badge, text=str(next_bill), font=ctk.CTkFont(size=17, weight="bold"),
            text_color="#b91c1c"
        )
        self.bill_no_label.pack(side="left", padx=(0, 10), pady=6)

        row = 1

        self._make_date_picker(parent, "Bill Date", row, 0)
        self._make_deletable_combo(
            parent, "Buyer/Party", self.party_var, self.buyers,
            row, 2, "party", command=self.on_buyer_select
        )

        row += 1
        self._build_deal_date_area(parent, row)

        row += 1
        self._make_entry(parent, "Buyer Mobile", self.party_mobile_var, row, 0)
        self._make_entry(parent, "Address/City", self.city_var,         row, 2)

        row += 1
        self._make_entry(parent, "GSTIN No.", self.gstin_var,    row, 0)
        self._make_entry(parent, "No.",       self.extra_no_var, row, 2)

        row += 1
        ctk.CTkLabel(
            parent, text="- Item Details -", font=("", 18, "bold")
        ).grid(row=row, column=0, columnspan=4, pady=(15, 5))

        row += 1
        self._make_deletable_combo(
            parent, "Item Name", self.current_item_var, self.items_list,
            row, 0, "item", command=self.on_item_select
        )
        self._make_deletable_combo(
            parent, "Brand Name", self.current_brand_var, self.brands_list,
            row, 2, "brand"
        )

        row += 1
        self._make_entry(parent, "HSN Code",    self.current_hsn_var,  row, 0)
        self._make_entry(parent, "No. of Bags", self.current_bags_var, row, 2)

        row += 1
        self._make_deletable_combo(
            parent, "Bag Capacity (Kg)", self.current_capacity_var,
            ["30", "50"], row, 0, "capacity"
        )
        self._make_entry(parent, "Weight (Quintal)", self.current_weight_var, row, 2, state="disabled")

        row += 1
        self._make_entry(parent, "Rate (Rs/Quintal)", self.current_rate_var,   row, 0)
        self._make_entry(parent, "Amount (Rs)",        self.current_amount_var, row, 2, state="disabled")

        row += 1
        ctk.CTkButton(
            parent, text="Add Item", command=self.add_item, fg_color="green", width=100
        ).grid(row=row, column=1, sticky="w", padx=5, pady=5)
        ctk.CTkButton(
            parent, text="Remove Last Item", command=self.remove_last_item, fg_color="red", width=120
        ).grid(row=row, column=2, sticky="w", padx=5, pady=5)

        row += 1
        self.items_frame = ctk.CTkFrame(parent, corner_radius=6, fg_color="#f8fafc",
                                        border_width=1, border_color="#e2e8f0")
        self.items_frame.grid(row=row, column=0, columnspan=4, sticky="ew", padx=5, pady=10)
        self.update_items_display()

        row += 1
        ctk.CTkLabel(
            parent, text="- Taxes & Grand Total -", font=("", 18, "bold")
        ).grid(row=row, column=0, columnspan=4, pady=(15, 5))

        row += 1
        self._make_entry(parent, "CGST %", self.cgst_var, row, 0)
        self._make_entry(parent, "SGST %", self.sgst_var, row, 2)

        row += 1
        self._make_entry(parent, "Insurance Charge", self.insurance_var, row, 0, state="disabled")

        row += 1
        self._make_entry(
            parent, "Transport Charges (Paid by Customer)",
            self.transport_charges_var, row, 0, state="disabled"
        )
        self.transport_entry_widget = parent.grid_slaves(row=row, column=1)[0]
        self.transport_toggle_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            parent, text="Transport Charges (To be Paid by Customer)",
            variable=self.transport_toggle_var, command=self._toggle_transport
        ).grid(row=row, column=2, sticky="e", padx=5, pady=5)

        row += 1
        self._make_entry(parent, "Grand Total",    self.total_var,       row, 0, state="disabled")
        self._make_entry(parent, "Total In Words", self.total_words_var, row, 2, state="disabled", width=250)

        row += 1
        ctk.CTkLabel(
            parent, text="- Outward Dispatch -", font=("", 18, "bold")
        ).grid(row=row, column=0, columnspan=4, pady=(15, 5))

        row += 1
        self._make_entry(parent, "Truck No.",   self.truck_var,       row, 0)
        self._make_entry(parent, "Transporter", self.transporter_var, row, 2)

        row += 1
        self._make_entry(parent, "Freight (Paid by Manufacturer) Rs.", self.freight_rs_var,  row, 0)
        self._make_entry(parent, "Freight Advance",                     self.freight_adv_var, row, 2)

        row += 1
        self._make_entry(parent, "Driver",   self.driver_var, row, 0)
        self._make_entry(parent, "D.L. No.", self.dl_no_var,  row, 2)

        row += 1
        self._make_entry(parent, "Driver Mobile", self.driver_mobile_var, row, 0)
        self._make_deletable_combo(
            parent, "Broker", self.broker_var, self.brokers, row, 2, "broker"
        )

        row += 1
        ctk.CTkLabel(parent, text="").grid(row=row, column=0, columnspan=4, pady=(8, 15))

        row += 1
        self.payment_status_var = ctk.StringVar(value="Pending")
        ctk.CTkCheckBox(
            parent, text="Payment Received in Advance",
            variable=self.payment_status_var, onvalue="Paid", offvalue="Pending"
        ).grid(row=row, column=0, columnspan=2, pady=15)

        ctk.CTkButton(
            parent, text="Generate A4 Invoice", command=self.save_invoice,
            fg_color="green", font=("", 20, "bold"), height=40
        ).grid(row=row + 1, column=0, columnspan=4, pady=20)

    # ────────────────────────────────────────────────────────────────
    # DATE PICKERS
    # ────────────────────────────────────────────────────────────────

    def _make_date_picker(self, parent, label, r, c):
        ctk.CTkLabel(parent, text=label).grid(row=r, column=c, sticky="e", padx=5)
        date_frame = tk.Frame(
            parent,
            bg=parent._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
        )
        date_frame.grid(row=r, column=c + 1, sticky="w", padx=5, pady=5)

        today = datetime.date.today()
        self.date_entry = DateEntry(
            date_frame, width=16,
            background='#1f538d', foreground='white',
            headersbackground='#1f538d', headersforeground='white',
            selectbackground='#1f538d', selectforeground='white',
            normalbackground='white', normalforeground='black',
            weekendbackground='#f0f0f0', weekendforeground='black',
            borderwidth=2,
            year=today.year, month=today.month, day=today.day,
            date_pattern='dd/mm/yyyy', font=("Arial", 16),
        )
        self.date_entry.pack()

        def on_date_change(event=None):
            self.date_var.set(self.date_entry.get_date().strftime("%d%m%Y"))

        self.date_entry.bind("<<DateEntrySelected>>", on_date_change)
        on_date_change()

    def _create_date_entry(self, parent_frame, string_var, color="#7b1c1c"):
        today = datetime.date.today()
        de = DateEntry(
            parent_frame, width=16,
            background=color, foreground='white',
            headersbackground=color, headersforeground='white',
            selectbackground=color, selectforeground='white',
            normalbackground='white', normalforeground='black',
            weekendbackground='#f0f0f0', weekendforeground='black',
            borderwidth=2,
            year=today.year, month=today.month, day=today.day,
            date_pattern='dd/mm/yyyy', font=("Arial", 16),
        )

        def on_change(event=None, sv=string_var, d=de):
            sv.set(d.get_date().strftime("%d%m%Y"))

        de.bind("<<DateEntrySelected>>", on_change)
        on_change()
        return de

    # ────────────────────────────────────────────────────────────────
    # DEAL DATE AREA  (dynamic multi-date)
    # ────────────────────────────────────────────────────────────────

    def _build_deal_date_area(self, parent, grid_row):
        ctk.CTkLabel(parent, text="Deal Date").grid(row=grid_row, column=0, sticky="e", padx=5)
        
        self._deal_date_main_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._deal_date_main_frame.grid(row=grid_row, column=1, sticky="w", padx=0, pady=0)
        
        first_row_frame = ctk.CTkFrame(self._deal_date_main_frame, fg_color="transparent")
        first_row_frame.pack(fill="x", pady=0)
        
        first_var = ctk.StringVar(value=datetime.date.today().strftime("%d%m%Y"))
        first_entry_frame = tk.Frame(
            first_row_frame,
            bg=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
        )
        first_entry_frame.pack(side="left", padx=5, pady=5)
        first_de = self._create_date_entry(first_entry_frame, first_var, color="#7b1c1c")
        first_de.pack()
        self.deal_dates.append({'var': first_var, 'entry': first_de, 'frame': first_entry_frame})
        
        self._add_deal_date_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            parent,
            text="Add another Deal Date",
            variable=self._add_deal_date_var,
            command=self._toggle_extra_deal_date,
        ).grid(row=grid_row, column=2, sticky="w", padx=5, pady=5, columnspan=2)
        
        self._extra_deal_dates_frame = ctk.CTkFrame(self._deal_date_main_frame, fg_color="transparent")

    def _toggle_extra_deal_date(self):
        if self._add_deal_date_var.get():
            self._extra_deal_dates_frame.pack(fill="x", pady=2)
            if not self.extra_deal_date_rows:
                self._append_extra_deal_date_row()
        else:
            self._extra_deal_dates_frame.pack_forget()
            for r in self.extra_deal_date_rows:
                r['frame'].destroy()
            self.extra_deal_date_rows.clear()
            self.deal_dates = self.deal_dates[:1]

    def _append_extra_deal_date_row(self):
        row_frame = ctk.CTkFrame(self._extra_deal_dates_frame, fg_color="transparent")
        row_frame.pack(fill="x", pady=2)

        extra_var = ctk.StringVar(value=datetime.date.today().strftime("%d%m%Y"))
        entry_tk_frame = tk.Frame(
            row_frame,
            bg=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
        )
        entry_tk_frame.pack(side="left", padx=5)
        de = self._create_date_entry(entry_tk_frame, extra_var, color="#7b1c1c")
        de.pack()

        ctk.CTkButton(
            row_frame, text="+ Add more", width=90, height=28,
            fg_color="#2563eb", hover_color="#1d4ed8",
            command=self._append_extra_deal_date_row
        ).pack(side="left", padx=6)

        def remove_this_row(rf=row_frame, ev=extra_var):
            self.deal_dates           = [d for d in self.deal_dates if d['var'] is not ev]
            self.extra_deal_date_rows = [r for r in self.extra_deal_date_rows if r['frame'] is not rf]
            rf.destroy()
            if not self.extra_deal_date_rows:
                self._add_deal_date_var.set(False)
                self._extra_deal_dates_frame.pack_forget()

        ctk.CTkButton(
            row_frame, text="− Remove", width=90, height=28,
            fg_color="#dc2626", hover_color="#b91c1c",
            command=remove_this_row
        ).pack(side="left", padx=2)

        row_info = {'frame': row_frame, 'var': extra_var, 'entry': de}
        self.extra_deal_date_rows.append(row_info)
        self.deal_dates.append({'var': extra_var, 'entry': de, 'frame': entry_tk_frame})

    def _get_deal_dates_string(self):
        formatted = []
        for d in self.deal_dates:
            raw = d['var'].get()
            if raw and len(raw) == 8:
                formatted.append(f"{raw[:2]}/{raw[2:4]}/{raw[4:]}")
            elif raw:
                formatted.append(raw)
        return ", ".join(formatted)

    # ────────────────────────────────────────────────────────────────
    # WIDGET HELPERS
    # ────────────────────────────────────────────────────────────────

    def _make_entry(self, parent, label, var, r, c, state="normal", width=140):
        ctk.CTkLabel(parent, text=label).grid(row=r, column=c, sticky="e", padx=5)
        ent = ctk.CTkEntry(parent, textvariable=var, state=state, width=width)
        ent.grid(row=r, column=c + 1, sticky="w", padx=5, pady=5)

    def _update_combo_values(self, combo_id, new_full_list):
        if combo_id in self.combo_boxes:
            self.original_values[combo_id] = list(new_full_list)
            hidden_data = load_hidden_items()
            hidden_for_combo = hidden_data.get(combo_id, [])
            visible_vals = [v for v in new_full_list if v not in hidden_for_combo]
            self.combo_boxes[combo_id].configure(values=visible_vals)

    def _make_deletable_combo(self, parent, label, var, vals, r, c, combo_id, command=None):
        ctk.CTkLabel(parent, text=label).grid(row=r, column=c, sticky="e", padx=5)
        
        def on_delete_callback(val):
            save_hidden_item(combo_id, val)
            
        cmb = DeletableCombo(
            parent, variable=var, values=[], width=140, command=command,
            on_delete=on_delete_callback
        )
        cmb.grid(row=r, column=c + 1, sticky="w", padx=5, pady=5)
        self.combo_boxes[combo_id] = cmb
        self._update_combo_values(combo_id, vals)
        return cmb

    # ────────────────────────────────────────────────────────────────
    # AUTO-FILL CALLBACKS
    # ────────────────────────────────────────────────────────────────

    def on_buyer_select(self, choice):
        if choice and choice in self.buyers_data:
            d = self.buyers_data[choice]
            self.party_mobile_var.set(d.get('mobile') or "")
            self.city_var.set(d.get('city') or d.get('address') or "")
            self.gstin_var.set(d.get('gstin') or "")
        else:
            self.party_mobile_var.set("")
            self.city_var.set("")
            self.gstin_var.set("")

    def on_item_select(self, choice):
        if choice and choice in self.items_data:
            d = self.items_data[choice]
            self.current_hsn_var.set(d.get('hsn') or "")
            if d.get('capacity'):
                self.current_capacity_var.set(str(d['capacity']))
            if d.get('brand'):
                self.current_brand_var.set(d['brand'])
        else:
            self.current_hsn_var.set("")
            self.current_capacity_var.set("")
            self.current_brand_var.set("")

    # ────────────────────────────────────────────────────────────────
    # MISC HELPERS
    # ────────────────────────────────────────────────────────────────

    def _toggle_transport(self):
        if self.transport_toggle_var.get():
            self.transport_entry_widget.configure(state="normal")
        else:
            self.transport_charges_var.set("0")
            self.transport_entry_widget.configure(state="disabled")

    def _safe_float(self, value):
        try:
            return float(value or 0)
        except (ValueError, TypeError):
            return 0.0

    def calculate_current_item(self, *args):
        try:
            bags   = float(self.current_bags_var.get() or 0)
            cap    = float(self.current_capacity_var.get() or 0)
            weight = (bags * cap) / 100
            self.current_weight_var.set(f"{weight:.2f}")
            rate   = float(self.current_rate_var.get() or 0)
            self.current_amount_var.set(f"{weight * rate:.2f}")
        except ValueError:
            pass

    def calculate_totals(self, *args):
        try:
            total_amount = sum(float(item['amount']) for item in self.items_list_data)
            cgst_pct = float(self.cgst_var.get() or 0)
            sgst_pct = float(self.sgst_var.get() or 0)
            cgst     = (cgst_pct / 100.0) * total_amount
            sgst     = (sgst_pct / 100.0) * total_amount
            insur    = 0.002 * total_amount
            self.insurance_var.set(f"{insur:.2f}")
            transport = float(self.transport_charges_var.get() or 0) if self.transport_toggle_var.get() else 0.0
            total = total_amount + cgst + sgst + insur + transport
            self.total_var.set(f"{total:.2f}")
            self.total_words_var.set(num_to_words(total))
        except ValueError:
            pass

    # ────────────────────────────────────────────────────────────────
    # ITEM LIST MANAGEMENT
    # ────────────────────────────────────────────────────────────────

    def add_item(self):
        item_name = self.current_item_var.get().strip()
        if not item_name:
            messagebox.showwarning("Missing", "Item Name is required!")
            return
        try:
            item_data = {
                'item':       item_name,
                'brand_name': self.current_brand_var.get(),
                'hsn_code':   self.current_hsn_var.get(),
                'qty':        int(float(self.current_bags_var.get() or 0)),
                'capacity':   float(self.current_capacity_var.get() or 0),
                'weight':     float(self.current_weight_var.get() or 0),
                'rate':       float(self.current_rate_var.get() or 0),
                'amount':     float(self.current_amount_var.get() or 0),
            }
            self.items_list_data.append(item_data)
            self.update_items_display()
            self.calculate_totals()

            if item_name not in self.items_data:
                self.db.add_item_master(
                    item_name,
                    self.current_brand_var.get(),
                    self.current_hsn_var.get(),
                    float(self.current_capacity_var.get() or 0),
                )
                self.items_data = {
                    row['name']: {'hsn': row['hsn_code'], 'capacity': row['bag_capacity'], 'brand': row['brand_name']}
                    for row in self.db.get_items_master()
                }
                self.items_list = [""] + list(self.items_data.keys())
                self._update_combo_values('item', self.items_list)

            for var in [self.current_item_var, self.current_brand_var,
                        self.current_hsn_var, self.current_bags_var, self.current_capacity_var]:
                var.set("")
            self.current_weight_var.set("0")
            self.current_rate_var.set("")
            self.current_amount_var.set("0")

        except ValueError as e:
            messagebox.showerror("Error", f"Invalid data: {e}")

    def remove_last_item(self):
        if self.items_list_data:
            self.items_list_data.pop()
            self.update_items_display()
            self.calculate_totals()
        else:
            messagebox.showwarning("No Items", "No items to remove!")

    def remove_item(self, index):
        if 0 <= index < len(self.items_list_data):
            self.items_list_data.pop(index)
            self.update_items_display()
            self.calculate_totals()

    # ── Tabular items display ────────────────────────────────────

    def update_items_display(self):
        for w in self.items_frame.winfo_children():
            w.destroy()

        COLS = [
            ("#",          None,        30,  "center"),
            ("Item",       "item",      180, "w"),
            ("Bags",       "qty",       55,  "center"),
            ("Cap (Kg)",   "capacity",  65,  "center"),
            ("Wt (Qt)",    "weight",    65,  "center"),
            ("Rate",       "rate",      70,  "center"),
            ("Amount",     "amount",    90,  "center"),
            ("",           None,        36,  "center"),   
        ]

        hdr = ctk.CTkFrame(self.items_frame, fg_color="#e2e8f0", corner_radius=4)
        hdr.pack(fill="x", padx=4, pady=(4, 0))

        for col_i, (header, _, width, anchor) in enumerate(COLS):
            if not header:
                continue
            ctk.CTkLabel(
                hdr, text=header,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color="#374151", width=width, anchor=anchor
            ).grid(row=0, column=col_i, padx=2, pady=4)

        if not self.items_list_data:
            ctk.CTkLabel(
                self.items_frame,
                text="No items added yet.",
                text_color="#94a3b8",
                font=ctk.CTkFont(size=13)
            ).pack(pady=12)
            return

        for i, item in enumerate(self.items_list_data):
            bg = "#ffffff" if i % 2 == 0 else "#f1f5f9"
            row_frame = ctk.CTkFrame(self.items_frame, fg_color=bg, corner_radius=0)
            row_frame.pack(fill="x", padx=4, pady=0)

            values = [
                str(i + 1),
                item['item'],
                str(item['qty']),
                f"{float(item['capacity']):.0f}",
                f"{float(item['weight']):.2f}",
                f"{float(item['rate']):.2f}",
                f"₹{float(item['amount']):.2f}",
            ]

            for col_i, (_, _, width, anchor) in enumerate(COLS[:-1]):   
                ctk.CTkLabel(
                    row_frame,
                    text=values[col_i],
                    font=ctk.CTkFont(size=13),
                    text_color="#1e293b" if col_i != 0 else "#64748b",
                    width=width,
                    anchor=anchor
                ).grid(row=0, column=col_i, padx=2, pady=5)

            ctk.CTkButton(
                row_frame, text="✕",
                command=lambda idx=i: self.remove_item(idx),
                fg_color="#fee2e2", hover_color="#fecaca",
                text_color="#dc2626",
                width=28, height=24, corner_radius=4,
                font=ctk.CTkFont(size=12, weight="bold")
            ).grid(row=0, column=len(COLS) - 1, padx=4, pady=4)

        total_amt = sum(float(it['amount']) for it in self.items_list_data)
        footer = ctk.CTkFrame(self.items_frame, fg_color="#dbeafe", corner_radius=4)
        footer.pack(fill="x", padx=4, pady=(0, 4))

        ctk.CTkLabel(
            footer,
            text=f"Total:  ₹{total_amt:,.2f}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#1e40af",
            anchor="e"
        ).pack(side="right", padx=12, pady=5)

        ctk.CTkLabel(
            footer,
            text=f"{len(self.items_list_data)} item(s)",
            font=ctk.CTkFont(size=13),
            text_color="#3b82f6",
            anchor="w"
        ).pack(side="left", padx=12, pady=5)

    # ────────────────────────────────────────────────────────────────
    # SAVE / GENERATE INVOICE
    # ────────────────────────────────────────────────────────────────

    def show_custom_print_dialog(self, pdf_name, pdf_path):
        """Displays a themed CustomTkinter pop-up modal offering a direct physical print button."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Invoice Generated")
        dialog.geometry("460x220")
        dialog.resizable(False, False)
        dialog.attributes("-topmost", True)
        
        # Center popup over the billing canvas frame dynamically
        dialog.update_idletasks()
        parent_x = self.winfo_rootx()
        parent_y = self.winfo_rooty()
        parent_w = self.winfo_width()
        parent_h = self.winfo_height()
        x = parent_x + (parent_w // 2) - (460 // 2)
        y = parent_y + (parent_h // 2) - (220 // 2)
        dialog.geometry(f"+{x}+{y}")

        # Label Container
        lbl_title = ctk.CTkLabel(dialog, text="🎉 Invoice Saved Successfully!", font=("Arial", 16, "bold"), text_color="#16a34a")
        lbl_title.pack(pady=(20, 10))

        lbl_desc = ctk.CTkLabel(dialog, text=f"File Name: {pdf_name}\n\nWould you like to send this invoice directly to your default printer?", 
                                font=("Arial", 13), justify="center")
        lbl_desc.pack(pady=10, padx=20)

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(side="bottom", fill="x", pady=20)

        # Print Button
        btn_print = ctk.CTkButton(btn_frame, text="🖨️ Print Invoice", fg_color="#2563eb", hover_color="#1d4ed8", font=("Arial", 13, "bold"),
                                  command=lambda: [print_pdf_directly(pdf_path), dialog.destroy()])
        btn_print.pack(side="right", padx=(10, 40))

        # Close OK Button
        btn_ok = ctk.CTkButton(btn_frame, text="Close (OK)", fg_color="#475569", hover_color="#334155", font=("Arial", 13),
                               command=dialog.destroy)
        btn_ok.pack(side="right", padx=10)

    def save_invoice(self):
        party = self.party_var.get().strip()
        if not party:
            messagebox.showwarning("Missing", "Buyer/Party is required!")
            return
        if not self.items_list_data:
            messagebox.showwarning("Missing", "At least one item is required!")
            return

        date_str = self.date_var.get()

        from core.firm_manager import FirmManager
        cfg = FirmManager.get_firm_config(self.firm_name)

        try:
            start_no = int(cfg.get("start_bill_no", 1))
        except ValueError:
            start_no = 1

        total_amount      = sum(float(item['amount']) for item in self.items_list_data)
        cgst_pct          = float(self.cgst_var.get() or 0)
        sgst_pct          = float(self.sgst_var.get() or 0)
        cgst_amount       = (cgst_pct / 100.0) * total_amount
        sgst_amount       = (sgst_pct / 100.0) * total_amount
        insurance_charge  = float(self.insurance_var.get() or 0)
        transport_charges = float(self.transport_charges_var.get() or 0) if self.transport_toggle_var.get() else 0.0
        grand_total       = total_amount + cgst_amount + sgst_amount + insurance_charge + transport_charges

        deal_date_str = self._get_deal_dates_string()
        buyer_city    = self.city_var.get()
        buyer_mobile  = self.party_mobile_var.get()
        buyer_gstin   = self.gstin_var.get()

        sale_data = {
            'date':              date_str,
            'deal_date':         deal_date_str,
            'party':             party,
            'city':              buyer_city,
            'items':             self.items_list_data,
            'cgst_pct':          cgst_pct,
            'sgst_pct':          sgst_pct,
            'insurance_charge':  insurance_charge,
            'transport_charges': transport_charges,
            'freight_advance':   self._safe_float(self.transport_adv_var.get()),
            'transport_charge':  transport_charges,
            'extra_no':          self.extra_no_var.get(),
            'buyer_gstin':       buyer_gstin,
            'freight_rs':        self._safe_float(self.freight_rs_var.get()),
            'truck':             self.truck_var.get(),
            'transporter':       self.transporter_var.get(),
            'driver':            self.driver_var.get(),
            'driver_mobile':     self.driver_mobile_var.get(),
            'dl_no':             self.dl_no_var.get(),
            'broker':            self.broker_var.get(),
            'broker_mobile':     self.broker_mobile_var.get(),
            'payment_status':    self.payment_status_var.get(),
        }

        try:
            import json
            sale_data['items_json'] = json.dumps(self.items_list_data)

            first_item = self.items_list_data[0] if self.items_list_data else {}
            sale_data.update({
                'item':       first_item.get('item', ''),
                'brand_name': first_item.get('brand_name', ''),
                'hsn_code':   first_item.get('hsn_code', ''),
                'qty':        first_item.get('qty', 0),
                'capacity':   first_item.get('capacity', 0),
                'weight':     first_item.get('weight', 0.0),
                'rate':       first_item.get('rate', 0.0),
                'amount':     first_item.get('amount', 0.0),
            })

            db_sale_data = {k: v for k, v in sale_data.items() if k != 'items'}

            bill_no = self.db.add_sale_atomic(db_sale_data, start_no)
            sale_data['bill_no'] = bill_no

            with self.db.get_connection() as conn:
                conn.execute(
                    "UPDATE buyers SET city=?, gstin=?, mobile=? WHERE name=?",
                    (buyer_city, buyer_gstin, buyer_mobile, party)
                )
                conn.commit()

            self._reload_buyers_data()
            self.buyers = [""] + self.db.get_buyers()
            self._update_combo_values('party', self.buyers)

            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                for item in self.items_list_data:
                    cursor.execute(
                        "UPDATE stock SET qty = qty - ?, weight = weight - ? WHERE item = ?",
                        (item['qty'], item['weight'], item['item'])
                    )
                conn.commit()

            from services.pdf_engine import PDFEngine
            import os
            from pathlib import Path

            cfg = FirmManager.get_firm_config(self.firm_name)

            pdf_name = f"{bill_no}_{party.replace(' ', '_')}_{date_str}.pdf"
            pdf_path = str(FirmManager.get_firm_invoices_dir(self.firm_name) / pdf_name)

            sale_data['total_words'] = self.total_words_var.get()
            sale_data['grand_total'] = f"{grand_total:.2f}"

            # --- ROBUST LOGO RESOLUTION ENGINE ---
            logo_file = cfg.get('logo_path', None) or cfg.get('logo', None)
            resolved_logo_path = None

            if logo_file:
                # 1. Check if it's already a valid absolute path
                if os.path.isabs(logo_file) and os.path.exists(logo_file):
                    resolved_logo_path = logo_file
                else:
                    # 2. Check relative to the firm configuration parent folder
                    firm_dir = FirmManager.get_firm_invoices_dir(self.firm_name).parent
                    possible_path = firm_dir / os.path.basename(logo_file)
                    if possible_path.exists():
                        resolved_logo_path = str(possible_path)

            # Pass the verified path to the layout engine
            PDFEngine.generate_invoice(cfg, sale_data, pdf_path, logo_path=resolved_logo_path)
            
            # Auto-open preview document
            os.startfile(pdf_path)
            
            # Displays the modern side-by-side prompt dialog window
            self.show_custom_print_dialog(pdf_name, pdf_path)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error saving invoice: {e}")