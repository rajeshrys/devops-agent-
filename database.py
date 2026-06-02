import sqlite3

DB_FILE = "pipelines.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS pipelines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pipeline_id TEXT,
        repo_name TEXT,
        status TEXT,
        start_time TEXT,
        end_time TEXT,
        log_file TEXT
    )
    """)

    conn.commit()
    conn.close()


def insert_pipeline(pipeline_id, repo_name, status, start_time, end_time, log_file):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute("""
    INSERT INTO pipelines
    (pipeline_id, repo_name, status, start_time, end_time, log_file)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (pipeline_id, repo_name, status, start_time, end_time, log_file))

    conn.commit()
    conn.close()