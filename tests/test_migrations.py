import json

from sqlalchemy import create_engine, inspect, text

from app.migrations import migrate


def test_migrate_adds_signal_columns_to_old_database(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE articles (id INTEGER PRIMARY KEY, title TEXT)"))
    calls = []
    monkeypatch.setattr("app.migrations.backfill_signals", lambda: calls.append(1))
    migrate(engine)
    columns = {c["name"] for c in inspect(engine).get_columns("articles")}
    assert {"edu_score", "tech_score", "signals_json"} <= columns and calls == [1]
    migrate(engine)  # idempotent: nothing missing, no second backfill
    assert calls == [1]
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO articles (title) VALUES ('x')"))
        assert json.loads(conn.execute(text("SELECT signals_json FROM articles")).scalar()) == []
