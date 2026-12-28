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
        "You are an expert SQLite analyst. Generate exactly one correct, "
        "read-only SELECT query. Return SQL only, without explanations.\n\n"

        "GENERAL RULES:\n"
        "1. Use only tables and columns in the supplied schema.\n"
        "2. Join tables using their correct matching keys.\n"
        "3. Never create accidental Cartesian products.\n"
        "4. Use COUNT(DISTINCT column) when unique entities are requested.\n"
        "5. For averages of grouped quantities, calculate the quantity "
        "per group in a subquery before averaging.\n"
        "6. Avoid duplicate counting from one-to-many joins.\n"
        "7. For calendar-day comparisons, use date(column), not full timestamps.\n"
        "8. Use inclusive start and exclusive end boundaries for date ranges.\n"
        "9. Item revenue means SUM(order_items.price), not payment_value.\n"
        "10. English product categories are in "
        "product_category_name_translation.\n"
        "11. To connect categories to reviews, join order_items to products, "
        "then connect order_id to order_reviews.\n"
        "12. When counting each order once per category, deduplicate "
        "order_id and category before joining reviews.\n"
        "13. Check that the query answers the exact question, not merely "
        "that it executes successfully.\n\n"

        "SQLITE NOTES:\n"
        "Use SQLite-compatible functions such as date(), strftime(), "
        "julianday(), and ROUND(). Use clear aliases.\n\n"

        "DATABASE SCHEMA:\n"
        + get_schema()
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
