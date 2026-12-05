"""HRM — персоналды басқарудың ақпараттық жүйесі (REST API)."""
import logging
import os
import re
from datetime import date

from flask import Flask, jsonify, request

from app import db

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("hrm")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


def run(sql, params=(), fetch=None, returning=False):
    conn = db.connect()
    try:
        cur = conn.cursor()
        if returning and db.is_pg():
            sql += " RETURNING id"
        cur.execute(db.q(sql), params)
        result = None
        if fetch == "all":
            result = rows(cur)
        elif fetch == "one":
            r = cur.fetchone()
            result = dict(r) if r else None
        if returning:
            result = cur.fetchone()["id"] if db.is_pg() else cur.lastrowid
        conn.commit()
        return result
    finally:
        conn.close()


def create_app():
    app = Flask(__name__)
    db.init_db()

    @app.errorhandler(Exception)
    def handle(e):
        code = getattr(e, "code", 500)
        if code == 500:
            log.exception("Ішкі қате")
        msg = str(e) if code != 500 else "internal error"
        if "UNIQUE" in str(e).upper() or "duplicate" in str(e).lower():
            code, msg = 409, "already exists"
        return jsonify(error=msg), code

    @app.get("/health")
    def health():
        try:
            run("SELECT 1", fetch="one")
            return jsonify(status="ok", db="up")
        except Exception as e:  # noqa: BLE001
            log.error("DB қолжетімсіз: %s", e)
            return jsonify(status="fail", db="down"), 503

    # ---- Бөлімдер ----
    @app.get("/api/departments")
    def list_departments():
        return jsonify(run("SELECT * FROM departments ORDER BY id", fetch="all"))

    @app.post("/api/departments")
    def add_department():
        name = (request.get_json(silent=True) or {}).get("name", "").strip()
        if not name:
            return jsonify(error="name required"), 400
        new_id = run("INSERT INTO departments (name) VALUES (?)", (name,), returning=True)
        log.info("Бөлім қосылды: %s", name)
        return jsonify(id=new_id, name=name), 201

    # ---- Лауазымдар ----
    @app.get("/api/positions")
    def list_positions():
        data = run("SELECT * FROM positions ORDER BY id", fetch="all")
        for p in data:
            p["salary"] = float(p["salary"])
        return jsonify(data)

    @app.post("/api/positions")
    def add_position():
        d = request.get_json(silent=True) or {}
        title = d.get("title", "").strip()
        try:
            salary = float(d.get("salary", 0))
        except (TypeError, ValueError):
            salary = 0
        if not title or salary <= 0:
            return jsonify(error="title and positive salary required"), 400
        new_id = run("INSERT INTO positions (title, salary) VALUES (?, ?)",
                     (title, salary), returning=True)
        return jsonify(id=new_id, title=title, salary=salary), 201

    # ---- Қызметкерлер ----
    @app.get("/api/employees")
    def list_employees():
        sql = """SELECT e.id, e.full_name, e.email, e.hire_date,
                        d.name AS department, p.title AS position
                 FROM employees e
                 LEFT JOIN departments d ON d.id = e.department_id
                 LEFT JOIN positions p ON p.id = e.position_id"""
        params = ()
        dep = request.args.get("department_id")
        if dep:
            sql += " WHERE e.department_id = ?"
            params = (int(dep),)
        data = run(sql + " ORDER BY e.id", params, fetch="all")
        for e in data:
            e["hire_date"] = str(e["hire_date"])
        return jsonify(data)

    @app.post("/api/employees")
    def add_employee():
        d = request.get_json(silent=True) or {}
        name, email = d.get("full_name", "").strip(), d.get("email", "").strip()
        hire = d.get("hire_date") or date.today().isoformat()
        if not name or not EMAIL_RE.match(email):
            return jsonify(error="full_name and valid email required"), 400
        try:
            date.fromisoformat(hire)
        except ValueError:
            return jsonify(error="hire_date must be YYYY-MM-DD"), 400
        for key, table in (("department_id", "departments"), ("position_id", "positions")):
            if d.get(key) and not run(f"SELECT id FROM {table} WHERE id = ?",
                                      (d[key],), fetch="one"):
                return jsonify(error=f"{key} not found"), 404
        new_id = run(
            "INSERT INTO employees (full_name, email, hire_date, department_id, position_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (name, email, hire, d.get("department_id"), d.get("position_id")),
            returning=True)
        log.info("Қызметкер қабылданды: %s", email)
        return jsonify(id=new_id, full_name=name, email=email), 201

    @app.delete("/api/employees/<int:emp_id>")
    def fire_employee(emp_id):
        if not run("SELECT id FROM employees WHERE id = ?", (emp_id,), fetch="one"):
            return jsonify(error="not found"), 404
        run("DELETE FROM employees WHERE id = ?", (emp_id,))
        log.info("Қызметкер жұмыстан шығарылды: id=%s", emp_id)
        return "", 204

    @app.get("/api/stats")
    def stats():
        data = run("""SELECT d.name AS department, COUNT(e.id) AS employees
                      FROM departments d LEFT JOIN employees e ON e.department_id = d.id
                      GROUP BY d.name ORDER BY d.name""", fetch="all")
        return jsonify(data)

    return app


app = create_app() if os.getenv("HRM_AUTOCREATE", "1") == "1" else None

if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.getenv("APP_PORT", "8000")))
