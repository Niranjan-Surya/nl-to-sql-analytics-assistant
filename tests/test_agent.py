import sqlite3

import pipeline
from agent import run_agent


def make_db(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.execute("INSERT INTO t VALUES (7)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(pipeline, "DB_PATH", db)


def test_retries_after_error(tmp_path, monkeypatch):
    make_db(tmp_path, monkeypatch)
    replies = iter(["SELECT y FROM t", "SELECT x FROM t"])
    out = run_agent("q", generate_sql=lambda s, m: next(replies))
    assert out["attempts"] == 2
    assert out["result"]["x"].tolist() == [7]


def test_gives_up_on_unsafe_sql(tmp_path, monkeypatch):
    make_db(tmp_path, monkeypatch)
    out = run_agent("q", generate_sql=lambda s, m: "DROP TABLE t")
    assert out["attempts"] == 3
    assert "Blocked" in out["error"]
