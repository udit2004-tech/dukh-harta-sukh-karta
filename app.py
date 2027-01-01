"""Dukh Harta, Sukh Karta — Python (Flask) edition for PythonAnywhere.

Converted from the Node.js/Express v2 project, preserving the API contract
so the same frontend SPA (static/) works unchanged. Data: stdlib sqlite3
file (persistent on PythonAnywhere). Passwords: Werkzeug hashing.
AI: optional OpenAI-compatible API via backend env vars only; labelled
guide-based fallback when no key is configured. Never expose secrets.
"""
import hashlib
import json
import os
import random
import re
import secrets
import sqlite3
import time
import urllib.request
from datetime import datetime, timezone
from functools import wraps

from flask import (Flask, Response, g, jsonify, request, send_from_directory,
                   session)
from werkzeug.security import check_password_hash, generate_password_hash

from calculators import CALCULATORS

BASE = os.path.dirname(os.path.abspath(__file__))
def _is_production():
    return (os.environ.get("FLASK_ENV") == "production"
            or os.environ.get("APP_ENV") == "production"
            or bool(os.environ.get("VERCEL")))


def _demo_seed_enabled():
    """Demo accounts: explicit local opt-in only, never in production."""
    return os.environ.get("DEMO_SEED") == "1" and not _is_production()


IS_PROD = _is_production()
_KNOWN_DEV_SECRETS = {"dev-only-change-me", "change-me", "secret", "replace-with-a-long-random-secret"}


def _validated_secret_key():
    value = os.environ.get("SECRET_KEY") or os.environ.get("SESSION_SECRET") or ""
    if IS_PROD:
        if not value or value in _KNOWN_DEV_SECRETS or len(value) < 32:
            raise RuntimeError(
                "SECRET_KEY must be set to a strong random value (32+ characters) "
                "in production. Refusing to start with a missing or known development secret.")
        return value
    return value or "dev-only-change-me"  # local development only; rejected in production above

SITE = {
    "name": os.environ.get("SITE_NAME", "Dukh Harta, Sukh Karta"),
    "tagline": os.environ.get("SITE_TAGLINE", "Removes Sorrow • Brings Happiness"),
    "shortName": os.environ.get("SITE_SHORT_NAME", "Dukh Harta"),
    "logoLetter": os.environ.get("SITE_LOGO_LETTER", "S"),
    "description": "Free public help and problem-solving platform. Hindi interface, English guides.",
}

with open(os.path.join(BASE, "content.json"), encoding="utf-8") as fh:
    CONTENT = json.load(fh)
CATEGORIES = CONTENT["categories"]
SEED_GUIDES = CONTENT["guides"]
SEED_TEMPLATES = CONTENT["templates"]
TEMPLATE_BODIES = CONTENT["templateBodies"]
HELPLINES = CONTENT["helplines"]
SCAM_PATTERNS = [(re.compile(p["pattern"], re.IGNORECASE if "i" in p["flags"] else 0), p["reason"])
                 for p in CONTENT["scamPatterns"]]
CENTRES = {k: CONTENT[k] for k in ("govServices", "education", "health", "daily", "phrases", "extraTemplates", "CHECKED")}
EXTRA_TEMPLATE_BODIES = CONTENT["extraTemplateBodies"]
QUIZ_SEED = CONTENT["quizQuestions"]
ALL_SEED_TEMPLATES = SEED_TEMPLATES + CONTENT["extraTemplates"]

app = Flask(__name__, static_folder="static", static_url_path="")
app.config.update(
    SECRET_KEY=_validated_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=IS_PROD,
    MAX_CONTENT_LENGTH=100 * 1024,
    JSON_SORT_KEYS=False,
)

DB_PATH = os.environ.get("DATABASE_PATH") or ("/tmp/dukh-harta.db" if os.environ.get("VERCEL") else os.path.join(BASE, "data", "app.db"))


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def db_conn():
    if "db" not in g:
        os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def run(sql, params=()):
    conn = db_conn()
    cur = conn.execute(sql, params)
    conn.commit()
    return cur


def one(sql, params=()):
    row = db_conn().execute(sql, params).fetchone()
    return dict(row) if row else None


def all_rows(sql, params=()):
    return [dict(r) for r in db_conn().execute(sql, params).fetchall()]


def insert(table, fields):
    keys = list(fields)
    cur = run(f"INSERT INTO {table}({','.join(keys)}) VALUES({','.join('?' * len(keys))})",
              [fields[k] for k in keys])
    return cur.lastrowid


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
       email TEXT NOT NULL UNIQUE, phone TEXT, password_hash TEXT NOT NULL,
       role TEXT NOT NULL DEFAULT 'user', status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT,
       user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, category TEXT NOT NULL,
       rating INTEGER NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new',
       created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY AUTOINCREMENT,
       user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, type TEXT NOT NULL,
       title TEXT NOT NULL, description TEXT NOT NULL, related TEXT,
       status TEXT NOT NULL DEFAULT 'open', admin_reply TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER,
       action TEXT NOT NULL, target_user_id INTEGER, detail TEXT, created_at TEXT NOT NULL)""",
    "CREATE TABLE IF NOT EXISTS bookmarks(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, guide_id TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(user_id, guide_id))",
    "CREATE TABLE IF NOT EXISTS search_history(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, query TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, action TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS guide_views(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, guide_id TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT NOT NULL, body TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'update', is_read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS notification_prefs(user_id INTEGER PRIMARY KEY, announcements INTEGER NOT NULL DEFAULT 1, alerts INTEGER NOT NULL DEFAULT 1, email_opt_in INTEGER NOT NULL DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS ai_conversations(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS ai_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id INTEGER NOT NULL, user_id INTEGER NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS ai_feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, message_id INTEGER, helpful INTEGER NOT NULL, reason TEXT, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS quiz_questions(id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL, difficulty TEXT NOT NULL, question TEXT NOT NULL, options TEXT NOT NULL, answer INTEGER NOT NULL, explanation TEXT, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, category TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS guide_comments(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, guide_id TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'visible', created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS guide_reviews(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, guide_id TEXT NOT NULL, rating INTEGER NOT NULL, body TEXT, created_at TEXT NOT NULL, UNIQUE(user_id, guide_id))",
    "CREATE TABLE IF NOT EXISTS community_questions(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, category TEXT, status TEXT NOT NULL DEFAULT 'visible', created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS community_answers(id INTEGER PRIMARY KEY AUTOINCREMENT, question_id INTEGER NOT NULL, user_id INTEGER NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'visible', created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS content_reports(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, target_type TEXT NOT NULL, target_id TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS announcements(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'announcement', publish_at TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS downloads(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, resource_id TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS calculator_usage(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, calculator TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS login_activity(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, email_masked TEXT, success INTEGER NOT NULL, ip TEXT, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS guides_custom(id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, category TEXT NOT NULL, title TEXT NOT NULL, summary TEXT NOT NULL, steps TEXT NOT NULL, dont TEXT, report TEXT, status TEXT NOT NULL DEFAULT 'published', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS resources_custom(id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL, description TEXT, body TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS success_stories(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, permission INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS app_settings(key TEXT PRIMARY KEY, value TEXT)",
    """CREATE TABLE IF NOT EXISTS action_plans(id INTEGER PRIMARY KEY AUTOINCREMENT,
       user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
       guide_id TEXT NOT NULL, title TEXT NOT NULL,
       status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS action_plan_steps(id INTEGER PRIMARY KEY AUTOINCREMENT,
       plan_id INTEGER NOT NULL REFERENCES action_plans(id) ON DELETE CASCADE,
       step_index INTEGER NOT NULL, text TEXT NOT NULL,
       done INTEGER NOT NULL DEFAULT 0, done_at TEXT, UNIQUE(plan_id, step_index))""",
    "CREATE INDEX IF NOT EXISTS idx_action_plans_user ON action_plans(user_id, status)",
    "CREATE INDEX IF NOT EXISTS idx_search_history_user ON search_history(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_guide_views_guide ON guide_views(guide_id)",
    "CREATE INDEX IF NOT EXISTS idx_ai_messages_conversation ON ai_messages(conversation_id)",
]
USER_EXTRA_COLS = [("avatar_color", "TEXT"), ("bio", "TEXT"), ("language", "TEXT"),
                   ("privacy_public_name", "INTEGER NOT NULL DEFAULT 1"),
                   ("session_version", "INTEGER NOT NULL DEFAULT 0")]
# Extra columns added after the initial schema (Phase 4): ai_messages.mode
# records whether an assistant answer came from the live AI model ("ai")
# or the guide-based fallback ("guide-based"), so the UI can badge it.
AI_MSG_EXTRA_COLS = [("mode", "TEXT")]


def init_db():
    conn = db_conn()
    for stmt in SCHEMA:
        conn.execute(stmt)
    existing = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    for col, typ in USER_EXTRA_COLS:
        if col not in existing:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col} {typ}")
    ai_msg_cols = [r[1] for r in conn.execute("PRAGMA table_info(ai_messages)").fetchall()]
    for col, typ in AI_MSG_EXTRA_COLS:
        if col not in ai_msg_cols:
            conn.execute(f"ALTER TABLE ai_messages ADD COLUMN {col} {typ}")
    conn.commit()
    seed()


def create_user(name, email, phone, password, role="user"):
    return insert("users", {"name": name, "email": email, "phone": phone or None,
                            "password_hash": generate_password_hash(password),
                            "role": role, "status": "active", "created_at": now()})


def seed():
    # Real administrator: created only when the operator supplies BOTH
    # ADMIN_EMAIL and ADMIN_PASSWORD in the environment. No defaults.
    admin_email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD") or ""
    if admin_email and admin_password:
        if not one("SELECT id FROM users WHERE email=?", (admin_email,)):
            create_user("Administrator", admin_email, None, admin_password, "admin")
    elif admin_email or admin_password:
        app.logger.warning("ADMIN_EMAIL and ADMIN_PASSWORD must both be set to seed the administrator; skipping.")
    # Demo accounts: local development only, explicit opt-in, operator-chosen
    # passwords from the environment. Never seeded in production, even if
    # DEMO_SEED is set there by mistake.
    if _demo_seed_enabled():
        demo_admin_email = (os.environ.get("DEMO_ADMIN_EMAIL") or "").strip().lower()
        demo_admin_password = os.environ.get("DEMO_ADMIN_PASSWORD") or ""
        if demo_admin_email and demo_admin_password:
            if not one("SELECT id FROM users WHERE email=?", (demo_admin_email,)):
                create_user("Demo Administrator", demo_admin_email, None, demo_admin_password, "admin")
        demo_user_email = (os.environ.get("DEMO_USER_EMAIL") or "").strip().lower()
        demo_user_password = os.environ.get("DEMO_USER_PASSWORD") or ""
        if demo_user_email and demo_user_password:
            if not one("SELECT id FROM users WHERE email=?", (demo_user_email,)):
                create_user("Demo User", demo_user_email, None, demo_user_password, "user")
    if one("SELECT COUNT(*) AS c FROM quiz_questions")["c"] == 0:
        for q in QUIZ_SEED:
            insert("quiz_questions", {"category": q["category"], "difficulty": q["difficulty"],
                                      "question": q["question"], "options": json.dumps(q["options"]),
                                      "answer": q["answer"], "explanation": q.get("explanation"),
                                      "active": 1, "created_at": now()})
    if one("SELECT COUNT(*) AS c FROM announcements")["c"] == 0:
        insert("announcements", {"title": "Welcome to Dukh Harta, Sukh Karta",
                                 "body": "Free help for everyday problems. Never share OTP, PIN or passwords with anyone. Emergency 112, cyber fraud 1930.",
                                 "kind": "announcement", "publish_at": now(), "created_at": now()})


# ---------- helpers ----------
def clean(v, maxlen):
    return str(v if v is not None else "").strip()[:maxlen]


def valid_email(e):
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", e)) and len(e) <= 120


def valid_password(p):
    return isinstance(p, str) and len(p) >= 8 and re.search(r"[A-Za-z]", p) and re.search(r"\d", p)


def mask_email(e):
    parts = str(e).split("@")
    return (parts[0][0] + "***" if parts and parts[0] else "***") + "@" + (parts[1] if len(parts) > 1 else "")


def mask_phone(p):
    return "***" + re.sub(r"\D", "", str(p))[-4:] if p else None


def first_name(n):
    parts = str(n or "").strip().split()
    return parts[0] if parts else ""


def body():
    return request.get_json(silent=True) or {}


def err(msg, code=400):
    return jsonify({"error": msg}), code


_hits = {}

# Constant hash used for a dummy password check on unknown login emails,
# so a nonexistent account takes about as long to reject as a real one
# (B-10: login user-enumeration via timing). Never a real credential.
_DUMMY_HASH = generate_password_hash("no-such-password-ever-matches-7f3a9")


def rate_limit(key, max_hits, window_s):
    t = time.time()
    arr = [x for x in _hits.get(key, []) if t - x < window_s]
    arr.append(t)
    _hits[key] = arr
    return len(arr) <= max_hits


def current_user():
    uid = session.get("userId")
    if not uid:
        return None
    u = one("SELECT * FROM users WHERE id=?", (uid,))
    if not u or u["status"] != "active":
        return None
    if int(u.get("session_version") or 0) != int(session.get("sv") or 0):
        return None  # session invalidated (blocked/removed/reset)
    return u


def require_auth(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        u = current_user()
        if not u:
            return err("Please log in first.", 401)
        g.user = u
        return fn(*a, **kw)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        u = current_user()
        if not u:
            return err("Please log in first.", 401)
        if u["role"] != "admin":
            return err("Admin access only.", 403)
        g.user = u
        return fn(*a, **kw)
    return wrapper


def require_mod(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        u = current_user()
        if not u:
            return err("Please log in first.", 401)
        if u["role"] not in ("admin", "moderator"):
            return err("Moderator or admin access only.", 403)
        g.user = u
        return fn(*a, **kw)
    return wrapper


def public_user(u):
    return {"id": u["id"], "name": u["name"], "firstName": first_name(u["name"]),
            "email": u["email"], "phone": u["phone"], "role": u["role"], "status": u["status"],
            "createdAt": u["created_at"], "bio": u.get("bio") or "",
            "avatarColor": u.get("avatar_color") or "blue", "language": u.get("language") or "en",
            "privacyPublicName": True if u.get("privacy_public_name") is None else bool(int(u["privacy_public_name"]))}


def audit(admin_id, action, target_user_id=None, detail=None):
    insert("audit_log", {"admin_id": admin_id, "action": action,
                         "target_user_id": target_user_id, "detail": detail, "created_at": now()})


def activity(uid, action, detail=None):
    if uid:
        try:
            insert("activity", {"user_id": uid, "action": action, "detail": detail, "created_at": now()})
        except sqlite3.Error:
            pass


def notify(uid, title, body_text, kind="update"):
    try:
        insert("notifications", {"user_id": uid, "title": title, "body": body_text,
                                 "kind": kind, "is_read": 0, "created_at": now()})
    except sqlite3.Error:
        pass


def notify_fanout(title, body_text, kind="announcement", cap=1000):
    """Notify active users, honouring notification_prefs (B-04).

    kind "announcement"/"update" -> users with announcements on;
    kind "guide"/"cyber-alert"/"govt-update" -> users with alerts on.
    No prefs row means defaults on. Other kinds are unconditional.
    """
    pref_col = None
    if kind in ("announcement", "update"):
        pref_col = "announcements"
    elif kind in ("guide", "cyber-alert", "govt-update"):
        pref_col = "alerts"
    rows = all_rows("SELECT u.id, COALESCE(p.announcements, 1) AS ann, "
                    "COALESCE(p.alerts, 1) AS al FROM users u "
                    "LEFT JOIN notification_prefs p ON p.user_id = u.id "
                    "WHERE u.status = 'active' ORDER BY u.id ASC")
    for r in rows[:cap]:
        if pref_col == "announcements" and not int(r["ann"]):
            continue
        if pref_col == "alerts" and not int(r["al"]):
            continue
        notify(r["id"], title, body_text, kind)


def bump_session_version(uid):
    run("UPDATE users SET session_version=COALESCE(session_version,0)+1 WHERE id=?", (uid,))


def delete_user(uid):
    # Steps reference plans by plan_id (no user_id of their own): delete
    # them explicitly before the plans so no orphan rows can survive.
    try:
        run("DELETE FROM action_plan_steps WHERE plan_id IN "
            "(SELECT id FROM action_plans WHERE user_id=?)", (uid,))
    except sqlite3.Error:
        pass
    for t in ("feedback", "reports", "bookmarks", "search_history", "activity", "notifications",
              "ai_messages", "ai_conversations", "quiz_results", "guide_comments", "guide_reviews",
              "community_answers", "community_questions", "content_reports", "downloads", "success_stories",
              "action_plans", "ai_feedback", "login_activity", "guide_views", "calculator_usage"):
        try:
            run(f"DELETE FROM {t} WHERE user_id=?", (uid,))
        except sqlite3.Error:
            pass
    try:
        run("DELETE FROM notification_prefs WHERE user_id=?", (uid,))
    except sqlite3.Error:
        pass
    run("DELETE FROM users WHERE id=?", (uid,))


def custom_guides():
    rows = all_rows("SELECT * FROM guides_custom WHERE status='published' ORDER BY id DESC")
    out = []
    for r in rows:
        try:
            steps = json.loads(r["steps"])
        except (ValueError, TypeError):
            steps = []
        out.append({"id": r["slug"], "category": r["category"], "title": r["title"],
                    "summary": r["summary"], "steps": steps, "dont": r["dont"] or "",
                    "report": r["report"] or "", "custom": True})
    return out


def all_guides():
    return SEED_GUIDES + custom_guides()


@app.before_request
def security_and_csrf():
    if request.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS"):
        token = request.headers.get("x-csrf-token")
        if not session.get("csrf") or not token or not secrets.compare_digest(token, session["csrf"]):
            return err("Security token missing or expired. Refresh the page and try again.", 403)


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    if IS_PROD or request.is_secure:
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; connect-src 'self'; frame-ancestors 'none'")
    return resp


@app.errorhandler(404)
def not_found(_e):
    if request.path.startswith("/api/"):
        return err("Not found.", 404)
    return send_from_directory(app.static_folder, "index.html")


@app.errorhandler(500)
def server_error(_e):
    return err("Something went wrong. Please try again.", 500)


@app.errorhandler(413)
def too_large(_e):
    return err("Request is too large. Please send less data.", 413)


# ---------- public ----------
@app.get("/api/csrf")
def csrf():
    if not session.get("csrf"):
        session["csrf"] = secrets.token_hex(24)
    return jsonify({"csrfToken": session["csrf"]})


@app.get("/api/health")
@app.get("/health/")
@app.get("/health")
def health():
    try:
        db_conn().execute("SELECT 1").fetchone()
        return jsonify({"status": "ok", "db": "ok"})
    except sqlite3.Error:
        return jsonify({"status": "degraded", "db": "fail"}), 503


@app.get("/api/site")
def site_info():
    return jsonify(SITE)


@app.get("/api/categories")
def categories():
    return jsonify({"categories": CATEGORIES})


@app.get("/api/guides")
def guides_list():
    q = clean(request.args.get("search"), 100).lower()
    cat = clean(request.args.get("category"), 40)
    guides = all_guides()
    result = guides
    if cat and cat != "all":
        result = [x for x in result if x["category"] == cat]
    if q:
        result = [x for x in result if q in (x["title"] + " " + x["summary"]).lower()]
    return jsonify({"guides": result, "total": len(guides)})


@app.get("/api/guides/<gid>")
def guide_detail(gid):
    guide = next((x for x in all_guides() if x["id"] == gid), None)
    if not guide:
        return err("Guide not found.", 404)
    return jsonify({"guide": guide})


@app.get("/api/helplines")
def helplines():
    return jsonify({"helplines": HELPLINES})


@app.get("/api/templates")
def templates_list():
    custom = all_rows("SELECT slug,name,description FROM resources_custom ORDER BY id DESC")
    return jsonify({"templates": ALL_SEED_TEMPLATES +
                    [{"id": c["slug"], "name": c["name"], "desc": c["description"] or ""} for c in custom]})


@app.get("/api/templates/<tid>/download")
def template_download(tid):
    text = TEMPLATE_BODIES.get(tid) or EXTRA_TEMPLATE_BODIES.get(tid)
    if not text:
        custom = one("SELECT body FROM resources_custom WHERE slug=?", (tid,))
        text = custom["body"] if custom else None
    if not text:
        return err("Template not found.", 404)
    user = current_user()
    try:
        insert("downloads", {"user_id": user["id"] if user else None, "resource_id": tid, "created_at": now()})
    except sqlite3.Error:
        pass
    resp = Response(SITE["name"] + "\n" + SITE["tagline"] + "\n\n" + text,
                    mimetype="text/plain; charset=utf-8")
    resp.headers["Content-Disposition"] = f'attachment; filename="{tid}-template.txt"'
    return resp


@app.post("/api/tools/scam-check")
def scam_check():
    if not rate_limit("scam:" + (request.remote_addr or ""), 60, 3600):
        return err("Too many checks. Try again later.", 429)
    message = clean(body().get("message"), 5000)
    if not message:
        return err("Please paste a message to check.")
    reasons = [reason for pattern, reason in SCAM_PATTERNS if pattern.search(message)]
    score = len(reasons)
    verdict = "HIGH RISK" if score >= 3 else "BE CAREFUL" if score >= 1 else "NO RED FLAGS FOUND"
    advice = ("Do not click links, do not share OTP/PIN, and verify through the official app or number on your card. Report fraud on 1930."
              if score >= 1 else
              "No common scam patterns were found, but still verify the sender before sending money or personal details.")
    return jsonify({"verdict": verdict, "score": score, "reasons": reasons, "advice": advice})


@app.post("/api/tools/emi")
def tool_emi():
    try:
        return jsonify(CALCULATORS["emi"](body()))
    except ValueError:
        return err("Enter a valid loan amount, interest rate and months.")


@app.post("/api/tools/budget")
def tool_budget():
    try:
        return jsonify(CALCULATORS["budget"](body()))
    except ValueError:
        return err("Enter a valid monthly income.")


# ---------- auth ----------
@app.post("/api/auth/register")
def register():
    if not rate_limit("reg:" + (request.remote_addr or ""), 20, 15 * 60):
        return err("Too many attempts. Try again later.", 429)
    b = body()
    name, email = clean(b.get("name"), 80), clean(b.get("email"), 120).lower()
    phone, password = clean(b.get("phone"), 20), b.get("password")
    if len(name) < 2:
        return err("Please enter your full name.")
    if not valid_email(email):
        return err("Please enter a valid email address.")
    if phone and not re.match(r"^[+\d][\d\s-]{6,18}$", phone):
        return err("Please enter a valid phone number, or leave it blank.")
    if not valid_password(password):
        return err("Password must be at least 8 characters with a letter and a number.")
    if one("SELECT id FROM users WHERE email=?", (email,)):
        return err("An account with this email already exists. Please log in.", 409)
    uid = create_user(name, email, phone or None, password)
    # Session fixation defence (B-03): drop any pre-login session and
    # issue a fresh CSRF token with the authenticated session.
    session.clear()
    session["csrf"] = secrets.token_hex(24)
    session["userId"], session["sv"] = uid, 0
    return jsonify({"user": public_user(one("SELECT * FROM users WHERE id=?", (uid,)))}), 201


@app.post("/api/auth/login")
def login():
    b = body()
    email = clean(b.get("email"), 120).lower()
    if not rate_limit(f"login:{request.remote_addr}:{email}", 30, 15 * 60):
        return err("Too many login attempts. Try again later.", 429)
    u = one("SELECT * FROM users WHERE email=?", (email,))
    if not u:
        # Dummy check so an unknown email costs about the same time as a
        # real password check (B-10: no user-enumeration via timing).
        check_password_hash(_DUMMY_HASH, str(b.get("password") or ""))
    if not u or not check_password_hash(u["password_hash"], str(b.get("password") or "")):
        try:
            insert("login_activity", {"user_id": u["id"] if u else None, "email_masked": mask_email(email),
                                      "success": 0, "ip": request.remote_addr, "created_at": now()})
        except sqlite3.Error:
            pass
        return err("Invalid email or password.", 401)
    if u["status"] != "active":
        return err("Your account has been blocked by the administrator. Please contact the administrator.", 403)
    # Session fixation defence (B-03): drop any pre-login session and
    # issue a fresh CSRF token with the authenticated session.
    session.clear()
    session["csrf"] = secrets.token_hex(24)
    session["userId"] = u["id"]
    session["sv"] = int(u.get("session_version") or 0)
    try:
        insert("login_activity", {"user_id": u["id"], "email_masked": mask_email(email),
                                  "success": 1, "ip": request.remote_addr, "created_at": now()})
    except sqlite3.Error:
        pass
    return jsonify({"user": public_user(u)})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/me")
def me():
    u = current_user()
    return jsonify({"user": public_user(u) if u else None, "site": SITE})


@app.post("/api/me/change-password")
@require_auth
def change_password():
    b = body()
    if not check_password_hash(g.user["password_hash"], str(b.get("currentPassword") or "")):
        return err("Current password is incorrect.", 401)
    if not valid_password(b.get("newPassword")):
        return err("New password must be at least 8 characters with a letter and a number.")
    run("UPDATE users SET password_hash=? WHERE id=?",
        (generate_password_hash(b["newPassword"]), g.user["id"]))
    # B-03: a password change invalidates every other session (a stolen
    # session must not survive it). The current session stays valid by
    # adopting the new version; all other sessions stop matching.
    bump_session_version(g.user["id"])
    session["sv"] = int(one("SELECT session_version FROM users WHERE id=?",
                            (g.user["id"],))["session_version"])
    audit(g.user["id"], "password_changed", g.user["id"], "Password changed by user")
    activity(g.user["id"], "password_changed")
    return jsonify({"ok": True})


@app.delete("/api/me")
@require_auth
def delete_me():
    if g.user["role"] == "admin":
        return err("Admin account cannot delete itself here.")
    delete_user(g.user["id"])
    session.clear()
    return jsonify({"ok": True})


# ---------- feedback & reports (private: owner + admin) ----------
def fb_view(f):
    return {"id": f["id"], "category": f["category"], "rating": int(f["rating"]),
            "message": f["message"], "status": f["status"], "createdAt": f["created_at"]}


def rp_view(r):
    return {"id": r["id"], "type": r["type"], "title": r["title"], "description": r["description"],
            "related": r["related"], "status": r["status"], "adminReply": r["admin_reply"],
            "createdAt": r["created_at"], "updatedAt": r["updated_at"]}


def valid_feedback(b):
    category, message = clean(b.get("category"), 60), clean(b.get("message"), 2000)
    try:
        rating = float(b.get("rating"))
    except (TypeError, ValueError):
        return None
    if not category or len(message) < 5 or not (1 <= rating <= 5):
        return None
    return category, round(rating), message


@app.post("/api/feedback")
@require_auth
def feedback_create():
    if not rate_limit(f"fb:{g.user['id']}", 30, 3600):
        return err("Too many submissions. Try again later.", 429)
    v = valid_feedback(body())
    if not v:
        return err("Choose a category, a rating from 1 to 5, and write at least 5 characters.")
    fid = insert("feedback", {"user_id": g.user["id"], "category": v[0], "rating": v[1],
                              "message": v[2], "status": "new", "created_at": now(), "updated_at": now()})
    return jsonify({"feedback": fb_view(one("SELECT * FROM feedback WHERE id=?", (fid,)))}), 201


@app.get("/api/feedback/mine")
@require_auth
def feedback_mine():
    return jsonify({"feedback": [fb_view(f) for f in
                    all_rows("SELECT * FROM feedback WHERE user_id=? ORDER BY id DESC", (g.user["id"],))]})


@app.patch("/api/feedback/<int:fid>")
@require_auth
def feedback_edit(fid):
    f = one("SELECT * FROM feedback WHERE id=?", (fid,))
    if not f or f["user_id"] != g.user["id"]:
        return err("Feedback not found.", 404)
    if f["status"] != "new":
        return err("Only new feedback can be edited.")
    v = valid_feedback(body())
    if not v:
        return err("Choose a category, a rating from 1 to 5, and write at least 5 characters.")
    run("UPDATE feedback SET category=?,rating=?,message=?,updated_at=? WHERE id=?",
        (v[0], v[1], v[2], now(), fid))
    return jsonify({"feedback": fb_view(one("SELECT * FROM feedback WHERE id=?", (fid,)))})


@app.delete("/api/feedback/<int:fid>")
@require_auth
def feedback_delete(fid):
    f = one("SELECT * FROM feedback WHERE id=?", (fid,))
    if not f or f["user_id"] != g.user["id"]:
        return err("Feedback not found.", 404)
    if f["status"] != "new":
        return err("Only new feedback can be deleted.")
    run("DELETE FROM feedback WHERE id=?", (fid,))
    return jsonify({"ok": True})


def valid_report(b):
    typ, title = clean(b.get("type"), 60), clean(b.get("title"), 160)
    desc, related = clean(b.get("description"), 3000), clean(b.get("related"), 160)
    if not typ or len(title) < 4 or len(desc) < 10:
        return None
    return typ, title, desc, related


@app.post("/api/reports")
@require_auth
def report_create():
    if not rate_limit(f"rp:{g.user['id']}", 30, 3600):
        return err("Too many submissions. Try again later.", 429)
    v = valid_report(body())
    if not v:
        return err("Choose a type, add a title, and describe the issue in at least 10 characters.")
    rid = insert("reports", {"user_id": g.user["id"], "type": v[0], "title": v[1], "description": v[2],
                             "related": v[3] or None, "status": "open", "created_at": now(), "updated_at": now()})
    return jsonify({"report": rp_view(one("SELECT * FROM reports WHERE id=?", (rid,)))}), 201


@app.get("/api/reports/mine")
@require_auth
def reports_mine():
    return jsonify({"reports": [rp_view(r) for r in
                    all_rows("SELECT * FROM reports WHERE user_id=? ORDER BY id DESC", (g.user["id"],))]})


@app.patch("/api/reports/<int:rid>")
@require_auth
def report_edit(rid):
    r = one("SELECT * FROM reports WHERE id=?", (rid,))
    if not r or r["user_id"] != g.user["id"]:
        return err("Report not found.", 404)
    if r["status"] != "open":
        return err("Only open reports can be edited.")
    v = valid_report(body())
    if not v:
        return err("Choose a type, add a title, and describe the issue in at least 10 characters.")
    run("UPDATE reports SET type=?,title=?,description=?,related=?,updated_at=? WHERE id=?",
        (v[0], v[1], v[2], v[3] or None, now(), rid))
    return jsonify({"report": rp_view(one("SELECT * FROM reports WHERE id=?", (rid,)))})


@app.delete("/api/reports/<int:rid>")
@require_auth
def report_delete(rid):
    r = one("SELECT * FROM reports WHERE id=?", (rid,))
    if not r or r["user_id"] != g.user["id"]:
        return err("Report not found.", 404)
    if r["status"] != "open":
        return err("Only open reports can be deleted.")
    run("DELETE FROM reports WHERE id=?", (rid,))
    return jsonify({"ok": True})


# ---------- admin (v1) ----------
@app.get("/api/admin/stats")
@require_admin
def admin_stats():
    def count(sql):
        return int(one(sql)["c"])
    return jsonify({"stats": {
        "users": count("SELECT COUNT(*) AS c FROM users"),
        "feedback": count("SELECT COUNT(*) AS c FROM feedback"),
        "reports": count("SELECT COUNT(*) AS c FROM reports"),
        "openReports": count("SELECT COUNT(*) AS c FROM reports WHERE status='open'"),
        "blockedUsers": count("SELECT COUNT(*) AS c FROM users WHERE status='blocked'"),
        "guides": len(all_guides()), "areas": len(CATEGORIES), "templates": len(ALL_SEED_TEMPLATES)}})


@app.get("/api/admin/users")
@require_admin
def admin_users():
    q = clean(request.args.get("search"), 100).lower()
    users = all_rows("""SELECT u.*,
        (SELECT COUNT(*) FROM feedback f WHERE f.user_id=u.id) AS feedback_count,
        (SELECT COUNT(*) FROM reports r WHERE r.user_id=u.id) AS report_count
        FROM users u ORDER BY u.id ASC""")
    if q:
        users = [u for u in users if q in (u["name"] + " " + u["email"]).lower()]
    return jsonify({"users": [{"id": u["id"], "name": u["name"], "emailMasked": mask_email(u["email"]),
                               "phoneMasked": mask_phone(u["phone"]), "role": u["role"], "status": u["status"],
                               "createdAt": u["created_at"], "feedbackCount": int(u["feedback_count"]),
                               "reportCount": int(u["report_count"])} for u in users]})


@app.post("/api/admin/users/<int:uid>/block")
@require_admin
def admin_block(uid):
    target = one("SELECT * FROM users WHERE id=?", (uid,))
    if not target:
        return err("User not found.", 404)
    if target["role"] == "admin":
        return err("Admin accounts cannot be blocked.")
    blocked = body().get("blocked") is not False
    run("UPDATE users SET status=? WHERE id=?", ("blocked" if blocked else "active", uid))
    if blocked:
        bump_session_version(uid)
    audit(g.user["id"], "block_user" if blocked else "unblock_user", uid)
    return jsonify({"ok": True, "status": "blocked" if blocked else "active"})


@app.delete("/api/admin/users/<int:uid>")
@require_admin
def admin_remove_user(uid):
    target = one("SELECT * FROM users WHERE id=?", (uid,))
    if not target:
        return err("User not found.", 404)
    if uid == g.user["id"]:
        return err("You cannot remove your own admin account.")
    if target["role"] == "admin":
        return err("Admin accounts cannot be removed here.")
    audit(g.user["id"], "remove_user", uid, "Removed by admin")
    bump_session_version(uid)
    delete_user(uid)
    return jsonify({"ok": True})


@app.get("/api/admin/feedback")
@require_admin
def admin_feedback():
    rows = all_rows("SELECT f.*, u.name AS user_name FROM feedback f JOIN users u ON u.id=f.user_id ORDER BY f.id DESC")
    return jsonify({"feedback": [{**fb_view(f), "userId": f["user_id"],
                                  "userFirstName": first_name(f["user_name"])} for f in rows]})


@app.patch("/api/admin/feedback/<int:fid>")
@require_admin
def admin_feedback_status(fid):
    if not one("SELECT id FROM feedback WHERE id=?", (fid,)):
        return err("Feedback not found.", 404)
    status = clean(body().get("status"), 20)
    if status not in ("new", "reviewed"):
        return err("Status must be new or reviewed.")
    run("UPDATE feedback SET status=?,updated_at=? WHERE id=?", (status, now(), fid))
    return jsonify({"feedback": fb_view(one("SELECT * FROM feedback WHERE id=?", (fid,)))})


@app.delete("/api/admin/feedback/<int:fid>")
@require_admin
def admin_feedback_delete(fid):
    if not one("SELECT id FROM feedback WHERE id=?", (fid,)):
        return err("Feedback not found.", 404)
    run("DELETE FROM feedback WHERE id=?", (fid,))
    return jsonify({"ok": True})


@app.get("/api/admin/reports")
@require_admin
def admin_reports():
    rows = all_rows("SELECT r.*, u.name AS user_name FROM reports r JOIN users u ON u.id=r.user_id ORDER BY r.id DESC")
    return jsonify({"reports": [{**rp_view(r), "userId": r["user_id"],
                                 "userFirstName": first_name(r["user_name"])} for r in rows]})


@app.patch("/api/admin/reports/<int:rid>")
@require_admin
def admin_report_status(rid):
    r = one("SELECT * FROM reports WHERE id=?", (rid,))
    if not r:
        return err("Report not found.", 404)
    status, reply = clean(body().get("status"), 20), clean(body().get("adminReply"), 2000)
    if status not in ("open", "in-progress", "resolved"):
        return err("Status must be open, in-progress or resolved.")
    run("UPDATE reports SET status=?,admin_reply=?,updated_at=? WHERE id=?", (status, reply or None, now(), rid))
    if status == "resolved":
        audit(g.user["id"], "resolve_report", r["user_id"], f"Report #{rid}")
        notify(r["user_id"], "Your report was resolved", r["title"], "ticket")
    return jsonify({"report": rp_view(one("SELECT * FROM reports WHERE id=?", (rid,)))})


@app.delete("/api/admin/reports/<int:rid>")
@require_admin
def admin_report_delete(rid):
    if not one("SELECT id FROM reports WHERE id=?", (rid,)):
        return err("Report not found.", 404)
    run("DELETE FROM reports WHERE id=?", (rid,))
    return jsonify({"ok": True})


@app.get("/api/admin/audit")
@require_admin
def admin_audit():
    rows = all_rows("SELECT * FROM audit_log ORDER BY id DESC LIMIT 100")
    return jsonify({"audit": [{"id": a["id"], "adminId": a["admin_id"], "action": a["action"],
                               "targetUserId": a["target_user_id"], "detail": a["detail"],
                               "createdAt": a["created_at"]} for a in rows]})


# ---------- centres, search, dashboard ----------
def typo_match(q, text):
    text = text.lower()
    if q in text:
        return True
    i = 0
    for ch in text:
        if i < len(q) and ch == q[i]:
            i += 1
        if i >= len(q):
            return True
    return len(q) >= 4 and i >= len(q) - 1


@app.get("/api/centres")
def centres():
    return jsonify(CENTRES)


@app.get("/api/centres/government")
def centres_government():
    return jsonify({"services": CENTRES["govServices"],
                    "disclaimer": ("Guidance only, last checked " + CENTRES["CHECKED"] +
                                   ". Verify on the official website. This site is not affiliated with any "
                                   "government department. Never share Aadhaar number, OTP or bank password here.")})


@app.get("/api/search")
def search():
    q = clean(request.args.get("q"), 100).lower()
    cat = clean(request.args.get("category"), 40)
    user = current_user()
    guides = all_guides()
    if cat and cat != "all":
        guides = [x for x in guides if x["category"] == cat]
    results = [x for x in guides if typo_match(q, x["title"] + " " + x["summary"] + " " + x["category"])] if q else guides
    gov = [s for s in CENTRES["govServices"] if typo_match(q, s["name"] + " " + s["desc"])] if q else []
    edu = [s for s in CENTRES["education"] if typo_match(q, s["title"] + " " + s["desc"])] if q else []
    tmpl = [t for t in ALL_SEED_TEMPLATES if typo_match(q, t["name"] + " " + t["desc"])] if q else []
    if q and user:
        insert("search_history", {"user_id": user["id"], "query": q, "created_at": now()})
    return jsonify({"guides": results, "government": gov, "education": edu, "templates": tmpl,
                    "suggestions": list(dict.fromkeys(x["title"] for x in results[:5])) if q else [],
                    "related": [{"id": x["id"], "title": x["title"]} for x in results[:3]]})


@app.get("/api/search/popular")
@require_auth
def search_popular():
    rows = all_rows("SELECT query, COUNT(*) AS c FROM search_history GROUP BY query ORDER BY c DESC LIMIT 8")
    return jsonify({"popular": [r["query"] for r in rows]})


@app.get("/api/search/history")
@require_auth
def search_history():
    return jsonify({"history": all_rows(
        "SELECT query, created_at FROM search_history WHERE user_id=? ORDER BY id DESC LIMIT 20", (g.user["id"],))})


@app.delete("/api/search/history")
@require_auth
def search_history_clear():
    run("DELETE FROM search_history WHERE user_id=?", (g.user["id"],))
    return jsonify({"ok": True})


@app.get("/api/bookmarks")
@require_auth
def bookmarks():
    rows = all_rows("SELECT guide_id FROM bookmarks WHERE user_id=? ORDER BY id DESC", (g.user["id"],))
    guides = {x["id"]: x for x in all_guides()}
    return jsonify({"bookmarks": [guides[r["guide_id"]] for r in rows if r["guide_id"] in guides]})


@app.post("/api/bookmarks")
@require_auth
def bookmark_add():
    gid = clean(body().get("guideId"), 80)
    if not any(x["id"] == gid for x in all_guides()):
        return err("Guide not found.", 404)
    try:
        insert("bookmarks", {"user_id": g.user["id"], "guide_id": gid, "created_at": now()})
    except sqlite3.IntegrityError:
        pass
    activity(g.user["id"], "save_guide", gid)
    return jsonify({"ok": True}), 201


@app.delete("/api/bookmarks/<gid>")
@require_auth
def bookmark_remove(gid):
    run("DELETE FROM bookmarks WHERE user_id=? AND guide_id=?", (g.user["id"], clean(gid, 80)))
    return jsonify({"ok": True})


@app.post("/api/guides/<gid>/view")
def guide_view(gid):
    gid = clean(gid, 80)
    if not any(x["id"] == gid for x in all_guides()):
        return err("Guide not found.", 404)
    if not rate_limit("gv:" + (request.remote_addr or ""), 120, 3600):
        return err("Too many requests. Try again later.", 429)
    user = current_user()
    insert("guide_views", {"user_id": user["id"] if user else None,
                           "guide_id": gid, "created_at": now()})
    return jsonify({"ok": True})


@app.patch("/api/me/profile")
@require_auth
def profile_update():
    b = body()
    # B-02: only update fields present in the request body; an omitted
    # field keeps its stored value (a partial PATCH must never wipe
    # phone/bio or silently re-enable the public name).
    name = clean(b.get("name"), 80) if "name" in b else g.user["name"]
    phone = clean(b.get("phone"), 20) if "phone" in b else g.user["phone"]
    bio = clean(b.get("bio"), 300) if "bio" in b else (g.user.get("bio") or "")
    color = b.get("avatarColor") if b.get("avatarColor") in ("blue", "green", "orange", "purple", "teal") else (g.user.get("avatar_color") or "blue")
    language = b.get("language") if b.get("language") in ("en", "hi") else (g.user.get("language") or "en")
    pub = (0 if b.get("privacyPublicName") is False else 1) if "privacyPublicName" in b else (1 if g.user.get("privacy_public_name") is None else int(g.user["privacy_public_name"]))
    if len(name) < 2:
        return err("Please enter your full name.")
    if phone and not re.match(r"^[+\d][\d\s-]{6,18}$", phone):
        return err("Please enter a valid phone number, or leave it blank.")
    run("UPDATE users SET name=?,phone=?,bio=?,avatar_color=?,language=?,privacy_public_name=? WHERE id=?",
        (name, phone or None, bio or None, color, language, pub, g.user["id"]))
    activity(g.user["id"], "update_profile")
    return jsonify({"ok": True})


@app.get("/api/dashboard")
@require_auth
def dashboard():
    uid = g.user["id"]
    guides = {x["id"]: x for x in all_guides()}
    bm = all_rows("SELECT guide_id FROM bookmarks WHERE user_id=? ORDER BY id DESC LIMIT 20", (uid,))
    views = all_rows("SELECT guide_id, MAX(created_at) AS at FROM guide_views WHERE user_id=? GROUP BY guide_id ORDER BY at DESC LIMIT 10", (uid,))
    unread = one("SELECT COUNT(*) AS c FROM notifications WHERE user_id=? AND is_read=0", (uid,))
    return jsonify({
        "savedGuides": [guides[r["guide_id"]] for r in bm if r["guide_id"] in guides],
        "recentlyViewed": [guides[r["guide_id"]] for r in views if r["guide_id"] in guides],
        "searchHistory": all_rows("SELECT query, created_at FROM search_history WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)),
        "aiConversations": all_rows("SELECT id,title,updated_at FROM ai_conversations WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)),
        "recentCalculators": all_rows("SELECT calculator, created_at FROM calculator_usage WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)),
        "downloads": all_rows("SELECT resource_id, created_at FROM downloads WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)),
        "activity": all_rows("SELECT action,detail,created_at FROM activity WHERE user_id=? ORDER BY id DESC LIMIT 20", (uid,)),
        "actionPlans": [plan_view(r) for r in all_rows(
            "SELECT * FROM action_plans WHERE user_id=? ORDER BY (status='completed'), updated_at DESC, id DESC LIMIT 20", (uid,))],
        "unreadNotifications": int(unread["c"])})



# ---------- My Action Plan (Week 1 feature) ----------
def plan_view(plan, with_steps=False):
    steps = all_rows(
        "SELECT * FROM action_plan_steps WHERE plan_id=? ORDER BY step_index ASC", (plan["id"],))
    total = len(steps)
    done = sum(1 for st in steps if int(st["done"]))
    out = {"id": plan["id"], "guideId": plan["guide_id"], "title": plan["title"],
           "status": plan["status"], "createdAt": plan["created_at"],
           "updatedAt": plan["updated_at"], "totalSteps": total, "doneSteps": done,
           "progress": round(done * 100 / total) if total else 0}
    if with_steps:
        out["steps"] = [{"id": st["id"], "index": st["step_index"], "text": st["text"],
                         "done": bool(int(st["done"])), "doneAt": st["done_at"]}
                        for st in steps]
    return out


def own_plan(plan_id):
    """Return the plan only if it belongs to the logged-in user (isolation)."""
    return one("SELECT * FROM action_plans WHERE id=? AND user_id=?",
               (plan_id, g.user["id"]))


@app.get("/api/action-plans")
@require_auth
def action_plans_list():
    rows = all_rows(
        "SELECT * FROM action_plans WHERE user_id=? "
        "ORDER BY (status='completed'), updated_at DESC, id DESC", (g.user["id"],))
    return jsonify({"plans": [plan_view(r) for r in rows]})


@app.post("/api/action-plans")
@require_auth
def action_plan_create():
    gid = clean(body().get("guideId"), 80)
    guide = next((x for x in all_guides() if x["id"] == gid), None)
    if not guide:
        return err("Guide not found.", 404)
    steps = [clean(st, 1000) for st in (guide.get("steps") or []) if clean(st, 1000)]
    if not steps:
        return err("This guide has no step-by-step checklist yet, so an action plan "
                   "cannot be created from it. Please choose another guide.", 422)
    existing = one("SELECT * FROM action_plans WHERE user_id=? AND guide_id=? AND status='active' "
                   "ORDER BY id DESC", (g.user["id"], gid))
    if existing:
        return jsonify({"plan": plan_view(existing, with_steps=True), "existing": True,
                        "message": "You already have an active action plan for this guide."}), 200
    # B-08: plan + steps in a single transaction — a mid-loop failure
    # must not leave a plan with missing steps.
    conn = db_conn()
    try:
        cur = conn.execute(
            "INSERT INTO action_plans(user_id,guide_id,title,status,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?)",
            (g.user["id"], gid, clean(guide["title"], 240), "active", now(), now()))
        pid = cur.lastrowid
        for i, text in enumerate(steps):
            conn.execute(
                "INSERT INTO action_plan_steps(plan_id,step_index,text,done,done_at) "
                "VALUES(?,?,?,?,?)", (pid, i, text, 0, None))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    activity(g.user["id"], "create_action_plan", gid)
    return jsonify({"plan": plan_view(own_plan(pid), with_steps=True), "existing": False}), 201


@app.get("/api/action-plans/<int:pid>")
@require_auth
def action_plan_detail(pid):
    plan = own_plan(pid)
    if not plan:
        return err("Action plan not found.", 404)
    return jsonify({"plan": plan_view(plan, with_steps=True)})


@app.patch("/api/action-plans/<int:pid>/steps/<int:sid>")
@require_auth
def action_plan_step_toggle(pid, sid):
    plan = own_plan(pid)
    if not plan:
        return err("Action plan not found.", 404)
    step = one("SELECT * FROM action_plan_steps WHERE id=? AND plan_id=?", (sid, pid))
    if not step:
        return err("Step not found.", 404)
    b = body()
    done = bool(b["done"]) if isinstance(b.get("done"), bool) else not bool(int(step["done"]))
    run("UPDATE action_plan_steps SET done=?, done_at=? WHERE id=? AND plan_id=?",
        (1 if done else 0, now() if done else None, sid, pid))
    view = plan_view(plan, with_steps=True)
    status = "completed" if view["totalSteps"] and view["doneSteps"] == view["totalSteps"] else "active"
    run("UPDATE action_plans SET status=?, updated_at=? WHERE id=? AND user_id=?",
        (status, now(), pid, g.user["id"]))
    activity(g.user["id"], "action_plan_step_done" if done else "action_plan_step_undone",
             plan["guide_id"])
    return jsonify({"plan": plan_view(own_plan(pid), with_steps=True)})


@app.post("/api/action-plans/<int:pid>/complete")
@require_auth
def action_plan_complete(pid):
    if not own_plan(pid):
        return err("Action plan not found.", 404)
    run("UPDATE action_plans SET status='completed', updated_at=? WHERE id=? AND user_id=?",
        (now(), pid, g.user["id"]))
    activity(g.user["id"], "complete_action_plan", str(pid))
    return jsonify({"plan": plan_view(own_plan(pid), with_steps=True)})


@app.post("/api/action-plans/<int:pid>/reopen")
@require_auth
def action_plan_reopen(pid):
    if not own_plan(pid):
        return err("Action plan not found.", 404)
    run("UPDATE action_plans SET status='active', updated_at=? WHERE id=? AND user_id=?",
        (now(), pid, g.user["id"]))
    activity(g.user["id"], "reopen_action_plan", str(pid))
    return jsonify({"plan": plan_view(own_plan(pid), with_steps=True)})


@app.delete("/api/action-plans/<int:pid>")
@require_auth
def action_plan_delete(pid):
    plan = own_plan(pid)
    if not plan:
        return err("Action plan not found.", 404)
    run("DELETE FROM action_plan_steps WHERE plan_id=?", (pid,))
    run("DELETE FROM action_plans WHERE id=? AND user_id=?", (pid, g.user["id"]))
    activity(g.user["id"], "delete_action_plan", plan["guide_id"])
    return jsonify({"ok": True})


@app.get("/api/notifications")
@require_auth
def notifications():
    rows = all_rows("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 50", (g.user["id"],))
    return jsonify({"notifications": [{"id": n["id"], "title": n["title"], "body": n["body"],
                                       "kind": n["kind"], "read": bool(int(n["is_read"])),
                                       "createdAt": n["created_at"]} for n in rows]})


@app.post("/api/notifications/<int:nid>/read")
@require_auth
def notification_read(nid):
    run("UPDATE notifications SET is_read=1 WHERE id=? AND user_id=?", (nid, g.user["id"]))
    return jsonify({"ok": True})


@app.post("/api/notifications/read-all")
@require_auth
def notifications_read_all():
    run("UPDATE notifications SET is_read=1 WHERE user_id=?", (g.user["id"],))
    return jsonify({"ok": True})


@app.get("/api/notifications/prefs")
@require_auth
def notification_prefs():
    p = one("SELECT * FROM notification_prefs WHERE user_id=?", (g.user["id"],))
    prefs = ({"announcements": bool(int(p["announcements"])), "alerts": bool(int(p["alerts"])),
              "emailOptIn": bool(int(p["email_opt_in"]))} if p else
             {"announcements": True, "alerts": True, "emailOptIn": False})
    return jsonify({"prefs": prefs, "emailConfigured": bool(os.environ.get("EMAIL_PROVIDER_API_KEY"))})


@app.patch("/api/notifications/prefs")
@require_auth
def notification_prefs_update():
    b = body()
    a = 0 if b.get("announcements") is False else 1
    al = 0 if b.get("alerts") is False else 1
    em = 1 if b.get("emailOptIn") else 0
    if one("SELECT user_id FROM notification_prefs WHERE user_id=?", (g.user["id"],)):
        run("UPDATE notification_prefs SET announcements=?,alerts=?,email_opt_in=? WHERE user_id=?",
            (a, al, em, g.user["id"]))
    else:
        insert("notification_prefs", {"user_id": g.user["id"], "announcements": a, "alerts": al, "email_opt_in": em})
    out = {"ok": True}
    if em and not os.environ.get("EMAIL_PROVIDER_API_KEY"):
        out["note"] = ("Email preference saved. Email sending needs an email provider configured by the "
                       "administrator; in-app notifications work now.")
    return jsonify(out)


@app.get("/api/announcements")
def announcements():
    rows = all_rows("SELECT * FROM announcements WHERE publish_at<=? ORDER BY id DESC LIMIT 20", (now(),))
    return jsonify({"announcements": [{"id": a["id"], "title": a["title"], "body": a["body"],
                                       "kind": a["kind"], "publishAt": a["publish_at"]} for a in rows]})


@app.get("/api/tools/calculators")
def calculators_list():
    return jsonify({"calculators": list(CALCULATORS)})


@app.post("/api/tools/calc/<name>")
def calculator_run(name):
    fn = CALCULATORS.get(name)
    if not fn:
        return err("Calculator not found.", 404)
    try:
        result = fn(body())
    except ValueError as exc:
        return err(str(exc))
    user = current_user()
    try:
        insert("calculator_usage", {"user_id": user["id"] if user else None,
                                    "calculator": name, "created_at": now()})
    except sqlite3.Error:
        pass
    return jsonify({"result": result, "disclaimer": "Estimate only, not financial advice or a guaranteed return."})


# ---------- AI assistant ----------
AI_SYSTEM = ("You are the Dukh Harta, Sukh Karta assistant. Answer in the user language (Hindi or English), "
             "simply and helpfully. Never invent official information, government benefits, emergency numbers, "
             "legal rules or medical instructions. Distinguish general educational information from professional "
             "advice; add medical/legal/financial disclaimers when relevant. Never ask for passwords, OTPs, PINs, "
             "Aadhaar numbers or bank credentials. For emergencies advise calling 112; for online money fraud "
             "advise 1930 and cybercrime.gov.in.")


def fallback_answer(message, lang):
    q = message.lower()
    scored = []
    for guide in all_guides():
        s = sum(1 for w in re.split(r"\W+", q) if len(w) > 3 and w in (guide["title"] + " " + guide["summary"]).lower())
        scored.append((s, guide))
    scored.sort(key=lambda x: -x[0])
    top = [guide for s, guide in scored if s > 0][:3]
    hi = lang == "hi" or bool(re.search(r"[\u0900-\u097F]", message))
    if re.search(r"(otp|password|pin|cvv)", message, re.I) and re.search(r"(share|send|give|bata|bhejo)", message, re.I):
        text = ("कृपया OTP, PIN या password किसी के साथ साझा न करें — बैंक या कोई अधिकारी यह कभी नहीं माँगता। अगर पैसे गए हैं तो तुरंत बैंक और 1930 पर कॉल करें."
                if hi else
                "Please never share OTP, PIN or password with anyone — no bank or official ever asks for them. If money is lost, call your bank and 1930 immediately.")
        return text, top
    if top:
        guide = top[0]
        steps = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(guide["steps"]))
        text = ((f"यहाँ हमारी गाइड से मदद है (यह लाइव AI मॉडल नहीं है):\n" if hi else
                 "Here is help from our guides (this is guide-based help, not a live AI model):\n") +
                f"{guide['title']} — {guide['summary']}\n{steps}\n" +
                ("सावधान: " if hi else "Warning: ") + guide["dont"] + "\n" +
                ("रिपोर्ट/मदद: " if hi else "Report/help: ") + guide["report"] +
                "\n\nGeneral educational information only, not professional advice. Verify official details on the official website.")
        return text, top
    text = ("मुझे इस सवाल पर कोई गाइड नहीं मिली। कृपया थोड़ा विस्तार से लिखें, या ऊपर दिए सुझाए सवालों में से चुनें। आप Feedback/Report से admin से भी पूछ सकते हैं। आपातकाल में 112 और ऑनलाइन धोखाधड़ी में 1930 पर कॉल करें."
            if hi else
            "I could not find a guide for that question. Please write a little more detail, or try a suggested question. You can also ask the administrator through Feedback/Report. In an emergency call 112; for online money fraud call 1930.")
    return text, []


@app.post("/api/ai/chat")
def ai_chat():
    b = body()
    message = clean(b.get("message"), 2000)
    lang = "hi" if b.get("language") == "hi" else "en"
    if len(message) < 2:
        return err("Please write a question.")
    if not rate_limit("ai:" + (request.remote_addr or ""), 60, 3600):
        return err("Too many questions. Try again later.", 429)
    user = current_user()
    conversation_id = int(b["conversationId"]) if str(b.get("conversationId") or "").isdigit() else None
    history = []
    if user:
        limit_row = one("SELECT value FROM app_settings WHERE key='ai_daily_limit'")
        try:
            limit = int(limit_row["value"]) if limit_row else 50
        except (TypeError, ValueError):
            limit = 50
        used = one("SELECT COUNT(*) AS c FROM ai_messages WHERE user_id=? AND role='user' AND created_at LIKE ?",
                   (user["id"], now()[:10] + "%"))
        if int(used["c"]) >= limit:
            return err("Daily AI question limit reached. Try again tomorrow.", 429)
        if conversation_id:
            conv = one("SELECT * FROM ai_conversations WHERE id=? AND user_id=?", (conversation_id, user["id"]))
            if not conv:
                return err("Conversation not found.", 404)
            history = all_rows("SELECT role,content FROM ai_messages WHERE conversation_id=? ORDER BY id ASC LIMIT 20",
                               (conversation_id,))
        else:
            conversation_id = insert("ai_conversations", {"user_id": user["id"], "title": message[:80],
                                                          "created_at": now(), "updated_at": now()})
        insert("ai_messages", {"conversation_id": conversation_id, "user_id": user["id"],
                               "role": "user", "content": message, "created_at": now()})
    mode, related = "guide-based", []
    answer = None
    if os.environ.get("AI_API_KEY"):
        try:
            base = (os.environ.get("AI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
            payload = json.dumps({"model": os.environ.get("AI_MODEL") or "gpt-4o-mini",
                                  "messages": [{"role": "system", "content": AI_SYSTEM}] +
                                  [{"role": h["role"], "content": h["content"]} for h in history] +
                                  [{"role": "user", "content": message}]}).encode()
            req = urllib.request.Request(base + "/chat/completions", data=payload, method="POST",
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": "Bearer " + os.environ["AI_API_KEY"]})
            with urllib.request.urlopen(req, timeout=20) as resp:
                # B-10: cap the live-AI response read (64 KB) so a
                # misbehaving AI_BASE_URL cannot return an unbounded body.
                data = json.loads(resp.read(65536).decode())
            answer = data["choices"][0]["message"]["content"]
            if not answer:
                raise ValueError("Empty AI response")
            mode = "ai"
            related = fallback_answer(message, lang)[1]
        except Exception:
            text, related = fallback_answer(message, lang)
            answer = text + "\n\n(Note: the configured AI service could not be reached, so this answer is from our guides.)"
    else:
        answer, related = fallback_answer(message, lang)
    message_id = None
    if user:
        message_id = insert("ai_messages", {"conversation_id": conversation_id, "user_id": user["id"],
                                            "role": "assistant", "content": answer, "mode": mode,
                                            "created_at": now()})
        run("UPDATE ai_conversations SET updated_at=? WHERE id=?", (now(), conversation_id))
        activity(user["id"], "ai_question", message[:80])
    out = {"answer": answer, "mode": mode, "conversationId": conversation_id, "messageId": message_id,
           "relatedGuides": [{"id": x["id"], "title": x["title"], "category": x["category"]} for x in related],
           "saved": bool(user)}
    if not user:
        out["note"] = "Guest conversation is not saved. Log in to keep history."
    return jsonify(out)


@app.get("/api/ai/conversations")
@require_auth
def ai_conversations():
    return jsonify({"conversations": all_rows(
        "SELECT id,title,created_at,updated_at FROM ai_conversations WHERE user_id=? ORDER BY id DESC LIMIT 50",
        (g.user["id"],))})


@app.get("/api/ai/conversations/<int:cid>")
@require_auth
def ai_conversation(cid):
    conv = one("SELECT * FROM ai_conversations WHERE id=? AND user_id=?", (cid, g.user["id"]))
    if not conv:
        return err("Conversation not found.", 404)
    messages = all_rows("SELECT id,role,content,mode,created_at FROM ai_messages WHERE conversation_id=? ORDER BY id ASC", (cid,))
    return jsonify({"conversation": conv, "messages": messages})


@app.delete("/api/ai/conversations/<int:cid>")
@require_auth
def ai_conversation_delete(cid):
    conv = one("SELECT * FROM ai_conversations WHERE id=? AND user_id=?", (cid, g.user["id"]))
    if not conv:
        return err("Conversation not found.", 404)
    run("DELETE FROM ai_messages WHERE conversation_id=?", (cid,))
    run("DELETE FROM ai_conversations WHERE id=?", (cid,))
    return jsonify({"ok": True})


@app.post("/api/ai/feedback")
def ai_feedback():
    if not rate_limit("aifb:" + (request.remote_addr or ""), 30, 3600):
        return err("Too many submissions. Try again later.", 429)
    user = current_user()
    b = body()
    mid = int(b["messageId"]) if str(b.get("messageId") or "").isdigit() else None
    insert("ai_feedback", {"user_id": user["id"] if user else None, "message_id": mid,
                           "helpful": 1 if b.get("helpful") else 0,
                           "reason": clean(b.get("reason"), 500) or None, "created_at": now()})
    return jsonify({"ok": True}), 201


@app.post("/api/ai/report-answer")
@require_auth
def ai_report_answer():
    b = body()
    rid = insert("content_reports", {"user_id": g.user["id"], "target_type": "ai_answer",
                                     "target_id": str(int(b["messageId"])) if str(b.get("messageId") or "").isdigit() else "",
                                     "reason": clean(b.get("reason"), 1000) or "Reported AI answer",
                                     "status": "open", "created_at": now()})
    return jsonify({"ok": True, "id": rid}), 201


# ---------- quiz ----------
@app.get("/api/quiz/categories")
def quiz_categories():
    return jsonify({"categories": all_rows(
        "SELECT category, difficulty, COUNT(*) AS c FROM quiz_questions WHERE active=1 GROUP BY category, difficulty")})


@app.get("/api/quiz/questions")
def quiz_questions():
    cat, diff = clean(request.args.get("category"), 40), clean(request.args.get("difficulty"), 20)
    try:
        limit = int(request.args.get("limit") or 20)
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 50))
    rows = all_rows("SELECT * FROM quiz_questions WHERE active=1 ORDER BY id ASC")
    if cat:
        rows = [r for r in rows if r["category"] == cat]
    if diff:
        rows = [r for r in rows if r["difficulty"] == diff]
    # B-10: shuffle per request so questions beyond the first page are
    # reachable and the order varies; `limit` caps the batch.
    random.shuffle(rows)
    return jsonify({"questions": [{"id": r["id"], "category": r["category"], "difficulty": r["difficulty"],
                                   "question": r["question"], "options": json.loads(r["options"])}
                                  for r in rows[:limit]]})


@app.post("/api/quiz/submit")
def quiz_submit():
    b = body()
    answers = b.get("answers")[:50] if isinstance(b.get("answers"), list) else []
    if not answers:
        return err("Answer at least one question.")
    score, details = 0, []
    for a in answers:
        if not isinstance(a, dict):
            continue
        row = one("SELECT * FROM quiz_questions WHERE id=? AND active=1",
                  (int(a["id"]) if str(a.get("id") or "").isdigit() else -1,))
        if not row:
            continue
        correct = int(a.get("choice", -1)) == int(row["answer"]) if str(a.get("choice", "")).lstrip("-").isdigit() else False
        score += 1 if correct else 0
        details.append({"id": row["id"], "correct": correct,
                        "correctAnswer": int(row["answer"]), "explanation": row["explanation"]})
    if not details:
        return err("No valid questions submitted.")
    user = current_user()
    category = clean(b.get("category"), 40) or "mixed"
    if user:
        insert("quiz_results", {"user_id": user["id"], "category": category, "score": score,
                                "total": len(details), "created_at": now()})
        activity(user["id"], "quiz", f"{category} {score}/{len(details)}")
    return jsonify({"score": score, "total": len(details), "details": details, "saved": bool(user)})


@app.get("/api/quiz/history")
@require_auth
def quiz_history():
    rows = all_rows("SELECT * FROM quiz_results WHERE user_id=? ORDER BY id DESC LIMIT 50", (g.user["id"],))
    return jsonify({"history": rows, "progress": {"attempts": len(rows),
                    "best": max([int(r["score"]) for r in rows], default=0)}})


# ---------- community ----------
def display_name(row):
    if row and int(row.get("privacy_public_name") or 0) == 0 and row.get("privacy_public_name") is not None:
        return "Community member"
    return first_name(row.get("user_name") if row else "")


@app.get("/api/community/questions")
def community_questions():
    rows = all_rows("""SELECT q.*, u.name AS user_name, u.privacy_public_name FROM community_questions q
        JOIN users u ON u.id=q.user_id WHERE q.status='visible' ORDER BY q.id DESC LIMIT 50""")
    out = []
    for r in rows:
        c = one("SELECT COUNT(*) AS c FROM community_answers WHERE question_id=? AND status='visible'", (r["id"],))
        out.append({"id": r["id"], "title": r["title"], "body": r["body"], "category": r["category"],
                    "author": display_name(r), "answers": int(c["c"]), "createdAt": r["created_at"]})
    return jsonify({"questions": out})


@app.post("/api/community/questions")
@require_auth
def community_ask():
    if not rate_limit(f"cq:{g.user['id']}", 20, 3600):
        return err("Too many posts. Try again later.", 429)
    b = body()
    title, text, category = clean(b.get("title"), 180), clean(b.get("body"), 3000), clean(b.get("category"), 40)
    if len(title) < 8 or len(text) < 10:
        return err("Add a clear title and describe your question.")
    qid = insert("community_questions", {"user_id": g.user["id"], "title": title, "body": text,
                                         "category": category or None, "status": "visible", "created_at": now()})
    return jsonify({"id": qid}), 201


@app.get("/api/community/questions/<int:qid>")
def community_question(qid):
    q = one("""SELECT q.*, u.name AS user_name, u.privacy_public_name FROM community_questions q
        JOIN users u ON u.id=q.user_id WHERE q.id=? AND q.status='visible'""", (qid,))
    if not q:
        return err("Question not found.", 404)
    answers = all_rows("""SELECT a.*, u.name AS user_name, u.privacy_public_name, u.role AS user_role
        FROM community_answers a JOIN users u ON u.id=a.user_id
        WHERE a.question_id=? AND a.status='visible' ORDER BY a.id ASC""", (qid,))
    return jsonify({"question": {"id": q["id"], "title": q["title"], "body": q["body"],
                                 "category": q["category"], "author": display_name(q),
                                 "createdAt": q["created_at"]},
                    "answers": [{"id": a["id"], "body": a["body"], "author": display_name(a),
                                 "role": a["user_role"], "createdAt": a["created_at"]} for a in answers]})


@app.post("/api/community/questions/<int:qid>/answers")
@require_auth
def community_answer(qid):
    if not rate_limit(f"ca:{g.user['id']}", 40, 3600):
        return err("Too many answers. Try again later.", 429)
    q = one("SELECT * FROM community_questions WHERE id=? AND status='visible'", (qid,))
    if not q:
        return err("Question not found.", 404)
    text = clean(body().get("body"), 3000)
    if len(text) < 3:
        return err("Write an answer first.")
    aid = insert("community_answers", {"question_id": qid, "user_id": g.user["id"], "body": text,
                                       "status": "visible", "created_at": now()})
    if q["user_id"] != g.user["id"]:
        notify(q["user_id"], "New answer to your question", q["title"], "community")
    return jsonify({"id": aid}), 201


@app.get("/api/guides/<gid>/comments")
def guide_comments(gid):
    rows = all_rows("""SELECT c.*, u.name AS user_name, u.privacy_public_name FROM guide_comments c
        JOIN users u ON u.id=c.user_id WHERE c.guide_id=? AND c.status='visible'
        ORDER BY c.id DESC LIMIT 50""", (clean(gid, 80),))
    rev = one("SELECT AVG(rating) AS avg, COUNT(*) AS c FROM guide_reviews WHERE guide_id=?", (clean(gid, 80),))
    return jsonify({"comments": [{"id": r["id"], "body": r["body"], "author": display_name(r),
                                  "createdAt": r["created_at"]} for r in rows],
                    "rating": {"average": round(float(rev["avg"]) * 10) / 10 if rev["avg"] else None,
                               "count": int(rev["c"])}})


@app.post("/api/guides/<gid>/comments")
@require_auth
def guide_comment_add(gid):
    if not rate_limit(f"gc:{g.user['id']}", 40, 3600):
        return err("Too many comments. Try again later.", 429)
    if not any(x["id"] == clean(gid, 80) for x in all_guides()):
        return err("Guide not found.", 404)
    text = clean(body().get("body"), 1500)
    if len(text) < 2:
        return err("Write a comment first.")
    cid = insert("guide_comments", {"user_id": g.user["id"], "guide_id": clean(gid, 80),
                                    "body": text, "status": "visible", "created_at": now()})
    return jsonify({"id": cid}), 201


@app.post("/api/guides/<gid>/review")
@require_auth
def guide_review(gid):
    try:
        rating = round(float(body().get("rating")))
    except (TypeError, ValueError):
        return err("Rating must be 1 to 5.")
    if not (1 <= rating <= 5):
        return err("Rating must be 1 to 5.")
    gid, text = clean(gid, 80), clean(body().get("body"), 1000)
    if not any(x["id"] == gid for x in all_guides()):
        return err("Guide not found.", 404)
    existing = one("SELECT id FROM guide_reviews WHERE user_id=? AND guide_id=?", (g.user["id"], gid))
    if existing:
        run("UPDATE guide_reviews SET rating=?,body=? WHERE id=?", (rating, text or None, existing["id"]))
    else:
        insert("guide_reviews", {"user_id": g.user["id"], "guide_id": gid, "rating": rating,
                                 "body": text or None, "created_at": now()})
    return jsonify({"ok": True}), 201


@app.post("/api/content/report")
@require_auth
def content_report():
    b = body()
    typ, tid, reason = clean(b.get("targetType"), 40), clean(b.get("targetId"), 80), clean(b.get("reason"), 1000)
    if not typ or not tid or len(reason) < 5:
        return err("Tell us what is wrong with this content.")
    rid = insert("content_reports", {"user_id": g.user["id"], "target_type": typ, "target_id": tid,
                                     "reason": reason, "status": "open", "created_at": now()})
    return jsonify({"ok": True, "id": rid}), 201


@app.post("/api/success-stories")
@require_auth
def success_story_create():
    b = body()
    if b.get("permission") is not True:
        return err("Please tick permission to publish your story.")
    title, text = clean(b.get("title"), 160), clean(b.get("body"), 3000)
    if len(title) < 5 or len(text) < 20:
        return err("Add a title and your story.")
    sid = insert("success_stories", {"user_id": g.user["id"], "title": title, "body": text,
                                     "permission": 1, "status": "pending", "created_at": now()})
    return jsonify({"ok": True, "id": sid,
                    "note": "Sent for administrator approval. It will appear only after approval."}), 201


@app.get("/api/success-stories")
def success_stories():
    rows = all_rows("""SELECT s.*, u.name AS user_name, u.privacy_public_name FROM success_stories s
        JOIN users u ON u.id=s.user_id WHERE s.status='approved' AND s.permission=1
        ORDER BY s.id DESC LIMIT 20""")
    return jsonify({"stories": [{"id": r["id"], "title": r["title"], "body": r["body"],
                                 "author": display_name(r), "createdAt": r["created_at"]} for r in rows]})


@app.post("/api/tools/generate-letter")
def generate_letter():
    if not rate_limit("letter:" + (request.remote_addr or ""), 30, 3600):
        return err("Too many requests. Try again later.", 429)
    b = body()
    kind = clean(b.get("kind"), 30)
    name = clean(b.get("name"), 80) or "[Your Name]"
    to = clean(b.get("to"), 120) or "[Authority/Company]"
    subject = clean(b.get("subject"), 180) or "[Subject]"
    detail = clean(b.get("detail"), 2000) or "[Write details here]"
    date = now()[:10]
    bodies = {
        "complaint": f"Date: {date}\nTo,\n{to}\n\nSubject: Complaint regarding {subject}\n\nSir/Madam,\n{detail}\n\nI request you to resolve this at the earliest and inform me of the action taken.\n\nName: {name}\nPhone: [Your phone]\n",
        "leave": f"Date: {date}\nTo,\n{to}\n\nSubject: Leave application — {subject}\n\nRespected Sir/Madam,\n{detail}\nKindly grant me leave. I will complete pending work as guided.\n\nThank you.\n{name}\n",
        "general": f"Date: {date}\nTo,\n{to}\n\nSubject: {subject}\n\nRespected Sir/Madam,\n{detail}\n\nThank you for your time.\n\nSincerely,\n{name}\n",
        "email": f"Subject: {subject}\n\nRespected Sir/Madam,\n\n{detail}\n\nThank you for your time.\n\nRegards,\n{name}\n",
    }
    if kind not in bodies:
        return err("Choose complaint, leave, general or email.")
    return jsonify({"text": bodies[kind], "note": "Edit before downloading or sending. Check names, dates and facts."})


@app.get("/api/tools/phrases")
def phrases():
    return jsonify({"phrases": CENTRES["phrases"],
                    "note": "Limited common-phrase helper only. It is not full translation; verify important documents with a qualified translator."})


# ---------- password recovery (admin-assisted) ----------
@app.post("/api/auth/forgot")
def forgot():
    email = clean(body().get("email"), 120).lower()
    if not rate_limit("forgot:" + (request.remote_addr or ""), 10, 3600):
        return err("Too many attempts. Try again later.", 429)
    # B-10: also throttle per target email (3/hr) so rotating IPs cannot
    # flood the admins with reset-request notifications for one user.
    if not rate_limit("forgot-email:" + email, 3, 3600):
        return err("Too many attempts. Try again later.", 429)
    u = one("SELECT * FROM users WHERE email=?", (email,))
    if u and u["role"] != "admin":
        for a in all_rows("SELECT id FROM users WHERE role='admin'"):
            notify(a["id"], "Password reset request",
                   "A user requested password help. Verify identity through a known channel, then generate a reset code from Admin > Users.",
                   "account")
        activity(u["id"], "password_reset_request")
    return jsonify({"ok": True, "message": "If an account exists for this email, the administrator has been notified. Contact the administrator through a known channel to verify your identity and receive a one-time reset code."})


@app.post("/api/auth/reset")
def reset_password():
    b = body()
    email, code = clean(b.get("email"), 120).lower(), clean(b.get("code"), 20)
    # B-01: the 6-digit code must not be brute-forceable — 5 attempts
    # per hour per email+IP, and the code is invalidated after 5 wrong
    # guesses even from different IPs.
    if not rate_limit(f"reset:{email}:{request.remote_addr or ''}", 5, 3600):
        return err("Too many reset attempts. Ask the administrator for a new code.", 429)
    if not valid_password(b.get("newPassword")):
        return err("New password must be at least 8 characters with a letter and a number.")
    u = one("SELECT * FROM users WHERE email=?", (email,))
    if not u:
        return err("Invalid email or reset code.")
    row = one("SELECT value FROM app_settings WHERE key=?", (f"reset:{u['id']}",))
    if not row:
        return err("Invalid email or reset code.")
    # Stored value: "sha256hex:expiry_ms[:failures]".
    parts = str(row["value"]).split(":")
    stored_hash = parts[0]
    try:
        expiry = float(parts[1]) if len(parts) > 1 else 0
    except (TypeError, ValueError):
        expiry = 0
    try:
        failures = int(parts[2]) if len(parts) > 2 else 0
    except (TypeError, ValueError):
        failures = 0
    given = hashlib.sha256(code.encode()).hexdigest()
    if not secrets.compare_digest(given, stored_hash) or time.time() * 1000 > expiry:
        failures += 1
        if failures >= 5:
            run("DELETE FROM app_settings WHERE key=?", (f"reset:{u['id']}",))
        else:
            run("UPDATE app_settings SET value=? WHERE key=?",
                (f"{stored_hash}:{parts[1] if len(parts) > 1 else 0}:{failures}", f"reset:{u['id']}"))
        return err("Reset code is invalid or expired. Ask the administrator for a new code.")
    run("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(b["newPassword"]), u["id"]))
    bump_session_version(u["id"])
    run("DELETE FROM app_settings WHERE key=?", (f"reset:{u['id']}",))
    notify(u["id"], "Password changed", "Your password was reset. If this was not you, contact the administrator immediately.", "account")
    return jsonify({"ok": True})


# ---------- admin v2 ----------
@app.get("/api/admin/analytics")
@require_admin
def admin_analytics():
    def count(sql, params=()):
        return int(one(sql, params)["c"])
    today = now()[:10]
    return jsonify({"analytics": {
        "totalUsers": count("SELECT COUNT(*) AS c FROM users"),
        "newUsersToday": count("SELECT COUNT(*) AS c FROM users WHERE created_at LIKE ?", (today + "%",)),
        "activeUsersToday": count("SELECT COUNT(DISTINCT user_id) AS c FROM login_activity WHERE success=1 AND created_at LIKE ?", (today + "%",)),
        "feedback": count("SELECT COUNT(*) AS c FROM feedback"),
        "openReports": count("SELECT COUNT(*) AS c FROM reports WHERE status='open'"),
        "quizAttempts": count("SELECT COUNT(*) AS c FROM quiz_results"),
        "aiQuestions": count("SELECT COUNT(*) AS c FROM ai_messages WHERE role='user'"),
        "communityQuestions": count("SELECT COUNT(*) AS c FROM community_questions"),
        "downloads": count("SELECT COUNT(*) AS c FROM downloads")},
        "mostViewedGuides": all_rows("SELECT guide_id, COUNT(*) AS c FROM guide_views GROUP BY guide_id ORDER BY c DESC LIMIT 10"),
        "popularSearches": all_rows("SELECT query, COUNT(*) AS c FROM search_history GROUP BY query ORDER BY c DESC LIMIT 10"),
        "calculatorUsage": all_rows("SELECT calculator, COUNT(*) AS c FROM calculator_usage GROUP BY calculator ORDER BY c DESC")})


@app.patch("/api/admin/users/<int:uid>/role")
@require_admin
def admin_set_role(uid):
    role = clean(body().get("role"), 20)
    if role not in ("user", "moderator", "admin"):
        return err("Role must be user, moderator or admin.")
    target = one("SELECT * FROM users WHERE id=?", (uid,))
    if not target:
        return err("User not found.", 404)
    if uid == g.user["id"] and role != "admin":
        return err("You cannot demote your own admin account.")
    run("UPDATE users SET role=? WHERE id=?", (role, uid))
    audit(g.user["id"], "set_role", uid, role)
    return jsonify({"ok": True, "role": role})


@app.post("/api/admin/users/<int:uid>/reset-code")
@require_admin
def admin_reset_code(uid):
    target = one("SELECT * FROM users WHERE id=?", (uid,))
    if not target:
        return err("User not found.", 404)
    code = str(secrets.randbelow(900000) + 100000)
    value = hashlib.sha256(code.encode()).hexdigest() + ":" + str(int(time.time() * 1000) + 3600 * 1000)
    if one("SELECT key FROM app_settings WHERE key=?", (f"reset:{uid}",)):
        run("UPDATE app_settings SET value=? WHERE key=?", (value, f"reset:{uid}"))
    else:
        insert("app_settings", {"key": f"reset:{uid}", "value": value})
    audit(g.user["id"], "password_reset_code", uid, "Code generated (1 hour)")
    return jsonify({"ok": True, "code": code, "expiresInMinutes": 60,
                    "note": "Share this code only after verifying the user identity through a known channel. It is shown once here and stored hashed."})


@app.get("/api/admin/guides")
@require_admin
def admin_guides():
    return jsonify({"seedGuides": [{"id": x["id"], "title": x["title"], "category": x["category"], "custom": False}
                                   for x in SEED_GUIDES],
                    "customGuides": all_rows("SELECT * FROM guides_custom ORDER BY id DESC")})


@app.post("/api/admin/guides")
@require_admin
def admin_guide_create():
    b = body()
    title, category, summary = clean(b.get("title"), 180), clean(b.get("category"), 40), clean(b.get("summary"), 600)
    steps = [clean(s, 600) for s in b["steps"] if clean(s, 600)][:20] if isinstance(b.get("steps"), list) else []
    if len(title) < 5 or not any(c["id"] == category for c in CATEGORIES) or len(summary) < 10 or not steps:
        return err("Add title, valid category, summary and at least one step.")
    slug = re.sub(r"[^a-z0-9-]+", "-", clean(b.get("slug"), 80).lower()).strip("-") or \
        re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    if any(x["id"] == slug for x in SEED_GUIDES):
        return err("A guide with this slug already exists.", 409)
    try:
        gid = insert("guides_custom", {"slug": slug, "category": category, "title": title, "summary": summary,
                                       "steps": json.dumps(steps), "dont": clean(b.get("dont"), 600),
                                       "report": clean(b.get("report"), 300), "status": "published",
                                       "created_at": now(), "updated_at": now()})
    except sqlite3.IntegrityError:
        return err("A guide with this slug already exists.", 409)
    audit(g.user["id"], "create_guide", None, slug)
    notify_fanout("New guide: " + title, summary, "guide", cap=500)
    return jsonify({"ok": True, "id": gid, "slug": slug}), 201


@app.patch("/api/admin/guides/<int:gid>")
@require_admin
def admin_guide_edit(gid):
    row = one("SELECT * FROM guides_custom WHERE id=?", (gid,))
    if not row:
        return err("Custom guide not found. Seed guides are edited in code.", 404)
    b = body()
    title = clean(b.get("title"), 180) or row["title"]
    summary = clean(b.get("summary"), 600) or row["summary"]
    status = b.get("status") if b.get("status") in ("published", "draft") else row["status"]
    run("UPDATE guides_custom SET title=?,summary=?,status=?,updated_at=? WHERE id=?",
        (title, summary, status, now(), gid))
    return jsonify({"ok": True})


@app.delete("/api/admin/guides/<int:gid>")
@require_admin
def admin_guide_delete(gid):
    row = one("SELECT * FROM guides_custom WHERE id=?", (gid,))
    if not row:
        return err("Custom guide not found.", 404)
    run("DELETE FROM guides_custom WHERE id=?", (gid,))
    audit(g.user["id"], "delete_guide", None, row["slug"])
    return jsonify({"ok": True})


@app.post("/api/admin/resources")
@require_admin
def admin_resource_create():
    b = body()
    name, text = clean(b.get("name"), 160), clean(b.get("body"), 20000)
    if len(name) < 3 or len(text) < 10:
        return err("Add resource name and content.")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] + "-" + format(int(time.time()), "x")
    rid = insert("resources_custom", {"slug": slug, "name": name,
                                      "description": clean(b.get("description"), 400),
                                      "body": text, "created_at": now()})
    return jsonify({"ok": True, "id": rid, "slug": slug}), 201


@app.post("/api/admin/announcements")
@require_admin
def admin_announcement_create():
    b = body()
    title, text = clean(b.get("title"), 180), clean(b.get("body"), 2000)
    kind = b.get("kind") if b.get("kind") in ("announcement", "cyber-alert", "govt-update", "update") else "announcement"
    publish_at = clean(b.get("publishAt"), 40) or now()
    if len(title) < 4 or len(text) < 5:
        return err("Add announcement title and message.")
    # B-10: publish_at must be ISO-8601; a malformed value would compare
    # lexicographically against now() and publish immediately or never.
    try:
        datetime.fromisoformat(publish_at.replace("Z", "+00:00"))
    except ValueError:
        return err("Publish time must be an ISO-8601 date-time.")
    aid = insert("announcements", {"title": title, "body": text, "kind": kind,
                                   "publish_at": publish_at, "created_at": now()})
    if publish_at <= now():
        notify_fanout(title, text, kind, cap=1000)
    audit(g.user["id"], "announcement", None, title)
    return jsonify({"ok": True, "id": aid}), 201


@app.delete("/api/admin/announcements/<int:aid>")
@require_admin
def admin_announcement_delete(aid):
    run("DELETE FROM announcements WHERE id=?", (aid,))
    return jsonify({"ok": True})


@app.get("/api/admin/ai")
@require_admin
def admin_ai():
    limit_row = one("SELECT value FROM app_settings WHERE key='ai_daily_limit'")
    fb = one("SELECT COUNT(*) AS c, SUM(helpful) AS helpful FROM ai_feedback")
    return jsonify({"configured": bool(os.environ.get("AI_API_KEY")),
                    "model": os.environ.get("AI_MODEL") or "gpt-4o-mini",
                    "baseUrlConfigured": bool(os.environ.get("AI_BASE_URL")),
                    "dailyLimitPerUser": int(limit_row["value"]) if limit_row else 50,
                    "feedback": {"total": int(fb["c"]), "helpful": int(fb["helpful"] or 0)},
                    "reportedAnswers": all_rows("SELECT * FROM content_reports WHERE target_type='ai_answer' ORDER BY id DESC LIMIT 50"),
                    "note": "API key is never shown. Set AI_API_KEY, AI_BASE_URL and AI_MODEL in environment variables."})


@app.patch("/api/admin/ai/limit")
@require_admin
def admin_ai_limit():
    try:
        limit = round(float(body().get("dailyLimit")))
    except (TypeError, ValueError):
        return err("Limit must be 1 to 1000.")
    if not (1 <= limit <= 1000):
        return err("Limit must be 1 to 1000.")
    if one("SELECT key FROM app_settings WHERE key='ai_daily_limit'"):
        run("UPDATE app_settings SET value=? WHERE key='ai_daily_limit'", (str(limit),))
    else:
        insert("app_settings", {"key": "ai_daily_limit", "value": str(limit)})
    return jsonify({"ok": True, "dailyLimitPerUser": limit})


MOD_TABLES = {"questions": "community_questions", "answers": "community_answers",
              "comments": "guide_comments", "stories": "success_stories"}


@app.get("/api/admin/moderation")
@require_mod
def admin_moderation():
    return jsonify({
        "questions": all_rows("SELECT * FROM community_questions ORDER BY id DESC LIMIT 50"),
        "answers": all_rows("SELECT * FROM community_answers ORDER BY id DESC LIMIT 50"),
        "comments": all_rows("SELECT * FROM guide_comments ORDER BY id DESC LIMIT 50"),
        "contentReports": all_rows("SELECT * FROM content_reports ORDER BY id DESC LIMIT 50"),
        "successStories": all_rows("SELECT * FROM success_stories ORDER BY id DESC LIMIT 50")})


@app.patch("/api/admin/moderation/<mtype>/<int:mid>")
@require_mod
def admin_moderation_update(mtype, mid):
    table = MOD_TABLES.get(mtype)
    if not table:
        return err("Unknown moderation type.", 404)
    status = clean(body().get("status"), 20)
    allowed = ("pending", "approved", "rejected") if mtype == "stories" else ("visible", "hidden")
    if status not in allowed:
        return err("Invalid status.")
    run(f"UPDATE {table} SET status=? WHERE id=?", (status, mid))
    audit(g.user["id"], "moderate_" + mtype, None, f"{mid}:{status}")
    return jsonify({"ok": True})


@app.delete("/api/admin/moderation/<mtype>/<int:mid>")
@require_mod
def admin_moderation_delete(mtype, mid):
    table = MOD_TABLES.get(mtype)
    if not table:
        return err("Unknown moderation type.", 404)
    run(f"DELETE FROM {table} WHERE id=?", (mid,))
    return jsonify({"ok": True})


@app.patch("/api/admin/content-reports/<int:rid>")
@require_mod
def admin_content_report_update(rid):
    status = clean(body().get("status"), 20)
    if status not in ("open", "resolved", "dismissed"):
        return err("Invalid status.")
    run("UPDATE content_reports SET status=? WHERE id=?", (status, rid))
    return jsonify({"ok": True})


@app.get("/api/admin/quiz")
@require_admin
def admin_quiz():
    rows = all_rows("SELECT * FROM quiz_questions ORDER BY id ASC")
    for r in rows:
        r["options"] = json.loads(r["options"])
    return jsonify({"questions": rows})


@app.post("/api/admin/quiz")
@require_admin
def admin_quiz_create():
    b = body()
    options = [clean(o, 200) for o in b["options"] if clean(o, 200)] if isinstance(b.get("options"), list) else []
    try:
        answer = int(b.get("answer"))
    except (TypeError, ValueError):
        answer = -1
    if len(clean(b.get("question"), 500)) < 8 or len(options) < 2 or not (0 <= answer < len(options)):
        return err("Add question, at least 2 options and a valid correct answer index.")
    qid = insert("quiz_questions", {"category": clean(b.get("category"), 40) or "gk",
                                    "difficulty": b.get("difficulty") if b.get("difficulty") in ("easy", "medium", "hard") else "easy",
                                    "question": clean(b.get("question"), 500), "options": json.dumps(options),
                                    "answer": answer, "explanation": clean(b.get("explanation"), 500),
                                    "active": 1, "created_at": now()})
    return jsonify({"ok": True, "id": qid}), 201


@app.delete("/api/admin/quiz/<int:qid>")
@require_admin
def admin_quiz_delete(qid):
    run("UPDATE quiz_questions SET active=0 WHERE id=?", (qid,))
    return jsonify({"ok": True})


@app.get("/api/admin/security")
@require_admin
def admin_security():
    failed = all_rows("""SELECT email_masked, COUNT(*) AS c FROM login_activity WHERE success=0
        GROUP BY email_masked HAVING COUNT(*)>=5 ORDER BY c DESC LIMIT 20""")
    return jsonify({"loginActivity": all_rows("SELECT * FROM login_activity ORDER BY id DESC LIMIT 100"),
                    "suspicious": [{"emailMasked": f["email_masked"], "failedAttempts": int(f["c"]),
                                    "alert": "Many failed logins. Review and block the account if it is fake or under attack."}
                                   for f in failed]})


@app.get("/api/admin/backup")
@require_admin
def admin_backup():
    tables = ["users", "feedback", "reports", "bookmarks", "notifications", "announcements",
              "guides_custom", "quiz_questions", "quiz_results", "community_questions",
              "community_answers", "audit_log"]
    dump = {"exportedAt": now(), "note": "Password hashes are excluded. Store this file privately."}
    for t in tables:
        rows = all_rows(f"SELECT * FROM {t}")
        if t == "users":
            rows = [{k: v for k, v in r.items() if k != "password_hash"} for r in rows]
        dump[t] = rows
    audit(g.user["id"], "backup_export")
    resp = Response(json.dumps(dump, indent=2), mimetype="application/json")
    resp.headers["Content-Disposition"] = 'attachment; filename="dukh-harta-backup.json"'
    return resp


@app.get("/robots.txt")
def robots():
    return Response("User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: /sitemap.xml\n",
                    mimetype="text/plain")


@app.get("/sitemap.xml")
def sitemap():
    urls = ["/", "/#guides", "/#centres", "/#ai", "/#quiz", "/#community"] + \
           ["/#guide-" + x["id"] for x in all_guides()]
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
           "\n".join(f"<url><loc>{u}</loc></url>" for u in urls) + "\n</urlset>\n")
    return Response(xml, mimetype="application/xml")


@app.get("/")
@app.get("/index.html")
def index():
    return send_from_directory(app.static_folder, "index.html")


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
