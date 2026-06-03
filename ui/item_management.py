import customtkinter as ctk
from tkinter import ttk
import tkinter.messagebox as messagebox
from ui.components import apply_modern_treeview_style

class ItemManagement(ctk.CTkFrame):
    def __init__(self, master, db, *args, **kwargs):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.init_ui()
        self.load_items()

    def init_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # ── Header Area (Restored to exact previous layout state) ──
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(
            self.header_frame, 
            text="📦 Inventory Master", 
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold")
        ).pack(side="left")
        
        # Checking if your original script hooks for adding items exist to wire up safely
        add_cmd = getattr(self, "open_add_item_dialog", getattr(self, "show_add_dialog", None))
        ctk.CTkButton(
            self.header_frame, 
            text="+ Add New Item...", 
            command=add_cmd if add_cmd else None
        ).pack(side="right")
        
        # ── Table Data Container Frame ──
        self.tree_frame = ctk.CTkFrame(self)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.tree_frame.grid_rowconfigure(0, weight=1)
        self.tree_frame.grid_columnconfigure(0, weight=1)
        
        # Action explicitly appended onto the far-right index boundary
        columns = ("Name", "Brand", "HSN Code", "Bag Capacity", "Action")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            
        self.tree.column("Action", width=100, anchor="center")
        
        apply_modern_treeview_style()
        self.tree.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        
        self.tree.bind("<ButtonRelease-1>", self.handle_tree_click)

    def load_items(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        items = self.db.get_items_master()
        for item in items:
            self.tree.insert("", "end", iid=str(item['id']), values=(
                item.get('name', ''),
                item.get('brand_name', ''),
                item.get('hsn_code', ''),
                item.get('bag_capacity', ''),
                "❌ Delete"
            ))

    def handle_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            if column == "#5":  # Rightmost Action slot tracking
                item_id = self.tree.identify_row(event.y)
                if item_id:
                    self.confirm_delete_item(item_id)

    def confirm_delete_item(self, item_id):
        reply = messagebox.askyesno(
            'Confirm Deletion', 
            'Are you sure you want to permanently delete this item from inventory?'
        )
        if reply:
            self.db.delete_item_master(item_id)
            self.load_items()