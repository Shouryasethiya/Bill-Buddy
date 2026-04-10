import customtkinter as ctk
import tkinter.ttk as ttk

# ── Standard Modern Theme Colors ──
CARD_BG = ("#ffffff", "#1e1e2d")
CARD_BORDER = ("#e5e7eb", "#2d2d44")
TEXT_MAIN = ("#111827", "#f9fafb")
TEXT_SUB = ("#6b7280", "#a1a1aa")
FONT_FAMILY = "Segoe UI"

class UICard(ctk.CTkFrame):
    """A modern, rounded card container with a built-in header."""
    def __init__(self, master, title, **kwargs):
        super().__init__(
            master, 
            corner_radius=8, 
            fg_color=CARD_BG, 
            border_width=1, 
            border_color=CARD_BORDER, 
            **kwargs
        )
        self.header = ctk.CTkLabel(
            self, 
            text=title, 
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"), 
            text_color=TEXT_MAIN
        )
        self.header.pack(anchor="w", padx=20, pady=(15, 5))
        
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=20, pady=(0, 20))


def make_top_entry(parent, label_text, var, state="normal", width=220):
    group = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(
        group, 
        text=label_text, 
        text_color=TEXT_SUB, 
        font=ctk.CTkFont(family=FONT_FAMILY, size=12)
    ).pack(anchor="w", pady=(0, 2))
    
    ent = ctk.CTkEntry(
        group, 
        textvariable=var, 
        state=state, 
        width=width, 
        height=36, 
        corner_radius=6, 
        border_width=1
    )
    ent.pack(anchor="w", fill="x")
    return group, ent


def apply_modern_treeview_style():
    """Applies a clean, flat, modern dark SaaS header style to all standard Tkinter Treeview Data Grids application-wide."""
    style = ttk.Style()
    
    # CRITICAL: Switch theme context to "clam" to override OS native widget locks safely
    style.theme_use("clam")
    
    # ── Main Data Rows ──
    style.configure(
        "Treeview",
        background="#ffffff",
        foreground="#1e293b",       # Modern Slate text
        fieldbackground="#ffffff",
        rowheight=42,               # Spacious modern row height padding
        font=("Segoe UI", 13),
        borderwidth=0
    )
    
    # ── Header Rows (Dark Style matching your sidebar layout perfectly) ──
    style.configure(
        "Treeview.Heading",
        background="#1a1a2e",       # Sleek navy matching your sidebar theme
        foreground="#ffffff",       # White crisp header text
        font=("Segoe UI", 13, "bold"),
        padding=(10, 8),            # Comfortable vertical/horizontal header space
        borderwidth=0,
        relief="flat"               # Eliminates old native 3D border lines
    )
    
    # Hover animation state mapping on header columns
    style.map(
        "Treeview.Heading",
        background=[('active', '#24243e')],
        foreground=[('active', '#ffffff')]
    )
    
    # Row selection premium tint mapping
    style.map(
        "Treeview",
        background=[('selected', '#e0e7ff')], # Soft premium indigo selection highlight
        foreground=[('selected', '#1e293b')]  # Retain deep slate text readability
    )