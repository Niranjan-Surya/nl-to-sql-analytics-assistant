import re
import sys
import time
from contextlib import closing

import pandas as pd

from llm import generate
from pipeline import build_prompt, connect, extract_sql
from safety import validate
from retriever import retrieve_context


def inspect_schema():
    with closing(connect()) as conn:
        names = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        return {
            name: [row[1] for row in conn.execute(f"PRAGMA table_info({name})")]
            for (name,) in names
        }


def run_sql(sql):
    with closing(connect()) as conn:
        deadline = time.time() + 30
        conn.set_progress_handler(lambda: time.time() > deadline, 100000)
        return pd.read_sql_query(validate(sql), conn)


def column_hint(error):
    match = re.search(r"no such column: (?:\w+\.)?(\w+)", str(error))
    if not match:
        return ""
    column = match.group(1)
    tables = [t for t, cols in inspect_schema().items() if column in cols]
    if not tables:
        return f"No table has a column named {column}."
    return f"Column {column} exists only in: {', '.join(tables)}."


def run_agent(question, max_attempts=3, generate_sql=generate, use_retrieval=False):
    start = time.perf_counter()
    system = build_prompt() + (retrieve_context(question) if use_retrieval else "")
    message = question
    for attempt in range(1, max_attempts + 1):
        sql = extract_sql(generate_sql(system, message))
        try:
            result, error = run_sql(sql), None
        except Exception as exc:
            result, error = None, str(exc)
        print(f"\nAttempt {attempt}:\n{sql}")
        if error is None:
            break
        hint = column_hint(error)
        print("Error:", error.splitlines()[-1])
        message = (
            f"Question: {question}\nYour SQL:\n{sql}\nError: {error}\n{hint}\n"
            "Return a corrected SELECT statement only."
        )
    return {"sql": sql, "result": result, "error": error,
            "attempts": attempt, "seconds": time.perf_counter() - start}


if __name__ == "__main__":
    out = run_agent(" ".join(sys.argv[1:]), use_retrieval=True)
    print(f"\nAttempts: {out['attempts']}  Time: {out['seconds']:.1f}s")
    if out["error"]:
        print("Failed after all attempts.")
    else:
        print(out["result"].head(20).to_string(index=False))
