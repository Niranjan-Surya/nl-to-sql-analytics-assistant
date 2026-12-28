import sqlite3

import pytest

import pipeline
from safety import validate


@pytest.mark.parametrize("sql", [
    "SELECT * FROM orders",
    "WITH t AS (SELECT 1 AS x) SELECT x FROM t",
    "SELECT 1 UNION SELECT 2;",
])
def test_allows_read_queries(sql):
    assert validate(sql) == sql


@pytest.mark.parametrize("sql", [
    "",
    "DELETE FROM orders",
    "UPDATE orders SET order_status = 'x'",
    "INSERT INTO orders VALUES (1)",
    "DROP TABLE orders",
    "SELECT 1; DROP TABLE orders",
    "PRAGMA table_info(orders)",
    "ATTACH DATABASE 'x.db' AS x",
    "WITH t AS (SELECT 1) DELETE FROM orders",
])
def test_blocks_everything_else(sql):
    with pytest.raises(ValueError):
        validate(sql)


def test_database_is_read_only(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    sqlite3.connect(db).execute("CREATE TABLE t (x INTEGER)")
    monkeypatch.setattr(pipeline, "DB_PATH", db)
    with pytest.raises(sqlite3.OperationalError):
        pipeline.connect().execute("INSERT INTO t VALUES (1)")
