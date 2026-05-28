import customtkinter as ctk
from tkinter import ttk
import tkinter.messagebox as messagebox
from ui.components import apply_modern_treeview_style

class EntitiesView(ctk.CTkFrame):
    def __init__(self, master, db, entity_type, *args, **kwargs):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.entity_type = entity_type  # Restored native state string tracking
        self.init_ui()
        self.load_data()

    def init_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # ── Header Area ──
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        
        title_text = f"👥 {self.entity_type} Directory"
        ctk.CTkLabel(
            self.header_frame, 
            text=title_text, 
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold")
        ).pack(side="left")
        
        # ── Table Container Area ──
        self.tree_frame = ctk.CTkFrame(self)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.tree_frame.grid_rowconfigure(0, weight=1)
        self.tree_frame.grid_columnconfigure(0, weight=1)
        
        # Dynamically matches structure models with an Action column pinned at the edge
        if self.entity_type == "Brokers":
            self.columns = ("Name", "Mobile", "Role", "Category", "Action")
        else:
            self.columns = ("Name", "City", "GSTIN", "Mobile", "Action")
            
        self.tree = ttk.Treeview(self.tree_frame, columns=self.columns, show="headings", height=15)
        
        for col in self.columns:
            self.tree.heading(col, text=col)
            
        self.tree.column("Action", width=100, anchor="center")
        
        apply_modern_treeview_style()
        self.tree.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        
        self.tree.bind("<ButtonRelease-1>", self.handle_tree_click)

    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        if self.entity_type == "Brokers":
            brokers = self.db.get_all_brokers_data()
            for b in brokers:
                self.tree.insert("", "end", iid=str(b['id']), values=(
                    b.get('name', ''),
                    b.get('mobile', ''),
                    b.get('role', ''),
                    b.get('category', ''),
                    "❌ Delete"
                ))
        else:
            buyers = self.db.get_all_buyers_data()
            for b in buyers:
                self.tree.insert("", "end", iid=str(b['id']), values=(
                    b.get('name', ''),
                    b.get('city', ''),
                    b.get('gstin', ''),
                    b.get('mobile', ''),
                    "❌ Delete"
                ))

    def handle_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            if column == "#5":  # Pinned rightmost index for both datasets
                record_id = self.tree.identify_row(event.y)
                if record_id:
                    self.confirm_deletion(record_id)

            def confirm_deletion(self, record_id):
                msg = f"Are you sure you want to permanently remove this record from your {self.entity_type} directory?"
                reply = messagebox.askyesno('Confirm Deletion', msg)
                if reply:
                    if self.entity_type == "Brokers":
                        self.db.delete_broker(record_id)
                    else:
                        self.db.delete_buyer(record_id)
                    self.load_data()