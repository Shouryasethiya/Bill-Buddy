import customtkinter as ctk
import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class DashboardSummary(ctk.CTkFrame):
    """Premium enterprise-grade dashboard featuring heavily optimized batch I/O operations,
    distinct color-coordinated split header cards, and Lakhs-scaled performance charts."""
    
    # ── Modern SaaS Design Palette (Dynamic Light/Dark Support) ──
    THEME_COLORS = {
        "bg_app":           ("#f8fafc", "#0f172a"),
        "border":           ("#e2e8f0", "#334155"),
        "text_main":        ("#0f172a", "#f8fafc"),
        "text_muted":       ("#64748b", "#94a3b8"),
        "accent_green":     ("#10b981", "#34d399"),
        "bg_qa_highlight":  ("#dfeef8", "#0b192c"), 
    }

    CARD_CONFIG = {
        "revenue":    {"icon": "💰", "color": "#6366f1", "badge_bg": ("#e0e7ff", "#252a5c"), "header_bg": ("#d3defa", "#1d244a"), "label": "Total Revenue"},
        "receivable": {"icon": "📥", "color": "#10b981", "badge_bg": ("#ecfdf5", "#13342b"), "header_bg": ("#bcf7e4", "#11382e"), "label": "Receivable"},
        "payable":    {"icon": "📤", "color": "#ef4444", "badge_bg": ("#fef2f2", "#3c1e1e"), "header_bg": ("#f7d7d7", "#421d1d"), "label": "Payable"},
        "invoices":   {"icon": "📋", "color": "#8b5cf6", "badge_bg": ("#f5f3ff", "#2e2552"), "header_bg": ("#dfd7ff", "#271e47"), "label": "Invoices Issued"},
        "buyers":     {"icon": "👥", "color": "#f59e0b", "badge_bg": ("#fffbeb", "#3d2e14"), "header_bg": ("#faefc9", "#402e12"), "label": "Active Buyers"},
        "stock":      {"icon": "📦", "color": "#06b6d4", "badge_bg": ("#ecfeff", "#12363b"), "header_bg": ("#bef5f7", "#11353c"), "label": "Stock Items"}
    }
    
    def __init__(self, master, db, firm_name, dashboard_ref=None):
        super().__init__(master, fg_color=self.THEME_COLORS["bg_app"][0])
        self.db = db
        self.firm_name = firm_name
        self.dashboard_ref = dashboard_ref
        
        # Configure layout constraints
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)  
        
        # ── Unified Header Block ──
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))
        header_frame.grid_columnconfigure(0, weight=1)
        
        title_cluster = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_cluster.grid(row=0, column=0, sticky="w")
        
        greeting = self._get_greeting()
        lbl_title = ctk.CTkLabel(
            title_cluster, text=f"{greeting}, {self.firm_name}",
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color=self.THEME_COLORS["text_main"]
        )
        lbl_title.pack(anchor="w")
        
        date_label = ctk.CTkLabel(
            title_cluster,
            text=datetime.date.today().strftime("%A, %d %B %Y"),
            font=ctk.CTkFont(family="Segoe UI", size=14), 
            text_color=self.THEME_COLORS["text_muted"]
        )
        date_label.pack(anchor="w", pady=(2, 0))

        # Core database fast state batch sync
        self._fetch_data()
        
        # ── KPI Summary Cards Row ──
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=12)
        for i in range(6):
            cards_frame.grid_columnconfigure(i, weight=1)
        
        self._build_card(cards_frame, 0, f"₹ {self.total_revenue:,.2f}", "revenue")
        self._build_card(cards_frame, 1, f"₹ {self.total_receivable:,.2f}", "receivable")
        self._build_card(cards_frame, 2, f"₹ {self.total_payable:,.2f}", "payable")
        self._build_card(cards_frame, 3, f"{self.total_invoices}", "invoices")
        self._build_card(cards_frame, 4, f"{self.total_buyers}", "buyers")
        self._build_card(cards_frame, 5, f"{self.total_stock_items}", "stock")
        
        # ── Workspace Panels Layout ──
        workspace_frame = ctk.CTkFrame(self, fg_color="transparent")
        workspace_frame.grid(row=2, column=0, sticky="nsew", padx=24, pady=(10, 20))
        workspace_frame.grid_columnconfigure(0, weight=3) 
        workspace_frame.grid_columnconfigure(1, weight=1) 
        workspace_frame.grid_rowconfigure(0, weight=1)
        
        # Left Workspace Side: Sales Analytics Card (Split UI Layout)
        chart_card = ctk.CTkFrame(workspace_frame, corner_radius=16, 
                                  fg_color="transparent", border_width=1, 
                                  border_color=self.THEME_COLORS["border"])
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=0)
        
        # RESTORED: Original header background color, removed borders
        chart_header = ctk.CTkFrame(chart_card, corner_radius=14, fg_color=("#deeaf6", "#1e294b"))
        chart_header.pack(fill="x", side="top", padx=4, pady=4)
        
        ctk.CTkLabel(
            chart_header, text="📈 Monthly Sales Performance",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), 
            text_color=self.THEME_COLORS["text_main"]
        ).pack(side="left", padx=16, pady=8)
        
        # Transparent Data Panel Background
        self._draw_sales_chart(chart_card)
        
        # Right Workspace Side: Management Stack Utility Panel
        right_panel = ctk.CTkFrame(workspace_frame, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(12, 0), pady=0)
        right_panel.grid_rowconfigure(0, weight=0) 
        right_panel.grid_rowconfigure(1, weight=1) 
        
        # Highlighted Quick Actions Card Frame
        qa_card = ctk.CTkFrame(right_panel, corner_radius=16, fg_color=self.THEME_COLORS["bg_qa_highlight"],
                               border_width=1, border_color=self.THEME_COLORS["border"])
        qa_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        
        # RESTORED: Original header background color, removed borders
        qa_header = ctk.CTkFrame(qa_card, corner_radius=14, fg_color=("#a9d6f5", "#0c4a6e"))
        qa_header.pack(fill="x", side="top", padx=4, pady=4)
        
        ctk.CTkLabel(
            qa_header, text="⚡ Quick Operations",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), 
            text_color=self.THEME_COLORS["text_main"]
        ).pack(padx=16, pady=8, anchor="w")
        
        actions_body = ctk.CTkFrame(qa_card, fg_color="transparent")
        actions_body.pack(fill="x", padx=12, pady=(6, 12))
        
        actions = [
            ("➕ Add New Sale",      "#FF4D00","#EA7D56", self._go_billing),
            ("➕ Record Purchase",   "#10b981", "#059669", self._go_purchase),
            ("👥 Register Party",    "#8b5cf6", "#7c3aed", self._go_parties),
            ("📦 Add New Item",      "#f59e0b", "#d97706", self._go_items),
        ]
        
        for text, fg, hover, cmd in actions:
            btn = ctk.CTkButton(
                actions_body, text=text, command=cmd,
                fg_color=fg, hover_color=hover,
                text_color="white", 
                height=40, corner_radius=10,
                font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
                anchor="w"
            )
            btn.pack(fill="x", padx=4, pady=4)
        
        # Recent Invoices Ledger Card
        recent_card = ctk.CTkFrame(right_panel, corner_radius=16, fg_color="transparent",
                                   border_width=1, border_color=self.THEME_COLORS["border"])
        recent_card.grid(row=1, column=0, sticky="nsew")
        
        # RESTORED: Original header background color, removed borders
        recent_header = ctk.CTkFrame(recent_card, corner_radius=14, fg_color=("#deeaf6", "#293648"))
        recent_header.pack(fill="x", side="top", padx=4, pady=4)
        
        ctk.CTkLabel(
            recent_header, text="🕐 Recent Invoices",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), 
            text_color=self.THEME_COLORS["text_main"]
        ).pack(padx=16, pady=8, anchor="w")
        
        self._show_recent_invoices(recent_card)
    
    # ────────────────────────────────────────────────────────────────
    # DATA INTERACTION & ACQUISITION LAYER
    # ────────────────────────────────────────────────────────────────
    
    def _fetch_data(self):
        with self.db.get_connection() as conn:
            res_sales = conn.execute("SELECT IFNULL(SUM(amount), 0), COUNT(*) FROM sales").fetchone()
            self.total_revenue = res_sales[0]
            self.total_invoices = res_sales[1]
            
            self.total_buyers = conn.execute("SELECT COUNT(*) FROM buyers").fetchone()[0]
            self.total_stock_items = conn.execute("SELECT COUNT(*) FROM stock").fetchone()[0]
            
            self.total_receivable = conn.execute("SELECT IFNULL(SUM(amount), 0) FROM sales WHERE payment_status = 'Pending'").fetchone()[0]
            self.total_payable = conn.execute("SELECT IFNULL(SUM(amount), 0) FROM purchases WHERE payment_status = 'Pending'").fetchone()[0]
    
    def _get_monthly_sales(self):
        months, values = [], []
        today = datetime.date.today()
        
        month_strs = []
        month_names = []
        
        for i in range(5, -1, -1):
            year = today.year
            month = today.month - i
            while month <= 0:
                month += 12
                year -= 1
            target = datetime.date(year, month, 1)
            month_names.append(target.strftime("%b %Y"))
            month_strs.append(target.strftime("%m%Y"))
            
        placeholders = ",".join(["?"] * len(month_strs))
        query = f"SELECT SUBSTR(date, 3, 6), SUM(amount) FROM sales WHERE SUBSTR(date, 3, 6) IN ({placeholders}) GROUP BY SUBSTR(date, 3, 6)"
        
        sales_map = {}
        with self.db.get_connection() as conn:
            results = conn.execute(query, month_strs).fetchall()
            for m_str, amt in results:
                sales_map[m_str] = amt if amt is not None else 0.0

        for m_str in month_strs:
            values.append(float(sales_map.get(m_str, 0.0)) / 100000.0)
        
        return month_names, values
    
    # ────────────────────────────────────────────────────────────────
    # VISUAL COMPONENT BUILDERS (UI)
    # ────────────────────────────────────────────────────────────────
    
    def _build_card(self, parent, col, value, color_key):
        cfg = self.CARD_CONFIG[color_key]
        
        card = ctk.CTkFrame(parent, corner_radius=14, 
                            fg_color="transparent",
                            border_width=1, border_color=self.THEME_COLORS["border"])
        card.grid(row=0, column=col, padx=6, pady=6, sticky="nsew")
        
        header_frame = ctk.CTkFrame(card, corner_radius=10, fg_color=cfg["header_bg"])
        header_frame.pack(fill="x", side="top", padx=4, pady=4)
        
        icon_badge = ctk.CTkLabel(
            header_frame, text=cfg["icon"], font=("Segoe UI", 14),
            width=26, height=26, corner_radius=6, fg_color=cfg["badge_bg"]
        )
        icon_badge.pack(side="left", padx=8, pady=6)
        
        title_lbl = ctk.CTkLabel(
            header_frame, text=cfg["label"], 
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=self.THEME_COLORS["text_main"]
        )
        title_lbl.pack(side="left", padx=(0, 8), pady=6)
        
        val_lbl = ctk.CTkLabel(
            card, text=value, 
            font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold"),
            text_color=self.THEME_COLORS["text_main"]
        )
        val_lbl.pack(anchor="w", padx=16, pady=(10, 14))
    
    def _draw_sales_chart(self, parent):
        """UPDATED: Reverted from Line Graph back to a Bar Graph structure."""
        months, values = self._get_monthly_sales()
        
        fig = Figure(figsize=(6, 2.7), dpi=100, facecolor='none')
        ax = fig.add_subplot(111)
        ax.set_facecolor('none')
        
        bar_color = ["#6CFFFD"]
        bars = ax.bar(months, values, color=bar_color, width=0.5, edgecolor="#4A4A4A", alpha=0.85)
        
        max_val = max(values) if values and max(values) > 0 else 1.0
        for bar, val in zip(bars, values):
            if val > 0:
                ax.text(
                    bar.get_x() + bar.get_width()/2., 
                    bar.get_height() + (max_val * 0.03),
                    f'₹{val:.2f}L', ha='center', va='bottom', 
                    fontsize=9, weight='bold', color='#475569'
                )
        
        ax.set_ylabel('Total Revenue (₹ in Lakhs)', fontsize=12, color="#0464eb", weight='bold')
        ax.tick_params(axis='both', labelsize=11, colors="#042f6c", length=0)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color("#000000")
        ax.spines['bottom'].set_color("#000000")
        ax.spines['bottom'].set_linewidth(1)
        
        ax.grid(axis='y', linestyle=':', alpha=0.8, color="#de440c")
        fig.tight_layout(pad=2.0)
        
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=14, pady=(6, 14))
    
    def _show_recent_invoices(self, parent):
        with self.db.get_connection() as conn:
            recent = conn.execute(
                "SELECT bill_no, party, amount FROM sales ORDER BY id DESC LIMIT 4"
            ).fetchall()
        
        if not recent:
            lbl = ctk.CTkLabel(parent, text="No active invoices logged", 
                               text_color=self.THEME_COLORS["text_muted"],
                               font=ctk.CTkFont(family="Segoe UI", size=12))
            lbl.pack(pady=40)
            return
        
        records_body = ctk.CTkFrame(parent, fg_color="transparent")
        records_body.pack(fill="both", expand=True, padx=12, pady=(6, 12))
        
        for row in recent:
            b_no = row[0]
            party = row[1]
            amount = row[2]

            item_frame = ctk.CTkFrame(records_body, fg_color="transparent", height=38)
            item_frame.pack(fill="x", padx=4, pady=2)
            item_frame.pack_propagate(False)
            
            info_lbl = ctk.CTkLabel(
                item_frame, text=f"#{b_no}  •  {party}", 
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color=self.THEME_COLORS["text_main"], anchor="w"
            )
            info_lbl.pack(side="left", padx=4, expand=True, fill="x")
            
            amt_lbl = ctk.CTkLabel(
                item_frame, text=f"₹{float(amount):,.2f}",
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color=self.THEME_COLORS["accent_green"], anchor="e"
            )
            amt_lbl.pack(side="right", padx=4)
            
    # ────────────────────────────────────────────────────────────────
    # NAVIGATION LAYER
    # ────────────────────────────────────────────────────────────────
    
    def _go_billing(self):
        if self.dashboard_ref: self.dashboard_ref.show_billing()
    
    def _go_purchase(self):
        if self.dashboard_ref: self.dashboard_ref.show_purchases()
    
    def _go_parties(self):
        if self.dashboard_ref: self.dashboard_ref.show_parties()
    
    def _go_items(self):
        if self.dashboard_ref: self.dashboard_ref.show_items()
        
    def _get_greeting(self):
        hour = datetime.datetime.now().hour
        if hour < 12:   return "Good Morning"
        elif hour < 17: return "Good Afternoon"
        else:           return "Good Evening"