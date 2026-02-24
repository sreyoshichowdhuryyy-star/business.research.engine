import pandas as pd
import os
import sys
from engine.processor import validate_and_map_columns, CORE_FIELDS
from data_quality import check_data_quality
from financials import calculate_financials
from engine.risk_engine import detect_red_flags

def run_stress_tests():
    test_dir = "test_data"
    test_files = [f for f in os.listdir(test_dir) if f.endswith('.csv')]
    
    print(f"Starting Stress Tests on {len(test_files)} files...\n")
    
    results = []
    
    for file_name in test_files:
        file_path = os.path.join(test_dir, file_name)
        print(f"Testing: {file_name}...", end=" ")
        
        try:
            # 1. Load
            df = pd.read_csv(file_path)
            
            # 2. Map (Assuming column names match for test simplicity)
            mapping = {field: field for field in df.columns if field in CORE_FIELDS}
            processed_df, missing = validate_and_map_columns(df, mapping)
            
            if missing:
                print(f"Rejected (Missing: {missing})")
                results.append((file_name, "Rejected - Missing Columns"))
                continue
            
            # 3. Quality Check
            quality = check_data_quality(processed_df)
            
            # 4. Financials
            fin_df = calculate_financials(processed_df)
            
            # 5. Risks
            flags = detect_red_flags(fin_df)
            
            print(f"Success (Status: {quality['status']}, Flags: {len(flags)})")
            results.append((file_name, "Passed"))
            
        except Exception as e:
            print(f"CRASHED: {str(e)}")
            results.append((file_name, f"Crashed: {str(e)}"))

    print("\n--- Summary ---")
    for file, status in results:
        print(f"{file}: {status}")

if __name__ == "__main__":
    run_stress_tests()
