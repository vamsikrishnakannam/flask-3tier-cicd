"""
Flask CRUD Backend — Student Management API
Endpoints:
  GET  /            -> Welcome message
  GET  /healthz     -> Liveness/readiness probe (JSON)
  GET  /metrics     -> Prometheus metrics (text/plain)
  POST /api/register
  POST /api/login
  GET  /api/students/<user_id>
  POST /api/students
"""
import os
import time
import logging
from functools import wraps

import bcrypt
import pymysql
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("flask-backend")

app = Flask(__name__)
CORS(app)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
DB_NAME = os.getenv("DB_NAME", "flaskdb")
DEBUG_MODE = os.getenv("FLASK_DEBUG", "false").lower() == "true"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True,
    "pool_recycle": 280,
    "pool_timeout": 20,
    "pool_size": 5,
    "max_overflow": 10,
}


def wait_for_db(max_retries: int = 30, delay_seconds: int = 3) -> None:
    """Block until MySQL is reachable, with bounded retries."""
    for attempt in range(1, max_retries + 1):
        try:
            conn = pymysql.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                connect_timeout=5,
            )
            conn.close()
            log.info("MySQL is ready (attempt %d)", attempt)
            return
        except Exception as e:
            log.warning("Waiting for MySQL (%d/%d): %s", attempt, max_retries, e)
            time.sleep(delay_seconds)
    raise RuntimeError(f"MySQL not reachable after {max_retries} attempts")


wait_for_db()
db = SQLAlchemy(app)


# ------------------- MODELS -------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, raw: str) -> None:
        self.password_hash = bcrypt.hashpw(
            raw.encode("utf-8"), bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

    def check_password(self, raw: str) -> bool:
        return bcrypt.checkpw(raw.encode("utf-8"), self.password_hash.encode("utf-8"))


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    course = db.Column(db.String(100))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)


with app.app_context():
    db.create_all()


# ------------------- METRICS (lightweight, no extra deps) -------------------
_request_counters = {"total": 0, "errors": 0, "by_endpoint": {}}


@app.before_request
def _count_request():
    _request_counters["total"] += 1
    ep = request.endpoint or "unknown"
    _request_counters["by_endpoint"][ep] = _request_counters["by_endpoint"].get(ep, 0) + 1


@app.errorhandler(Exception)
def _count_error(e):
    _request_counters["errors"] += 1
    log.exception("Unhandled error")
    return jsonify({"message": "Internal server error"}), 500


def require_json(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not request.is_json:
            return jsonify({"message": "Content-Type must be application/json"}), 415
        return fn(*args, **kwargs)

    return wrapper


# ------------------- ROUTES -------------------
@app.route("/")
def home():
    return jsonify({"service": "flask-backend", "status": "running"})


@app.route("/healthz")
def healthz():
    """Liveness + readiness probe. Verifies DB connectivity."""
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"status": "ok", "db": "ok"}), 200
    except Exception as e:
        log.error("Healthcheck DB failure: %s", e)
        return jsonify({"status": "degraded", "db": "fail"}), 503


@app.route("/metrics")
def metrics():
    """Minimal Prometheus exposition format. Replace with prometheus_client later."""
    lines = [
        "# HELP flask_requests_total Total HTTP requests received",
        "# TYPE flask_requests_total counter",
        f"flask_requests_total {_request_counters['total']}",
        "# HELP flask_requests_errors Total HTTP requests resulting in errors",
        "# TYPE flask_requests_errors counter",
        f"flask_requests_errors {_request_counters['errors']}",
    ]
    for ep, n in _request_counters["by_endpoint"].items():
        lines.append(f'flask_requests_by_endpoint{{endpoint="{ep}"}} {n}')
    return "\n".join(lines) + "\n", 200, {"Content-Type": "text/plain; version=0.0.4"}


@app.route("/api/register", methods=["POST"])
@require_json
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"message": "Username and password required"}), 400
    if len(password) < 6:
        return jsonify({"message": "Password must be at least 6 characters"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"message": "Username already exists"}), 409

    new_user = User(username=username)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()
    log.info("User registered: %s (id=%d)", username, new_user.id)
    return jsonify({"message": "User created successfully", "user_id": new_user.id}), 201


@app.route("/api/login", methods=["POST"])
@require_json
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"message": "Username and password required"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"message": "Invalid credentials"}), 401

    log.info("User logged in: %s (id=%d)", username, user.id)
    return jsonify({"message": "Login successful", "user_id": user.id}), 200


@app.route("/api/students/<int:user_id>", methods=["GET"])
def get_students(user_id: int):
    students = Student.query.filter_by(user_id=user_id).all()
    return jsonify(
        {
            "data": [
                {"id": s.id, "name": s.name, "age": s.age, "course": s.course}
                for s in students
            ]
        }
    ), 200


@app.route("/api/students", methods=["POST"])
@require_json
def add_student():
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    name = (data.get("name") or "").strip()

    if not user_id or not name:
        return jsonify({"message": "user_id and name are required"}), 400

    student = Student(
        name=name,
        age=data.get("age"),
        course=(data.get("course") or "").strip() or None,
        user_id=user_id,
    )
    db.session.add(student)
    db.session.commit()
    return jsonify({"message": "Student added", "id": student.id}), 201


if __name__ == "__main__":
    log.info("Starting Flask app debug=%s", DEBUG_MODE)
    app.run(host="0.0.0.0", port=5000, debug=DEBUG_MODE)
