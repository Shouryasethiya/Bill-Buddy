import customtkinter as ctk
from tkinter import messagebox

class BrokerBillsView(ctk.CTkFrame):
    """
    Advanced interactive ledger view featuring a mathematically aligned, 
    master-grid data view with auto-expanding adaptive column tracking.
    """
    def __init__(self, master, db_conn):
        super().__init__(master, fg_color="#f0f2f5")
        self.db = db_conn
        self.all_brokers = []
        self.selected_broker_id = None
        self.selected_broker_name = None
        self._disable_search_trigger = False  
        self.dropdown_frame = None            
        self.scrollable_data_grid = None      
        
        # Run safe runtime schema patches and column maps
        self._auto_migrate_schema()
        self._fetch_brokers_list()
        self._init_ui_workspace()
        
    def _safe_execute_fetch(self, query, params=()):
        """Uses your wrapper's native get_connection to run safe database selections."""
        try:
            if hasattr(self.db, 'get_connection'):
                conn = self.db.get_connection()
                cursor = conn.cursor()
                cursor.execute(query, params)
                return cursor.fetchall()
        except Exception as e:
            print(f"[BrokerBillsView] Direct query fetch error: {str(e)}")
        return []

    def _safe_execute_write(self, query, params=()):
        """Uses your wrapper's native get_connection to run safe writes and commits."""
        try:
            if hasattr(self.db, 'get_connection'):
                conn = self.db.get_connection()
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                return
        except Exception as e:
            print(f"[BrokerBillsView] Direct query write error: {str(e)}")
            raise e

    def _auto_migrate_schema(self):
        """Proactively checks schema layout and inserts columns if missing."""
        try:
            info_rows = self._safe_execute_fetch("PRAGMA table_info(sales)")
            columns = [r[1] for r in info_rows]
            if columns and "broker_payment_status" not in columns:
                self._safe_execute_write("ALTER TABLE sales ADD COLUMN broker_payment_status INTEGER DEFAULT 0")
                print("[BrokerBillsView] Successfully verified and migrated missing 'broker_payment_status' flag column.")
        except Exception as e:
            print(f"[BrokerBillsView] Proactive table migration pass skipped: {str(e)}")

    def _fetch_brokers_list(self):
        """Leverages your native get_brokers call with deep structure extraction filters."""
        if hasattr(self.db, 'get_brokers'):
            try:
                raw_data = self.db.get_brokers()
                if raw_data:
                    normalized = []
                    for row in raw_data:
                        if isinstance(row, str):
                            normalized.append((row, row))
                        elif isinstance(row, (list, tuple)):
                            if len(row) >= 2:
                                normalized.append((row[0], row[1]))
                            elif len(row) == 1:
                                normalized.append((row[0], row[0]))
                        elif hasattr(row, 'keys') or isinstance(row, dict):
                            r_id = row[0] if isinstance(row, tuple) else (row.get('id') or row.get('name') or list(row.values())[0])
                            r_name = row[1] if isinstance(row, tuple) and len(row) > 1 else (row.get('name') or row.get('broker_name') or list(row.values())[-1])
                            normalized.append((r_id, r_name))
                        else:
                            try:
                                normalized.append((row[0], row[1]))
                            except Exception:
                                normalized.append((str(row), str(row)))
                    self.all_brokers = normalized
                    return
            except Exception as e:
                print(f"[BrokerBillsView] Native get_brokers normalization crash bypassed: {str(e)}")

        for table in ["brokers", "buyers", "parties"]:
            try:
                rows = self._safe_execute_fetch(f"SELECT id, name FROM {table} ORDER BY name ASC")
                if rows:
                    self.all_brokers = rows
                    return
                rows_alt = self._safe_execute_fetch(f"SELECT name FROM {table} ORDER BY name ASC")
                if rows_alt:
                    self.all_brokers = [(r[0], r[0]) for r in rows_alt]
                    return
            except Exception:
                pass
        self.all_brokers = []

    def _init_ui_workspace(self):
        self.grid_rowconfigure(0, weight=0)  
        self.grid_rowconfigure(1, weight=0)  
        self.grid_rowconfigure(2, weight=1)  
        self.grid_columnconfigure(0, weight=1)
        
        # ── TOP SELECTOR CONTAINER ───────────────────────────────────
        self.search_container = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=8)
        self.search_container.grid(row=0, column=0, padx=15, pady=(15, 5), sticky="ew")
        
        lbl_search = ctk.CTkLabel(self.search_container, text="Select Broker:", font=("Segoe UI", 13, "bold"), text_color="#1a1a2e")
        lbl_search.pack(side="left", padx=(15, 5), pady=15)
        
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self._on_search_string_change)
        
        self.entry_search = ctk.CTkEntry(self.search_container, textvariable=self.search_var, placeholder_text="Type or click to search brokers...", width=320)
        self.entry_search.pack(side="left", padx=5, pady=15)
        
        self.entry_search.bind("<Button-1>", self._open_dropdown_panel)
        self.entry_search.bind("<FocusOut>", self._schedule_dropdown_close)

        # ── METRIC ANALYTICS CARDS PANEL ─────────────────────────────
        self.metrics_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_frame.grid(row=1, column=0, padx=15, pady=10, sticky="ew")
        
        self.card_total = self._create_metric_card(self.metrics_frame, "Total Invoiced Amount", "₹0.00", "#16213e")
        self.card_total.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        self.card_cleared = self._create_metric_card(self.metrics_frame, "Payments Received", "₹0.00", "#2e7d32")
        self.card_cleared.pack(side="left", fill="both", expand=True, padx=10)
        
        self.card_pending = self._create_metric_card(self.metrics_frame, "Net Outstanding Balance", "₹0.00", "#c62828")
        self.card_pending.pack(side="left", fill="both", expand=True, padx=(10, 0))

        # ── LEDGER GRID TRANSACTIONS CONTAINER ──────────────────────────
        self.ledger_container = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=8)
        self.ledger_container.grid(row=2, column=0, padx=15, pady=(5, 15), sticky="nsew")
        
        self.ledger_container.grid_rowconfigure(0, weight=1)
        self.ledger_container.grid_columnconfigure(0, weight=1)
        
        self.empty_state_lbl = ctk.CTkLabel(self.ledger_container, text="Please select a broker from above to audit available invoice ledger history records.", font=("Segoe UI", 13), text_color="#7f8c8d")
        self.empty_state_lbl.grid(row=0, column=0)

    def _create_metric_card(self, parent, title, value, header_color):
        card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=6, border_width=1, border_color="#e0e0e0")
        accent = ctk.CTkFrame(card, fg_color=header_color, height=4, corner_radius=0)
        accent.pack(fill="x", side="top")
        
        lbl_t = ctk.CTkLabel(card, text=title, font=("Segoe UI", 11), text_color="#7f8c8d")
        lbl_t.pack(anchor="w", padx=15, pady=(10, 2))
        
        lbl_v = ctk.CTkLabel(card, text=value, font=("Segoe UI", 20, "bold"), text_color="#1a1a2e")
        lbl_v.pack(anchor="w", padx=15, pady=(0, 12))
        
        card.value_label = lbl_v
        return card

    # ── DROPDOWN PANEL OVERLAY LIFECYCLE ─────────────────────────────
    def _open_dropdown_panel(self, event=None):
        if self.dropdown_frame and self.dropdown_frame.winfo_exists():
            return
            
        self.update_idletasks()
        
        root_x = self.entry_search.winfo_rootx()
        root_y = self.entry_search.winfo_rooty()
        self_root_x = self.winfo_rootx()
        self_root_y = self.winfo_rooty()
        
        x = root_x - self_root_x
        y = (root_y - self_root_y) + self.entry_search.winfo_height() + 2
        width = self.entry_search.winfo_width()
        
        self.dropdown_frame = ctk.CTkScrollableFrame(
            self, fg_color="#ffffff", corner_radius=6, 
            border_width=1, border_color="#dcdde1",
            width=width - 20, height=180
        )
        self.dropdown_frame.place(x=x, y=y)
        self.dropdown_frame.lift()
        
        self._on_search_string_change()

    def _populate_dropdown_rows(self, dataset):
        if not self.dropdown_frame or not self.dropdown_frame.winfo_exists():
            return
            
        for widget in self.dropdown_frame.winfo_children():
            widget.destroy()
            
        if not dataset:
            lbl_none = ctk.CTkLabel(self.dropdown_frame, text="No matches located", font=("Segoe UI", 12), text_color="#7f8c8d")
            lbl_none.pack(fill="x", pady=10)
            return
            
        for b_id, b_name in dataset:
            btn = ctk.CTkButton(
                self.dropdown_frame, text=b_name, anchor="w",
                fg_color="transparent", text_color="#1a1a2e", hover_color="#f0f2f5",
                height=28, corner_radius=4,
                command=lambda id_=b_id, name_=b_name: self._select_broker_dropdown_record(id_, name_)
            )
            btn.pack(fill="x", pady=1, padx=2)

    def _on_search_string_change(self, *args):
        if self._disable_search_trigger:
            return
            
        search_str = self.search_var.get().lower()
        if not self.dropdown_frame or not self.dropdown_frame.winfo_exists():
            self._open_dropdown_panel()
            
        filtered = [b for b in self.all_brokers if search_str in b[1].lower()]
        self._populate_dropdown_rows(filtered)

    def _select_broker_dropdown_record(self, broker_id, broker_name):
        self.selected_broker_id = broker_id
        self.selected_broker_name = broker_name
        
        self._disable_search_trigger = True
        self.search_var.set(broker_name)
        self._disable_search_trigger = False
        
        self._close_dropdown_safely()
        self.render_broker_ledger_view()

    def _schedule_dropdown_close(self, event):
        self.after(250, self._close_dropdown_safely)

    def _close_dropdown_safely(self):
        if self.dropdown_frame and self.dropdown_frame.winfo_exists():
            self.dropdown_frame.place_forget()
            self.dropdown_frame.destroy()
            self.dropdown_frame = None

    def _format_date(self, raw_date):
        if not raw_date:
            return "N/A"
        clean_str = str(raw_date).strip()
        
        if len(clean_str) == 8 and clean_str.isdigit():
            return f"{clean_str[0:2]}/{clean_str[2:4]}/{clean_str[4:8]}"
            
        if "-" in clean_str:
            parts = clean_str.split("-")
            if len(parts) == 3:
                if len(parts[0]) == 4: 
                    return f"{parts[2]}/{parts[1]}/{parts[0]}"
                return f"{parts[0]}/{parts[1]}/{parts[2]}"
                
        return clean_str

    # ── ADAPTIVE UNIFIED MASTER GRID LEDGER VIEW ──────────────────────
    def render_broker_ledger_view(self):
        if self.selected_broker_id is None:
            return
            
        if self.empty_state_lbl and self.empty_state_lbl.winfo_exists():
            self.empty_state_lbl.destroy()
            self.empty_state_lbl = None
            
        if self.scrollable_data_grid and self.scrollable_data_grid.winfo_exists():
            self.scrollable_data_grid.grid_forget()
            self.scrollable_data_grid.destroy()
            
        self.scrollable_data_grid = ctk.CTkScrollableFrame(self.ledger_container, fg_color="transparent")
        self.scrollable_data_grid.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        self.scrollable_data_grid.grid_columnconfigure(0, weight=1, minsize=110) 
        self.scrollable_data_grid.grid_columnconfigure(1, weight=2, minsize=180) 
        self.scrollable_data_grid.grid_columnconfigure(2, weight=1, minsize=120) 
        self.scrollable_data_grid.grid_columnconfigure(3, weight=1, minsize=130) 
        self.scrollable_data_grid.grid_columnconfigure(4, weight=1, minsize=130) 
        self.scrollable_data_grid.grid_columnconfigure(5, weight=1, minsize=120) 

        # ── ROW 0: HEADERS ──
        # FIX: Unified padding alignment constraints applied to both components perfectly closes bleed gaps
        header_bg = ctk.CTkFrame(self.scrollable_data_grid, fg_color="#1a1a2e", corner_radius=6)
        header_bg.grid(row=0, column=0, columnspan=6, sticky="nsew", pady=(4, 4))
        
        headers = ["Invoice No", "Party Name", "Date", "Bill Amount (₹)", "Brokerage Payout", "Payment Status"]
        for i, h in enumerate(headers):
            lbl = ctk.CTkLabel(
                self.scrollable_data_grid, text=h, 
                font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), 
                text_color="#ffffff", anchor="center",
                fg_color="#1a1a2e"  
            )
            # FIX: Forced sticky="nsew" and dropped local padx offsets to guarantee clean edges
            lbl.grid(row=0, column=i, padx=0, pady=(4, 4), sticky="nsew")
            lbl.lift(header_bg)

        bills = self._get_bills_for_broker(self.selected_broker_id, self.selected_broker_name)
        
        total_inv = 0.0
        total_rec = 0.0
        
        # ── DATA ROWS ──
        for idx, row in enumerate(bills):
            sale_id = row[0]
            inv_no = row[1] if len(row) > 1 else "N/A"
            party = row[2] if len(row) > 2 else "N/A"
            dt = row[3] if len(row) > 3 else "N/A"
            amt = row[4] if len(row) > 4 else 0.0
            brokerage = row[5] if len(row) > 5 else (float(amt) * 0.01)
            is_paid = row[6] if len(row) > 6 else 0
            
            formatted_date = self._format_date(dt)
            total_inv += float(brokerage or 0)
            if is_paid:
                total_rec += float(brokerage or 0)
                
            row_idx = idx + 1 
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8f9fa"
            
            # Layer 1: Background Strip
            row_stripe = ctk.CTkFrame(self.scrollable_data_grid, fg_color=row_bg, corner_radius=6, border_width=1, border_color="#eaeded", height=52)
            row_stripe.grid(row=row_idx, column=0, columnspan=6, sticky="nsew", pady=3)
            
            # Layer 2: Core Data Labels
            lbl_inv = ctk.CTkLabel(self.scrollable_data_grid, text=str(inv_no), anchor="center", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), text_color="#2c3e50", fg_color=row_bg)
            lbl_inv.grid(row=row_idx, column=0, padx=10, pady=14, sticky="ew")
            lbl_inv.lift(row_stripe) 
            
            lbl_party = ctk.CTkLabel(self.scrollable_data_grid, text=str(party), anchor="center", font=ctk.CTkFont(family="Segoe UI", size=14, weight="normal"), text_color="#1a1a2e", fg_color=row_bg)
            lbl_party.grid(row=row_idx, column=1, padx=10, pady=14, sticky="ew")
            lbl_party.lift(row_stripe)
            
            lbl_date = ctk.CTkLabel(self.scrollable_data_grid, text=str(formatted_date), anchor="center", font=ctk.CTkFont(family="Segoe UI", size=14), text_color="#57606f", fg_color=row_bg)
            lbl_date.grid(row=row_idx, column=2, padx=10, pady=14, sticky="ew")
            lbl_date.lift(row_stripe)
            
            lbl_amt = ctk.CTkLabel(self.scrollable_data_grid, text=f"₹{float(amt):,.2f}", anchor="center", font=ctk.CTkFont(family="Segoe UI", size=14), text_color="#2f3542", fg_color=row_bg)
            lbl_amt.grid(row=row_idx, column=3, padx=10, pady=14, sticky="ew")
            lbl_amt.lift(row_stripe)
            
            lbl_brok = ctk.CTkLabel(self.scrollable_data_grid, text=f"₹{float(brokerage):,.2f}", anchor="center", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color="#16213e", fg_color=row_bg)
            lbl_brok.grid(row=row_idx, column=4, padx=10, pady=14, sticky="ew")
            lbl_brok.lift(row_stripe)
            
            # Interactive Checkbox 
            cb_var = ctk.BooleanVar(value=bool(is_paid))
            cb = ctk.CTkCheckBox(
                self.scrollable_data_grid, text="Cleared" if is_paid else "Pending", 
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), 
                text_color="#00ff0d" if is_paid else "#fe0101",
                variable=cb_var, checkbox_width=18, checkbox_height=18,
                corner_radius=4, border_width=2,
                bg_color=row_bg, 
                command=lambda s_id=sale_id, var=cb_var: self._toggle_payment_state(s_id, var)
            )
            cb.grid(row=row_idx, column=5, padx=10, pady=14)
            cb.lift(row_stripe)

        # Update metrics values instantly
        self.card_total.value_label.configure(text=f"₹{total_inv:,.2f}")
        self.card_cleared.value_label.configure(text=f"₹{total_rec:,.2f}")
        self.card_pending.value_label.configure(text=f"₹{(total_inv - total_rec):,.2f}")

    def _get_bills_for_broker(self, broker_id, broker_name):
        """Assembles adaptive SQL statements mapping variable data column signatures."""
        try:
            info_rows = self._safe_execute_fetch("PRAGMA table_info(sales)")
            columns = [r[1] for r in info_rows]
        except Exception:
            columns = []

        bill_col = "bill_no" if "bill_no" in columns else ("invoice_no" if "invoice_no" in columns else "id")
        party_col = "party_name" if "party_name" in columns else ("party" if "party" in columns else "id")
        date_col = "date" if "date" in columns else "id"
        amount_col = "total_amount" if "total_amount" in columns else ("amount" if "amount" in columns else "0")
        brokerage_col = "brokerage_amount" if "brokerage_amount" in columns else f"({amount_col} * 0.01)"
        status_col = "broker_payment_status" if "broker_payment_status" in columns else "0"

        select_clause = f"id, {bill_col}, {party_col}, {date_col}, {amount_col}, {brokerage_col}, {status_col}"

        if "broker_id" in columns:
            try:
                query = f"SELECT {select_clause} FROM sales WHERE broker_id = ? ORDER BY {date_col} DESC"
                res = self._safe_execute_fetch(query, (broker_id,))
                if res: 
                    return res
            except Exception:
                pass

        broker_filter_col = "broker_name" if "broker_name" in columns else ("broker" if "broker" in columns else None)
        if broker_filter_col:
            try:
                query = f"SELECT {select_clause} FROM sales WHERE lower({broker_filter_col}) = ? ORDER BY {date_col} DESC"
                return self._safe_execute_fetch(query, (str(broker_name).lower(),))
            except Exception:
                pass

        try:
            query = f"SELECT {select_clause} FROM sales ORDER BY {date_col} DESC"
            all_sales = self._safe_execute_fetch(query)
            return [r for r in all_sales if str(broker_name).lower() in str(r).lower()]
        except Exception:
            return []

    def _toggle_payment_state(self, sale_id, var_state):
        new_status = 1 if var_state.get() else 0
        try:
            query = "UPDATE sales SET broker_payment_status = ? WHERE id = ?"
            self._safe_execute_write(query, (new_status, sale_id))
            self.render_broker_ledger_view()
        except Exception as err:
            messagebox.showerror("Sync Failure", f"Could not update status: {str(err)}")