import pandas as pd
import os

class ExcelEngine:
    @staticmethod
    def export_to_excel(data, output_path, sheet_name="Data"):
        if not data:
            return False, "No data to export"
            
        df = pd.DataFrame(data)
        try:
            df.to_excel(output_path, index=False, sheet_name=sheet_name)
            return True, output_path
        except Exception as e:
            return False, str(e)
