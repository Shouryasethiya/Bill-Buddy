import customtkinter as ctk
from tkinter import ttk
import tkinter as tk
import tkinter.messagebox as messagebox
import datetime
import os
from tkcalendar import DateEntry
from services.excel_engine import ExcelEngine
from core.firm_manager import FirmManager

class SheetsView(ctk.CTkFrame):
    def __init__(self, master, db, sheet_type):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.sheet_type = sheet_type
        self.firm_name = db.firm_name

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Header Area ──
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 5))

        ctk.CTkLabel(
            self.header_frame, 
            text=f"{sheet_type} Ledger", 
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold")
        ).pack(side="left")
        
        ctk.CTkButton(
            self.header_frame, 
            text="📥 Export to Excel", 
            command=self.export_excel,
            fg_color="#10b981", 
            hover_color="#059669", 
            corner_radius=6,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
        ).pack(side="right")

        if self.sheet_type == "Sales":
            self._build_filter_bar()

        # ── Grid Container ──
        self.grid_container = ctk.CTkFrame(
            self, 
            corner_radius=8, 
            fg_color="#ffffff", 
            border_width=1, 
            border_color="#e5e7eb"
        )
        self.grid_container.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.grid_container.grid_rowconfigure(0, weight=1)
        self.grid_container.grid_columnconfigure(0, weight=1)

        # Apply localized modern styling to ensure changes take place instantly
        self._apply_local_modern_styles()
        
        self.tree = ttk.Treeview(self.grid_container, show="headings")
        
        # Scrollbars configurations
        v_scrollbar = ttk.Scrollbar(self.grid_container, orient="vertical", command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(self.grid_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=(12, 0))
        v_scrollbar.grid(row=0, column=1, sticky="ns", pady=(12, 0), padx=(2, 12))
        h_scrollbar.grid(row=1, column=0, sticky="ew", padx=(12, 0), pady=(2, 12))

        # ── High-Speed Scrolling Engine ──
        self.tree.bind("<MouseWheel>", self._on_vertical_mousewheel)
        self.tree.bind("<Shift-MouseWheel>", self._on_horizontal_mousewheel)
        
        # ── Event Interceptors ──
        self.tree.bind("<ButtonRelease-1>", self._on_tree_click) # Single click deletion handler
        self.tree.bind("<Double-1>", self.open_invoice_pdf)      # Double click view handler
        
        self.data = []
        self.load_data()

    def _apply_local_modern_styles(self):
        """Forces the underlying Tkinter engine to display flat backgrounds, generous row padding, and a dark theme header line."""
        style = ttk.Style()
        style.theme_use("clam")  # Releases OS native look restraints immediately
        
        # Style main rows
        style.configure(
            "Treeview",
            background="#ffffff",
            foreground="#1e293b",
            fieldbackground="#ffffff",
            rowheight=42,        # Generous vertical row padding
            font=("Segoe UI", 13),
            borderwidth=0
        )
        
        # Style headings (Matches your sidebar theme)
        style.configure(
            "Treeview.Heading",
            background="#1a1a2e",
            foreground="#ffffff",
            font=("Segoe UI", 13, "bold"),
            padding=(10, 8),
            
            borderwidth=0,
            relief="flat"
        )
        style.map(
            "Treeview.Heading",
            background=[('active', '#24243e')],
            foreground=[('active', '#ffffff')]
        )
        
        # Style selected row highlight
        style.map(
            "Treeview",
            background=[('selected', '#e0e7ff')], # Modern soft indigo tint
            foreground=[('selected', '#1e293b')]
        )

    def _on_vertical_mousewheel(self, event):
        self.tree.yview_scroll(int(-1 * (event.delta / 120) * 3), "units")
        return "break"

    def _on_horizontal_mousewheel(self, event):
        self.tree.xview_scroll(int(-1 * (event.delta / 120) * 12), "units")
        return "break"

    def _on_tree_click(self, event):
        """Processes database item removal only if row column #1 (Action) is single clicked."""
        region = self.tree.identify_region(event.x, event.y)
        if region != "cell": return
        
        column_clicked = self.tree.identify_column(event.x)
        if column_clicked == "#1":
            item_id = self.tree.identify_row(event.y)
            if not item_id: return
            try:
                row_index = int(item_id)
                row_data = self.data[row_index]
                db_id = row_data.get("id")
                
                info = row_data.get("bill_no") or row_data.get("party") or row_data.get("item") or f"ID {db_id}"
                confirm = messagebox.askyesno("⚠️ Confirm Delete", f"Permanently remove this ledger record?\n\n👉 {info}\n\nThis cannot be undone!", parent=self)
                
                # --- PASTE THIS DIRECTLY BEFORE THE DELETION CALL IN THE CRASHING VIEW ---
                print("\n🚨 RUNTIME INSTANCE INSPECTION:")
                print(f"Instance Class: {self.db.__class__}")
                print(f"Methods available on this instance: {[m for m in dir(self.db) if 'delete' in m]}")
                print("================================\n")

                if confirm:
                    success, msg = self.db.delete_record_by_id(self.sheet_type, db_id)
                    if success:
                        messagebox.showinfo("Deleted", "Record successfully removed.", parent=self)
                        self.load_data()
                    else:
                        messagebox.showerror("Error", msg, parent=self)
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=self)

    def load_data(self):
        if self.sheet_type == "Sales": self.data = self.db.get_sales_data()
        elif self.sheet_type == "Purchases": self.data = self.db.get_purchases_data()
        elif self.sheet_type == "Stock": self.data = self.db.get_stock_data()
        self._populate_tree()

    def _populate_tree(self):
        """Populates records smoothly into rows with automated currency token mapping and alternating zebra striping."""
        for item in self.tree.get_children(): 
            self.tree.delete(item)
            
        if not self.data: return
        
        columns = ["Action"] + list(self.data[0].keys())
        self.tree["columns"] = columns
        
        self.tree.heading("Action", text="Action")
        self.tree.column("Action", width=70, minwidth=70, anchor="center")
        
        for col in columns[1:]:
            self.tree.heading(col, text=col.replace('_', ' ').title())
            if "amount" in col.lower() or "price" in col.lower() or "total" in col.lower():
                self.tree.column(col, width=130, minwidth=110, anchor="center")
            else:
                self.tree.column(col, width=150, minwidth=115, anchor="center")
            
        # Define background colors for alternating rows
        self.tree.tag_configure('evenrow', background='#ffffff')
        self.tree.tag_configure('oddrow', background='#f8fafc') # Ultra-soft light layout gray tint
            
        for idx, row in enumerate(self.data):
            row_tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
            
            # Format row values on the fly safely
            formatted_values = ["❌"]
            for col in columns[1:]:
                val = row.get(col, "")
                # Auto-inject currency tokens cleanly into ledger values
                if any(x in col.lower() for x in ["amount", "price", "total", "rate", "brokerage"]) and val is not None:
                    try:
                        val = f"₹{float(val):,.2f}"
                    except (ValueError, TypeError):
                        pass
                formatted_values.append(val if val is not None else "")

            self.tree.insert("", "end", iid=str(idx), values=formatted_values, tags=(row_tag,))

    def open_invoice_pdf(self, event):
        """Triggers the OS to open the invoice file when a row data cell is double-clicked."""
        if self.sheet_type != "Sales": 
            return
            
        # SAFETY CHECK: If they double-clicked directly on the 'Action' column cell, ignore it
        column_clicked = self.tree.identify_column(event.x)
        if column_clicked == "#1":
            return

        selected_items = self.tree.selection()
        if not selected_items: return
        
        try:
            row_index = int(selected_items[0])
            row_data = self.data[row_index]
            
            party = row_data.get('party') or row_data.get('Party') or ""
            date_str = row_data.get('bill_date') or row_data.get('date') or ""
            bill_no = row_data.get('bill_no') or row_data.get('Bill_No') or ""
            
            if not party or not date_str:
                messagebox.showwarning("Missing Data", "Cannot locate valid Party Name or Date context attributes.", parent=self)
                return
            
            party_clean = str(party).replace(' ', '_')
            date_clean = str(date_str).strip()
            bill_clean = str(bill_no).strip()
            
            invoices_dir = FirmManager.get_firm_invoices_dir(self.firm_name)
            
            candidates = [
                invoices_dir / f"{bill_clean}_{party_clean}_{date_clean}.pdf",
                invoices_dir / f"{bill_clean} {party_clean}.pdf",
                invoices_dir / f"{party_clean}_{date_clean}.pdf",
                invoices_dir / f"{party_clean} {date_clean}.pdf"
            ]
            
            target_path = None
            for path_candidate in candidates:
                if path_candidate.exists():
                    target_path = path_candidate
                    break
            
            if target_path:
                os.startfile(str(target_path))
            else:
                expected_format = f"{bill_clean}_{party_clean}_{date_clean}.pdf"
                messagebox.showerror(
                    "File Not Found", 
                    f"The invoice PDF could not be found in your firm directory.\n\n"
                    f"📂 Checked Folder:\n{invoices_dir}\n\n"
                    f"🔍 Expected Filename Example:\n{expected_format}\n\n"
                    f"Please verify that this bill has been generated and saved.",
                    parent=self
                )
        except Exception as e: 
            messagebox.showerror("Error", f"An error occurred while opening the invoice file:\n{e}", parent=self)

    def _build_filter_bar(self):
        self.bar = ctk.CTkFrame(self, fg_color="#f8fafc", corner_radius=8, border_width=1, border_color="#e2e8f0")
        self.bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 8))
        ctk.CTkLabel(self.bar, text="🔍 Filter:", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=10, pady=8)
        self.filter_broker_var = ctk.StringVar(value="All Brokers")
        self.broker_combo = ctk.CTkComboBox(self.bar, variable=self.filter_broker_var, values=["All Brokers"] + self.db.get_all_brokers_from_sales(), width=180)
        self.broker_combo.pack(side="left", padx=5)
        self.use_date_filter_var = ctk.BooleanVar(value=False)
        date_frame = tk.Frame(self.bar, bg="#f8fafc")
        date_frame.pack(side="left", padx=5)
        self.filter_deal_date_entry = DateEntry(date_frame, width=12, date_pattern='dd/mm/yyyy')
        self.filter_deal_date_entry.pack()
        ctk.CTkCheckBox(self.bar, text="Use Date", variable=self.use_date_filter_var).pack(side="left", padx=5)
        ctk.CTkButton(self.bar, text="Apply", command=self.apply_filter, width=80).pack(side="left", padx=5)
        ctk.CTkButton(self.bar, text="Reset", command=self.reset_filter, fg_color="#6b7280", width=60).pack(side="left", padx=5)
        self.filter_count_label = ctk.CTkLabel(self.bar, text="", text_color="#64748b")
        self.filter_count_label.pack(side="left", padx=10)

    def apply_filter(self):
        b = None if self.filter_broker_var.get() == "All Brokers" else self.filter_broker_var.get()
        d = self.filter_deal_date_entry.get_date().strftime("%d%m%Y") if self.use_date_filter_var.get() else None
        self.data = self.db.get_sales_filtered(broker=b, deal_date=d)
        self._populate_tree()

    def reset_filter(self):
        self.filter_broker_var.set("All Brokers")
        self.use_date_filter_var.set(False)
        self.data = self.db.get_sales_data()
        self._populate_tree()

    def export_excel(self):
        if not self.data: return
        p = FirmManager.get_firm_invoices_dir(self.firm_name).parent / "Reports" / f"{self.sheet_type}_Report.xlsx"
        p.parent.mkdir(parents=True, exist_ok=True)
        ok, msg = ExcelEngine.export_to_excel(self.data, str(p), sheet_name=self.sheet_type)
        if ok: os.startfile(str(p))
        else: messagebox.showerror("Export Failed", msg)