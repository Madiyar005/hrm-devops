"""Деректер қорымен жұмыс: PostgreSQL (prod) немесе SQLite (тест)."""
import os
import sqlite3

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///hrm.db")

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS departments (
        id {pk}, name VARCHAR(100) NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS positions (
        id {pk}, title VARCHAR(100) NOT NULL UNIQUE,
        salary NUMERIC(12,2) NOT NULL CHECK (salary > 0))""",
    """CREATE TABLE IF NOT EXISTS employees (
        id {pk}, full_name VARCHAR(150) NOT NULL,
        email VARCHAR(150) NOT NULL UNIQUE,
        hire_date DATE NOT NULL,
        department_id INTEGER REFERENCES departments(id),
        position_id INTEGER REFERENCES positions(id))""",
]


def is_pg(url=None):
    return (url or os.getenv("DATABASE_URL", DATABASE_URL)).startswith("postgres")


def connect():
    url = os.getenv("DATABASE_URL", DATABASE_URL)
    if is_pg(url):
        import psycopg2
        import psycopg2.extras
        return psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
    conn = sqlite3.connect(url.replace("sqlite:///", ""))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def q(sql):
    """'?' плейсхолдерін PostgreSQL үшін '%s'-ке ауыстыру."""
    return sql.replace("?", "%s") if is_pg() else sql


def init_db():
    pk = "SERIAL PRIMARY KEY" if is_pg() else "INTEGER PRIMARY KEY AUTOINCREMENT"
    conn = connect()
    cur = conn.cursor()
    for stmt in SCHEMA:
        cur.execute(stmt.format(pk=pk))
    conn.commit()
    conn.close()
