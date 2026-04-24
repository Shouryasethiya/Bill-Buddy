import customtkinter as ctk
from core.firm_manager import FirmManager
from core.database import Database
from ui.landing import LandingPage
from ui.dashboard import DashboardPage

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Bill Buddy")
        self.geometry("1000x700")
        # Set window state to zoomed after proper initialization
        self.after(100, lambda: self.state("zoomed"))
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.current_frame = None
        self.db = None
        self.firm_name = None
        
        self.show_landing_page()
        
    def clear_screen(self):
        if self.current_frame is not None:
            self.current_frame.destroy()
            
    def show_landing_page(self):
        self.clear_screen()
        self.db = None
        self.firm_name = None
        
        self.current_frame = LandingPage(self, self.on_firm_selected)
        self.current_frame.grid(row=0, column=0, sticky="nsew")
        
    def on_firm_selected(self, firm_name):
        self.firm_name = firm_name
        self.db = Database(firm_name)
        
        self.clear_screen()
        self.current_frame = DashboardPage(self, self.firm_name, self.db, self.show_landing_page)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

# --- ADD THESE LINES AT THE VERY BOTTOM OF your mainApp.py ---
import core.database
print("\n🔍 LIVE APP DIAGNOSTIC SCANNED:")
print(f"File Path: {core.database.__file__}")
print(f"Has delete_by_record_id? {'delete_by_record_id' in dir(core.database.Database)}")
print("==============================================\n")


if __name__ == "__main__":
    app = App()
    app.mainloop()
