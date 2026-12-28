import sqlite3
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
DB_PATH = DATA_DIR / "olist.db"

conn = sqlite3.connect(DB_PATH)

for csv_file in sorted(DATA_DIR.glob("*.csv")):
    table = csv_file.stem.replace("olist_", "").replace("_dataset", "")
    columns = pd.read_csv(csv_file, nrows=0, encoding="utf-8-sig").columns
    zip_types = {c: str for c in columns if c.endswith("zip_code_prefix")}
    df = pd.read_csv(csv_file, dtype=zip_types, encoding="utf-8-sig")
    df.to_sql(table, conn, if_exists="replace", index=False)
    db_rows = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    status = "OK" if db_rows == len(df) else "MISMATCH"
    print(f"{table:35} csv={len(df):>9} db={db_rows:>9} {status}")

conn.commit()
conn.close()
print("Saved to", DB_PATH)
