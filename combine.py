import pandas as pd
from pathlib import Path

input_dir = Path("downloads")
output_file = "combined_sa2.csv"

csv_files = list(input_dir.glob("*.csv"))

all_rows = []

for file in csv_files:
    # Extract SA2 code from filename
    sa2_code = file.stem.replace("SA2_", "")
    try:
        df = pd.read_csv(file)
        df.insert(0, "SA2_CODE", sa2_code)
        all_rows.append(df)
        print(f"Added {file.name} ({len(df)} rows)")
    except Exception as e:
        print(f"Skipped {file.name}: {e}")

# Combine EVERYTHING
if all_rows:
    combined = pd.concat(all_rows, ignore_index=True)
    combined.to_csv(output_file, index=False)
    print(f"\nCombined {len(all_rows)} files of {output_file} ({len(combined)} rows total)")
else:
    print("No valid CSV files found to combine.")