import re
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

import pandas as pd

from llm import generate
from safety import validate

DB_PATH = Path(__file__).parent / "data" / "olist.db"


def connect():
    return sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)


def get_schema():
    with closing(connect()) as conn:
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE type='table'")
        return "\n".join(row[0] for row in rows)


def build_prompt():
    return (
        "You write SQLite queries. Reply with one SELECT statement only, "
        "with no explanation.\n"
        "Notes: dates are stored as text. Item revenue means SUM(order_items.price). "
        "English category names are in product_category_name_translation.\n\n"
        "Schema:\n" + get_schema()
    )


def extract_sql(text):
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return (match.group(1) if match else text).strip()


def ask(question):
    start = time.perf_counter()
    sql = extract_sql(generate(build_prompt(), question))
    seconds = time.perf_counter() - start
    print(f"\nSQL ({seconds:.1f}s):\n{sql}\n")
    try:
        with closing(connect()) as conn:
            print(pd.read_sql_query(validate(sql), conn).head(20).to_string(index=False))
    except Exception as error:
        print("Query failed:", error)


if __name__ == "__main__":
    ask(" ".join(sys.argv[1:]))
