import os
import json
from pathlib import Path
from core.config import FIRMS_DIR

class FirmManager:
    @staticmethod
    def get_all_firms():
        firms = []
        if FIRMS_DIR.exists():
            for entry in os.listdir(FIRMS_DIR):
                firm_path = FIRMS_DIR / entry
                if firm_path.is_dir():
                    firms.append(entry)
        return firms

    @staticmethod
    def create_firm(firm_name, gstin="", fssai="", mandi_no="", phone="", address="", city="", logo_path="",
                    english_subtitle="",
                    phone2="", phone3="", bank_name="", bank_ifsc="", bank_account=""):
        firm_dir = FIRMS_DIR / firm_name
        if firm_dir.exists():
            return False, "Firm already exists."
        
        # Create directory structure
        firm_dir.mkdir(parents=True, exist_ok=True)
        (firm_dir / "Daily_Sales_Invoices").mkdir(exist_ok=True)
        (firm_dir / "Reports").mkdir(exist_ok=True)
        
        logo_dest = ""
        if logo_path and os.path.exists(logo_path):
            import shutil
            logo_ext = os.path.splitext(logo_path)[1]
            logo_dest = f"logo{logo_ext}"
            shutil.copy(logo_path, firm_dir / logo_dest)

        # Create config.json
        config_data = {
            "firm_name": firm_name,
            "english_subtitle": english_subtitle,
            "address": address,
            "city": city,
            "gstin": gstin,
            "fssai": fssai,
            "mandi_no": mandi_no,
            "phone": phone,
            "phone2": phone2,
            "phone3": phone3,
            "bank_name": bank_name,
            "bank_ifsc": bank_ifsc,
            "bank_account": bank_account,
            "logo": logo_dest,
            "invoice_prefix": "",
            "start_bill_no": 1,
            "template_toggles": {
                "show_fssai": True,
                "show_mandi_no": True,
                "show_broker": True,
                "show_truck": True,
                "show_transport_charges": False,
                "terms_conditions": True,
            }
        }
        with open(firm_dir / "config.json", "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4, ensure_ascii=False)
            
        return True, "Firm created successfully."


    @staticmethod
    def get_firm_db_path(firm_name):
        return FIRMS_DIR / firm_name / "firm_data.db"
    
    @staticmethod
    def get_firm_config(firm_name):
        config_path = FIRMS_DIR / firm_name / "config.json"
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            # Back-fill keys that older firm configs won't have
            changed = False
            if "start_bill_no" not in config:
                config["start_bill_no"] = 1
                changed = True
            if "invoice_prefix" not in config:
                config["invoice_prefix"] = ""
                changed = True
            # Write back so the key persists for next time
            if changed:
                with open(config_path, "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=4, ensure_ascii=False)
            return config
        return {}

    @staticmethod
    def get_firm_invoices_dir(firm_name):
        return FIRMS_DIR / firm_name / "Daily_Sales_Invoices"