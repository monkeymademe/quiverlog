"""Lightweight SQLite column adds (db.create_all() does not ALTER tables)."""

from sqlalchemy import inspect, text


def ensure_sqlite_schema(db):
    engine = db.engine
    if engine.dialect.name != "sqlite":
        return
    insp = inspect(engine)
    if "shooting_sessions" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("shooting_sessions")}
    with engine.begin() as conn:
        if "venue" not in cols:
            conn.execute(
                text(
                    "ALTER TABLE shooting_sessions ADD COLUMN venue VARCHAR(20) "
                    "NOT NULL DEFAULT 'outdoor'"
                )
            )
            cols.add("venue")
        if "session_date" not in cols:
            conn.execute(
                text("ALTER TABLE shooting_sessions ADD COLUMN session_date DATE")
            )
            conn.execute(
                text(
                    "UPDATE shooting_sessions SET session_date = date(created_at) "
                    "WHERE session_date IS NULL"
                )
            )
            conn.execute(
                text(
                    "UPDATE shooting_sessions SET session_date = date('now') "
                    "WHERE session_date IS NULL"
                )
            )

        conn.execute(
            text(
                "UPDATE shooting_sessions SET goal_type = 'record_average', goal_value = 0 "
                "WHERE goal_type = 'session_average'"
            )
        )

    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS pass_score_undos"))
