import customtkinter as ctk
import tkinter.messagebox as messagebox
import json
import shutil
import os
from core.firm_manager import FirmManager
from core.config import FIRMS_DIR
from ui.components import UICard, make_top_entry

class FirmSettings(ctk.CTkFrame):
    def __init__(self, master, firm_name):
        super().__init__(master, fg_color="transparent")
        self.firm_name = firm_name
        self.config_data = FirmManager.get_firm_config(firm_name)
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew", padx=20, pady=10)
        
        header_frame = ctk.CTkFrame(container, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header_frame, text=f"Firm Profile: {firm_name}", font=("Segoe UI", 24, "bold")).pack(side="left")

        # ── Basic Details Card ──
        basic_card = UICard(container, "Basic Details")
        basic_card.pack(fill="x", pady=10)
        
        self.address_var = ctk.StringVar(value=self.config_data.get("address", ""))
        self.city_var = ctk.StringVar(value=self.config_data.get("city", ""))
        self.gstin_var = ctk.StringVar(value=self.config_data.get("gstin", ""))
        
        make_top_entry(basic_card.content, "Full Address", self.address_var, width=400)[0].grid(row=0, column=0, columnspan=2, padx=10, pady=10)
        make_top_entry(basic_card.content, "City", self.city_var)[0].grid(row=0, column=2, padx=10, pady=10)
        make_top_entry(basic_card.content, "GSTIN Number", self.gstin_var)[0].grid(row=0, column=3, padx=10, pady=10)

        # Billing Number Settings
        self.prefix_var = ctk.StringVar(value=self.config_data.get("invoice_prefix", ""))
        self.start_bill_no_var = ctk.StringVar(value=str(self.config_data.get("start_bill_no", "1")))
        make_top_entry(basic_card.content, "Custom Invoice Prefix", self.prefix_var)[0].grid(row=1, column=0, padx=10, pady=10)
        make_top_entry(basic_card.content, "Starting Bill Number", self.start_bill_no_var)[0].grid(row=1, column=1, padx=10, pady=10)

        # ── FIX: Added Hindi & Subtitle UI Components ──
        subtitle_card = UICard(container, "Localization & Document Subtitles")
        subtitle_card.pack(fill="x", pady=10)

        self.hindi_name_var = ctk.StringVar(value=self.config_data.get("hindi_firm_name", ""))
        self.hindi_sub_var = ctk.StringVar(value=self.config_data.get("hindi_subtitle", ""))
        self.english_sub_var = ctk.StringVar(value=self.config_data.get("english_subtitle", ""))

        make_top_entry(subtitle_card.content, "Firm Name (Hindi)", self.hindi_name_var)[0].grid(row=0, column=0, padx=10, pady=10)
        make_top_entry(subtitle_card.content, "Document Subtitle (English)", self.english_sub_var)[0].grid(row=0, column=1, padx=10, pady=10)
        make_top_entry(subtitle_card.content, "Document Subtitle (Hindi)", self.hindi_sub_var)[0].grid(row=0, column=2, padx=10, pady=10)

        # ── Contact & Licensing Card ──
        contact_card = UICard(container, "Contact & Licensing")
        contact_card.pack(fill="x", pady=10)
        
        self.phone_var = ctk.StringVar(value=self.config_data.get("phone", ""))
        self.phone2_var = ctk.StringVar(value=self.config_data.get("phone2", ""))
        self.phone3_var = ctk.StringVar(value=self.config_data.get("phone3", ""))
        self.fssai_var = ctk.StringVar(value=self.config_data.get("fssai", ""))
        self.mandi_var = ctk.StringVar(value=self.config_data.get("mandi_no", ""))
        
        make_top_entry(contact_card.content, "Primary Mobile", self.phone_var)[0].grid(row=0, column=0, padx=10, pady=10)
        make_top_entry(contact_card.content, "Secondary Mobile", self.phone2_var)[0].grid(row=0, column=1, padx=10, pady=10)
        make_top_entry(contact_card.content, "Tertiary Mobile", self.phone3_var)[0].grid(row=0, column=2, padx=10, pady=10)
        make_top_entry(contact_card.content, "FSSAI License No.", self.fssai_var)[0].grid(row=1, column=0, padx=10, pady=10)
        make_top_entry(contact_card.content, "Mandi License No.", self.mandi_var)[0].grid(row=1, column=1, padx=10, pady=10)

        # ── Bank Details Card ──
        bank_card = UICard(container, "Bank Details")
        bank_card.pack(fill="x", pady=10)
        
        self.bank_name_var = ctk.StringVar(value=self.config_data.get("bank_name", ""))
        self.bank_ifsc_var = ctk.StringVar(value=self.config_data.get("bank_ifsc", ""))
        self.bank_account_var = ctk.StringVar(value=self.config_data.get("bank_account", ""))
        
        make_top_entry(bank_card.content, "Bank Name", self.bank_name_var, width=250)[0].grid(row=0, column=0, padx=10, pady=10)
        make_top_entry(bank_card.content, "Account Number", self.bank_account_var, width=250)[0].grid(row=0, column=1, padx=10, pady=10)
        make_top_entry(bank_card.content, "IFSC Code", self.bank_ifsc_var, width=200)[0].grid(row=0, column=2, padx=10, pady=10)

        # Logo and Save Button
        action_frame = ctk.CTkFrame(container, fg_color="transparent")
        action_frame.pack(fill="x", pady=20)
        
        self.logo_path_var = ctk.StringVar()
        self.logo_btn = ctk.CTkButton(action_frame, text="Update Firm Logo", command=self.select_logo, fg_color="#3b82f6", hover_color="#2563eb", corner_radius=6, height=40)
        self.logo_btn.pack(side="left", padx=(0, 15))
        
        save_btn = ctk.CTkButton(action_frame, text="Save Firm Settings", command=self.save_settings, fg_color="#10b981", hover_color="#059669", font=("Segoe UI", 15, "bold"), corner_radius=6, height=40)
        save_btn.pack(side="right")

    def select_logo(self):
        from customtkinter import filedialog
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.gif")])
        if path:
            self.logo_path_var.set(path)
            self.logo_btn.configure(text="Logo Selected!")

    def save_settings(self):
        # 1. Update basic dictionary
        self.config_data["address"] = self.address_var.get()
        self.config_data["city"] = self.city_var.get()
        self.config_data["gstin"] = self.gstin_var.get()
        
        # 2. Update custom bill numbering
        self.config_data["invoice_prefix"] = self.prefix_var.get()
        try:
            self.config_data["start_bill_no"] = int(self.start_bill_no_var.get())
        except ValueError:
            self.config_data["start_bill_no"] = 1
            
        # 3. Update contact & licensing
        self.config_data["phone"] = self.phone_var.get()
        self.config_data["phone2"] = self.phone2_var.get()
        self.config_data["phone3"] = self.phone3_var.get()
        self.config_data["fssai"] = self.fssai_var.get()
        self.config_data["mandi_no"] = self.mandi_var.get()
        
        # 4. Update Hindi & subtitles
        self.config_data["hindi_firm_name"] = self.hindi_name_var.get()
        self.config_data["hindi_subtitle"] = self.hindi_sub_var.get()
        self.config_data["english_subtitle"] = self.english_sub_var.get()
        
        # 5. Update Bank details
        self.config_data["bank_name"] = self.bank_name_var.get()
        self.config_data["bank_ifsc"] = self.bank_ifsc_var.get()
        self.config_data["bank_account"] = self.bank_account_var.get()
        
        # 6. Logo Path Handling
        logo_path = self.logo_path_var.get()
        if logo_path:
            firm_dir = FIRMS_DIR / self.firm_name
            ext = os.path.splitext(logo_path)[1]
            new_logo_name = f"logo{ext}"
            dest_path = firm_dir / new_logo_name
            
            try:
                shutil.copy2(logo_path, dest_path)
                self.config_data["logo"] = new_logo_name
            except Exception as e:
                messagebox.showerror("Error", f"Failed to copy logo: {e}")
                return
        
        # 7. Save to JSON
        config_path = FIRMS_DIR / self.firm_name / "config.json"
        try:
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(self.config_data, f, indent=4, ensure_ascii=False)
            messagebox.showinfo("Success", "Firm details saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save details: {e}")