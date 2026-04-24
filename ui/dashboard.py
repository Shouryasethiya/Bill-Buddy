import customtkinter as ctk

class DashboardPage(ctk.CTkFrame):
    """Main dashboard with Vyapar-style expandable sidebar and content area."""
    
    def __init__(self, master, firm_name, db_conn, on_logout):
        super().__init__(master)
        self.firm_name = firm_name
        self.db = db_conn
        self.on_logout = on_logout
        
        # Configure grid for sidebar and main content
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        # ── Sidebar ─────────────────────────────────────────────────
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#1a1a2e")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)
        
        # Sidebar internal scrollable area
        self.sidebar_scroll = ctk.CTkScrollableFrame(
            self.sidebar_frame, fg_color="transparent",
            scrollbar_button_color="#2d2d54", scrollbar_button_hover_color="#3d3d74"
        )
        self.sidebar_scroll.pack(fill="both", expand=True, padx=0, pady=0)
        
        self._build_sidebar()
        
        # ── Main Content Area ───────────────────────────────────────
        self.main_content = ctk.CTkFrame(self, fg_color="#f0f2f5")
        self.main_content.grid(row=0, column=1, sticky="nsew")
        self.main_content.grid_rowconfigure(0, weight=1)
        self.main_content.grid_columnconfigure(0, weight=1)
        
        self.current_frame = None
        self._active_menu = None  # Track currently expanded menu
        self.show_summary()  # Default view
    
    # ────────────────────────────────────────────────────────────────
    # SIDEBAR CONSTRUCTION
    # ────────────────────────────────────────────────────────────────
    
    def _build_sidebar(self):
        parent = self.sidebar_scroll
        
        # ── Firm name / logo area ──
        firm_header = ctk.CTkFrame(parent, fg_color="#16213e", corner_radius=8)
        firm_header.pack(fill="x", padx=8, pady=(10, 15))
        
        firm_icon = ctk.CTkLabel(firm_header, text="🏢", font=("", 25))
        firm_icon.pack(side="left", padx=(10, 5), pady=8)
        
        firm_label = ctk.CTkLabel(
            firm_header, text=self.firm_name, 
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color="#e0e0e0", wraplength=160, anchor="w"
        )
        firm_label.pack(side="left", padx=5, pady=8, fill="x", expand=True)
        
        # ── Menu Items ──
        # 1. Home
        self._add_menu_item(parent, "🏠", "Home", self.show_summary)
        
        # 2. Parties (Direct click to Buyer Directory)
        self._add_menu_item(parent, "👥", "Party Details", self.show_parties)
        
        # 3. Brokers (Expandable Menu Group)
        self._add_expandable_menu(parent, "🤝", "Brokers", [
            ("🧾 Broker Bills", self.show_broker_bills),
            ("📋 Manage Brokers", self.show_brokers),
        ])
        
        # 4. Items
        self._add_menu_item(parent, "📦", "Items", self.show_items, has_plus=True, plus_cmd=self.add_item)
        
        # 5. Sales (Expandable)
        self._add_expandable_menu(parent, "📄", "Sales", [
            ("Sale Invoices", self.show_sales),
            ("New Sale Invoice", self.show_billing),
            ("Payment-In", self.show_payment_in),
        ])
        
        # 6. Purchasing (Expandable)
        self._add_expandable_menu(parent, "🛒", "Purchasing", [
            ("Add Mandi Purchase", self.show_purchases),
            ("Add TAX-PAID Purchase", self.show_purchases),
            ("Payment-Out", self.show_payment_out),
        ])
        # 7. Expenses
        self._add_menu_item(parent, "💰", "Expenses", self.show_expenses)
        
        # 8. Reports
        self._add_menu_item(parent, "📊", "Reports", self.show_reports)
        
        # 9. Firm Profile
        self._add_menu_item(parent, "🏢", "Firm Settings", self.show_firm_settings)
        
        # ── Spacer ──
        spacer = ctk.CTkFrame(parent, fg_color="transparent", height=30)
        spacer.pack(fill="x")
        
        # ── Logout button ──
        logout_btn = ctk.CTkButton(
            parent, text="🔓 Logout", command=self.on_logout,
            fg_color="#c0392b", hover_color="#e74c3c",
            height=36, font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=8
        )
        logout_btn.pack(fill="x", padx=8, pady=(5, 15))
    
    def _add_menu_item(self, parent, icon, text, command, has_plus=False, plus_cmd=None):
        """Create a single sidebar menu item."""
        frame = ctk.CTkFrame(parent, fg_color="transparent", height=36)
        frame.pack(fill="x", padx=4, pady=1)
        frame.pack_propagate(False)
        
        btn = ctk.CTkButton(
            frame, text=f"  {icon}  {text}", anchor="w",
            command=command, font=ctk.CTkFont(size=16),
            fg_color="transparent", hover_color="#2d2d54",
            text_color="#c8c8d4", height=34, corner_radius=6
        )
        btn.pack(side="left", fill="x", expand=True, padx=2)
        
        if has_plus and plus_cmd:
            plus_btn = ctk.CTkButton(
                frame, text="+", width=30, height=28,
                command=plus_cmd, font=ctk.CTkFont(size=19, weight="bold"),
                fg_color="transparent", hover_color="#2d2d54",
                text_color="#7f8fa6", corner_radius=6
            )
            plus_btn.pack(side="right", padx=2)
    
    def _add_expandable_menu(self, parent, icon, text, sub_items):
        """Create an expandable sidebar menu with sub-items."""
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", padx=4, pady=1)
        
        # Sub-items frame (hidden initially)
        sub_frame = ctk.CTkFrame(container, fg_color="transparent")
        is_expanded = [False]
        
        # Header button with chevron
        header_frame = ctk.CTkFrame(container, fg_color="transparent", height=36)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        chevron_label = ctk.CTkLabel(header_frame, text="▸", font=("", 14), text_color="#7f8fa6", width=16)
        chevron_label.pack(side="right", padx=(0, 8))
        
        def toggle_expand():
            if is_expanded[0]:
                sub_frame.pack_forget()
                chevron_label.configure(text="▸")
                is_expanded[0] = False
            else:
                sub_frame.pack(fill="x", after=header_frame)
                chevron_label.configure(text="▾")
                is_expanded[0] = True
        
        header_btn = ctk.CTkButton(
            header_frame, text=f"  {icon}  {text}", anchor="w",
            command=toggle_expand, font=ctk.CTkFont(size=16),
            fg_color="transparent", hover_color="#2d2d54",
            text_color="#c8c8d4", height=34, corner_radius=6
        )
        header_btn.pack(side="left", fill="x", expand=True, padx=2)
        
        # Sub-items
        for sub_text, sub_cmd in sub_items:
            sub_btn = ctk.CTkButton(
                sub_frame, text=f"      {sub_text}", anchor="w",
                command=sub_cmd, font=ctk.CTkFont(size=15),
                fg_color="transparent", hover_color="#2d2d54",
                text_color="#8e99a9", height=34, corner_radius=4
            )
            sub_btn.pack(fill="x", padx=(20, 4), pady=0)
    
    # ────────────────────────────────────────────────────────────────
    # NAVIGATION METHODS
    # ────────────────────────────────────────────────────────────────
    
    def change_appearance_mode(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)

    def clear_main_content(self):
        if self.current_frame is not None:
            self.current_frame.destroy()

    def show_summary(self):
        from ui.dashboard_summary import DashboardSummary
        self.clear_main_content()
        self.current_frame = DashboardSummary(self.main_content, self.db, self.firm_name, self)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_firm_settings(self):
        from ui.firm_settings import FirmSettings
        self.clear_main_content()
        self.current_frame = FirmSettings(self.main_content, self.firm_name)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_billing(self):
        from ui.billing_form import BillingForm
        self.clear_main_content()
        self.current_frame = BillingForm(self.main_content, self.db, self.firm_name)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_purchases(self):
        from ui.sheets_view import SheetsView
        self.clear_main_content()
        self.current_frame = SheetsView(self.main_content, self.db, "Purchases")
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_sales(self):
        from ui.sheets_view import SheetsView
        self.clear_main_content()
        self.current_frame = SheetsView(self.main_content, self.db, "Sales")
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_stock(self):
        from ui.sheets_view import SheetsView
        self.clear_main_content()
        self.current_frame = SheetsView(self.main_content, self.db, "Stock")
        self.current_frame.grid(row=0, column=0, sticky="nsew")
        
    def show_buyers(self):
        from ui.entities_view import EntitiesView
        self.clear_main_content()
        self.current_frame = EntitiesView(self.main_content, self.db, "Buyers")
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_brokers(self):
        from ui.entities_view import EntitiesView
        self.clear_main_content()
        self.current_frame = EntitiesView(self.main_content, self.db, "Brokers")
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_broker_bills(self):
        from ui.broker_bills_view import BrokerBillsView
        self.clear_main_content()
        self.current_frame = BrokerBillsView(self.main_content, self.db)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_parties(self):
        from ui.entities_view import EntitiesView
        self.clear_main_content()
        self.current_frame = EntitiesView(self.main_content, self.db, "Buyers")
        self.current_frame.grid(row=0, column=0, sticky="nsew")
    
    def show_items(self):
        from ui.item_management import ItemManagement
        self.clear_main_content()
        self.current_frame = ItemManagement(self.main_content, self.db)
        self.current_frame.grid(row=0, column=0, sticky="nsew")
    
    def add_item(self):
        from ui.item_management import ItemManagement
        self.clear_main_content()
        self.current_frame = ItemManagement(self.main_content, self.db)
        self.current_frame.grid(row=0, column=0, sticky="nsew")
        self.current_frame.add_item_dialog()
    
    def show_payment_in(self):
        """Placeholder — will open Payment-In form in Phase 4."""
        from ui.sheets_view import SheetsView
        self.clear_main_content()
        self.current_frame = SheetsView(self.main_content, self.db, "Sales")
        self.current_frame.grid(row=0, column=0, sticky="nsew")
    
    def show_payment_out(self):
        """Placeholder — will open Payment-Out form in Phase 4."""
        from ui.sheets_view import SheetsView
        self.clear_main_content()
        self.current_frame = SheetsView(self.main_content, self.db, "Purchases")
        self.current_frame.grid(row=0, column=0, sticky="nsew")
    
    def show_expenses(self):
        """Placeholder — will open Expenses view in Phase 4."""
        pass
    
    def show_reports(self):
        """Placeholder — will open Reports view in Phase 5."""
        self.show_summary()