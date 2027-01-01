"""P0 regression tests (DH-01 demo seeding, DH-02 secret/HSTS), 2027-01-01.

Production behaviour is verified in subprocesses so import-time config is
exercised exactly as on a real host. All databases are temporary.
"""
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRONG_SECRET = "test-only-strong-secret-value-0123456789abcdef"


def run_app_snippet(snippet, env_extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ("APP_ENV", "FLASK_ENV", "VERCEL", "DEMO_SEED",
                        "SECRET_KEY", "SESSION_SECRET", "ADMIN_EMAIL",
                        "ADMIN_PASSWORD", "DATABASE_PATH", "AI_API_KEY")}
    env.update(env_extra)
    return subprocess.run([sys.executable, "-c", snippet], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=60)


SEED_SNIPPET = """
import json, os, sqlite3
import app as m
with m.app.app_context():
    m.init_db()
conn = sqlite3.connect(os.environ["DATABASE_PATH"])
rows = conn.execute("SELECT email, role, status FROM users ORDER BY email").fetchall()
print(json.dumps(rows))
"""

DEMO_ENV = {
    "DEMO_SEED": "1",
    "DEMO_ADMIN_EMAIL": "demo-admin@example.local",
    "DEMO_ADMIN_PASSWORD": "ChosenByOperator1",
    "DEMO_USER_EMAIL": "demo-user@example.local",
    "DEMO_USER_PASSWORD": "ChosenByOperator2",
}


class TestDemoSeeding(unittest.TestCase):
    def seed_rows(self, env_extra):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"DATABASE_PATH": os.path.join(tmp, "t.db")}
            env.update(env_extra)
            r = run_app_snippet(SEED_SNIPPET, env)
            self.assertEqual(r.returncode, 0, r.stderr)
            import json
            return json.loads(r.stdout.strip().splitlines()[-1])

    def test_production_never_seeds_demo_even_with_flag(self):
        rows = self.seed_rows({**DEMO_ENV, "APP_ENV": "production",
                               "SECRET_KEY": STRONG_SECRET})
        self.assertEqual(rows, [])

    def test_default_local_seeds_no_demo(self):
        self.assertEqual(self.seed_rows({}), [])

    def test_local_opt_in_seeds_demo_with_operator_passwords(self):
        rows = self.seed_rows(DEMO_ENV)
        self.assertEqual(rows, [["demo-admin@example.local", "admin", "active"],
                                ["demo-user@example.local", "user", "active"]])

    def test_real_admin_only_from_env_pair(self):
        rows = self.seed_rows({"APP_ENV": "production", "SECRET_KEY": STRONG_SECRET,
                               "ADMIN_EMAIL": "owner@example.com",
                               "ADMIN_PASSWORD": "LongOwnerPassword1"})
        self.assertEqual(rows, [["owner@example.com", "admin", "active"]])
        rows = self.seed_rows({"ADMIN_EMAIL": "owner@example.com"})
        self.assertEqual(rows, [])


class TestSecretFailClosed(unittest.TestCase):
    def test_production_missing_secret_refuses_start(self):
        r = run_app_snippet("import app", {"APP_ENV": "production"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("SECRET_KEY", r.stderr)

    def test_production_known_dev_secret_refuses_start(self):
        r = run_app_snippet("import app", {"APP_ENV": "production",
                                           "SECRET_KEY": "dev-only-change-me"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("SECRET_KEY", r.stderr)

    def test_production_short_secret_refuses_start(self):
        r = run_app_snippet("import app", {"APP_ENV": "production",
                                           "SECRET_KEY": "short"})
        self.assertNotEqual(r.returncode, 0)

    def test_production_strong_secret_starts_secure_cookie_and_hsts(self):
        snippet = """
import app as m
print("secure_cookie", m.app.config["SESSION_COOKIE_SECURE"])
c = m.app.test_client()
r = c.get("/api/health", base_url="https://example.test")
print("hsts", r.headers.get("Strict-Transport-Security"))
r2 = c.get("/api/csrf", base_url="https://example.test")
print("set_cookie", r2.headers.get("Set-Cookie", ""))
"""
        with tempfile.TemporaryDirectory() as tmp:
            r = run_app_snippet(snippet, {"APP_ENV": "production",
                                          "SECRET_KEY": STRONG_SECRET,
                                          "DATABASE_PATH": os.path.join(tmp, "t.db")})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("secure_cookie True", r.stdout)
        self.assertIn("hsts max-age=31536000", r.stdout)
        self.assertIn("Secure", r.stdout)


class TestNoHardcodedDemoCredentials(unittest.TestCase):
    def test_static_and_docs_have_no_demo_buttons_or_credentials(self):
        targets = ["static/index.html", "static/app.js", "README.md",
                   "FEATURES.md", "DEPLOY_PYTHONANYWHERE.md", "app.py"]
        banned = ["demoAdmin", "demoUser", "Demo Admin</button>",
                  "admin@dukhharta.local", "user@demo.local"]
        for rel in targets:
            with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
                text = fh.read()
            for needle in banned:
                self.assertNotIn(needle, text, f"{needle} found in {rel}")
            # No password-looking literal assigned for a demo/default account.
            self.assertIsNone(
                re.search(r"(?i)(demo|default)[^\n]{0,40}password\s*[:=]\s*['\"][^'\"]+['\"]", text),
                f"hardcoded demo/default password literal in {rel}")


class TestDisableDemoScript(unittest.TestCase):
    def make_db(self, tmp):
        path = os.path.join(tmp, "app.db")
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT, "
                     "role TEXT, status TEXT, password_hash TEXT, session_version INTEGER)")
        conn.executemany("INSERT INTO users VALUES(?,?,?,?,?,?)", [
            (1, "admin@dukhharta.local", "admin", "active", "oldhash1", 0),
            (2, "user@demo.local", "user", "active", "oldhash2", 0),
            (3, "owner@example.com", "admin", "active", "realhash", 0),
        ])
        conn.commit(); conn.close()
        return path

    def run_script(self, path, *extra):
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "scripts", "disable_demo_accounts.py"),
             path, *extra], capture_output=True, text=True, timeout=60)

    def test_dry_run_changes_nothing_then_disable_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_db(tmp)
            r = self.run_script(path, "--dry-run")
            self.assertEqual(r.returncode, 0, r.stderr)
            conn = sqlite3.connect(path)
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) FROM users WHERE status='active'").fetchone()[0], 3)
            r = self.run_script(path)
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = conn.execute(
                "SELECT email, status, password_hash, session_version FROM users ORDER BY id").fetchall()
            conn.close()
            self.assertEqual(rows[0][1:], ("blocked", "disabled-no-login", 1))
            self.assertEqual(rows[1][1:], ("blocked", "disabled-no-login", 1))
            self.assertEqual(rows[2], ("owner@example.com", "active", "realhash", 0))


if __name__ == "__main__":
    unittest.main()
