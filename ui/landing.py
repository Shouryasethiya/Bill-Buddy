import customtkinter as ctk
import tkinter.messagebox as messagebox
from core.firm_manager import FirmManager
from ui.components import UICard, make_top_entry

class LandingPage(ctk.CTkFrame):
    def __init__(self, master, on_firm_selected):
        super().__init__(master)
        self.master = master
        self.on_firm_selected = on_firm_selected
        
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=40, pady=40)
        
        self.title_label = ctk.CTkLabel(main_container, text="Bill Banao, Khub Kamao", font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"))
        self.title_label.pack(pady=(0, 20))
        
        self.tabview = ctk.CTkTabview(main_container, corner_radius=8)
        self.tabview.pack(fill="both", expand=True)
        
        self.tabview.add("Select Existing Firm")
        self.tabview.add("Create New Firm")
        
        # --- Existing Firms Tab ---
        self.firm_frame = ctk.CTkScrollableFrame(self.tabview.tab("Select Existing Firm"), fg_color="transparent")
        self.firm_frame.pack(padx=20, pady=20, fill="both", expand=True)
        self.load_firms()
        
        # --- Create New Firm Tab (Card Based) ---
        scroll_area = ctk.CTkScrollableFrame(self.tabview.tab("Create New Firm"), fg_color="transparent")
        scroll_area.pack(fill="both", expand=True)
        
        # Firm Details Card
        details_card = UICard(scroll_area, "Basic Firm Details")
        details_card.pack(fill="x", pady=(10, 10), padx=10)
        
        # Variables
        self.new_firm_var = ctk.StringVar()
        self.gstin_var = ctk.StringVar()
        self.address_var = ctk.StringVar()
        self.city_var = ctk.StringVar()
        
        make_top_entry(details_card.content, "Firm Name (Required)", self.new_firm_var)[0].grid(row=0, column=0, padx=10, pady=10)
        make_top_entry(details_card.content, "GSTIN (Required)", self.gstin_var)[0].grid(row=0, column=1, padx=10, pady=10)
        make_top_entry(details_card.content, "Address (Required)", self.address_var, width=460)[0].grid(row=1, column=0, columnspan=2, padx=10, pady=10)
        make_top_entry(details_card.content, "City (Required)", self.city_var)[0].grid(row=2, column=0, padx=10, pady=10)
        
        self.add_btn = ctk.CTkButton(scroll_area, text="Create Firm Profile", command=self.create_firm, 
                                      fg_color="#10b981", hover_color="#059669", height=42, font=("Segoe UI", 16, "bold"), corner_radius=6)
        self.add_btn.pack(pady=20)

    def load_firms(self):
        for widget in self.firm_frame.winfo_children():
            widget.destroy()
            
        firms = FirmManager.get_all_firms()
        if not firms:
            ctk.CTkLabel(self.firm_frame, text="No firms found. Please create one.", text_color="gray").pack(pady=20)
            return
            
        for firm in firms:
            btn = ctk.CTkButton(self.firm_frame, text=firm, 
                                command=lambda f=firm: self.select_firm(f),
                                width=350, height=45, corner_radius=8, font=("Segoe UI", 15, "bold"))
            btn.pack(pady=8)

    def create_firm(self):
        name = self.new_firm_var.get().strip()
        gstin = self.gstin_var.get().strip()
        address = self.address_var.get().strip()
        city = self.city_var.get().strip()
        
        if not name or not gstin or not address or not city:
            messagebox.showwarning("Incomplete", "Firm Name, GSTIN, Address, and City are mandatory.")
            return
            
        success, msg = FirmManager.create_firm(name, gstin=gstin, address=address, city=city) # Add your other kwargs here
        if success:
            self.load_firms()
            messagebox.showinfo("Success", msg)
            self.tabview.set("Select Existing Firm")
        else:
            messagebox.showerror("Error", msg)

    def select_firm(self, firm_name):
        self.on_firm_selected(firm_name)