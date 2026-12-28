import sqlglot
from sqlglot import exp


def validate(sql):
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except sqlglot.errors.SqlglotError as error:
        raise ValueError(f"Blocked: could not parse SQL ({error})")
    if len(statements) != 1:
        raise ValueError("Blocked: exactly one statement is allowed")
    if not isinstance(statements[0], exp.Query):
        raise ValueError("Blocked: only SELECT queries are allowed")
    return sql
