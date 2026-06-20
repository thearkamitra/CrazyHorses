import os
import csv
import datetime
import openpyxl

def slugify(name):
    # Convert spaces and special characters to lowercase underscores
    return "".join(c.lower() if c.isalnum() else "_" for c in name).strip("_")

def sanitize_value(val):
    if val is None:
        return ""
    if isinstance(val, (datetime.datetime, datetime.date)):
        # Format date as YYYY-MM-DD, or full ISO format if time is not midnight
        if isinstance(val, datetime.datetime) and (val.hour != 0 or val.minute != 0 or val.second != 0):
            return val.strftime('%Y-%m-%d %H:%M:%S')
        return val.strftime('%Y-%m-%d')
    return str(val)

def convert_excel_to_csv():
    # Source & Destination directories
    base_dir = os.path.dirname(os.path.abspath(__file__))
    source_dir = os.path.abspath(os.path.join(base_dir, "../external_codebase/data"))
    
    # Destination directory (only backend/data/)
    dest_dirs = [
        os.path.join(base_dir, "data")
    ]
    
    for d in dest_dirs:
        os.makedirs(d, exist_ok=True)
        
    print(f"Reading Excel files from: {source_dir}")
    
    for filename in os.listdir(source_dir):
        if filename.endswith(".xlsx") and not filename.startswith("~$"):
            src_path = os.path.join(source_dir, filename)
            workbook_name = os.path.splitext(filename)[0]
            print(f"\nProcessing workbook: {filename}")
            
            try:
                # Load workbook
                wb = openpyxl.load_workbook(src_path, data_only=True)
                
                for sheet_name in wb.sheetnames:
                    sheet = wb[sheet_name]
                    print(f"  Exporting sheet: {sheet_name}")
                    
                    rows = list(sheet.iter_rows(values_only=True))
                    if not rows:
                        print(f"    Warning: Sheet {sheet_name} is empty.")
                        continue
                        
                    # Filter trailing empty rows/cols to keep CSV clean
                    non_empty_rows = []
                    for row in rows:
                        # Check if the row contains any non-None data
                        if any(cell is not None for cell in row):
                            sanitized_row = [sanitize_value(cell) for cell in row]
                            # Trim trailing empty cells in the row
                            while sanitized_row and sanitized_row[-1] == "":
                                sanitized_row.pop()
                            if sanitized_row:
                                non_empty_rows.append(sanitized_row)
                                
                    if not non_empty_rows:
                        continue
                        
                    # Option 1: Slugified Sheet Name
                    name_opt1 = f"{slugify(sheet_name)}.csv"
                    # Option 2: Slugified Workbook + Sheet Name
                    name_opt2 = f"{slugify(workbook_name)}_{slugify(sheet_name)}.csv"
                    
                    filenames = [name_opt1, name_opt2]
                    
                    # Write to all target directories
                    for d in dest_dirs:
                        for fn in filenames:
                            dest_path = os.path.join(d, fn)
                            with open(dest_path, "w", newline="", encoding="utf-8") as csvfile:
                                writer = csv.writer(csvfile)
                                writer.writerows(non_empty_rows)
                            print(f"    Saved: {os.path.relpath(dest_path, base_dir)}")
                            
            except Exception as e:
                print(f"Error processing workbook {filename}: {e}")

if __name__ == "__main__":
    convert_excel_to_csv()
