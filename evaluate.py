import contextlib
import io
from itertools import permutations

import pandas as pd

from agent import run_agent, run_sql
from questions import QUESTIONS

VARIANTS = {
    "basic": {"max_attempts": 1},
    "agent": {"max_attempts": 3},
    "agent_rag": {"max_attempts": 3, "use_retrieval": True},
}


def value(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return str(v)


def key(row):
    return [str(round(v, 1)) if isinstance(v, float) else v for v in row]


def same(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 0.01
    return a == b


def matches(expected, actual):
    """Same rows and columns; column names, column order and row order are ignored."""
    if actual is None or expected.shape != actual.shape:
        return False
    want = sorted([[value(v) for v in r] for r in expected.values.tolist()], key=key)
    for order in permutations(range(actual.shape[1])):
        got = sorted([[value(r[i]) for i in order] for r in actual.values.tolist()], key=key)
        if all(same(a, b) for x, y in zip(want, got) for a, b in zip(x, y)):
            return True
    return False


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        run_agent("How many sellers are there?", use_retrieval=True)  # warm-up
    rows = []
    for n, (question, reference) in enumerate(QUESTIONS, 1):
        expected = run_sql(reference)
        for name, settings in VARIANTS.items():
            with contextlib.redirect_stdout(io.StringIO()):
                out = run_agent(question, **settings)
            correct = matches(expected, out["result"])
            status = "correct" if correct else ("error" if out["error"] else "wrong")
            rows.append({"n": n, "variant": name, "status": status, "attempts": out["attempts"],
                         "seconds": round(out["seconds"], 2), "question": question, "sql": out["sql"]})
            pd.DataFrame(rows).to_csv("benchmark_results.csv", index=False)
            print(f"{n:>2} {name:10} {status}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv("benchmark_results.csv", index=False)
    print("\n", pd.crosstab(df["variant"], df["status"]))
    print("\n", df.groupby("variant")[["seconds", "attempts"]].mean().round(2))
    for r in df[(df.variant == "agent_rag") & (df.status != "correct")].itertuples():
        print(f"\n{r.n}. {r.question}\n[{r.status}] {r.sql}")


if __name__ == "__main__":
    main()
