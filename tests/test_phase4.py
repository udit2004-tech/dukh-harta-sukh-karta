"""Phase 4 regression tests (B-01..B-06, B-07/B-08/B-10, F-02/F-06/F-08 wiring,
health DB probe, 413). Run: python -m unittest discover -s tests -v"""
import os
import sqlite3
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from test_app import Client, admin, fresh_user, login  # noqa: E402
import app as appmod  # noqa: E402

APP_JS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "static", "app.js")


def db_rows(sql, params=()):
    conn = sqlite3.connect(os.environ["DATABASE_PATH"])
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def db_one(sql, params=()):
    rows = db_rows(sql, params)
    return rows[0] if rows else None


def db_count(table, where, params):
    return db_one(f"SELECT COUNT(*) AS c FROM {table} WHERE {where}", params)["c"]


class TestPhase4Backend(unittest.TestCase):
    # ---- B-01: password-reset rate limiting + invalidation ----
    def _reset_code_for(self, email, uid):
        code = admin().post(f"/api/admin/users/{uid}/reset-code").get_json()["code"]
        self.assertTrue(code)
        return code

    def test_reset_rate_limited_after_5_attempts(self):
        _cl, email, uid = fresh_user()
        self._reset_code_for(email, uid)
        guest = Client()
        for _ in range(5):
            r = guest.post("/api/auth/reset", {"email": email, "code": "000000",
                                               "newPassword": "NewPassw0rd1"})
            self.assertEqual(r.status_code, 400)
        r = guest.post("/api/auth/reset", {"email": email, "code": "000000",
                                           "newPassword": "NewPassw0rd1"})
        self.assertEqual(r.status_code, 429)

    def test_reset_code_invalidated_after_5_wrong_guesses(self):
        _cl, email, uid = fresh_user()
        code = self._reset_code_for(email, uid)
        guest = Client()
        headers = guest._headers()
        # Wrong guesses from one IP (rate limit is per email+IP, so the
        # final correct-code check uses a third IP to isolate invalidation
        # from the rate limiter).
        for _ in range(5):
            r = guest.c.post("/api/auth/reset",
                             json={"email": email, "code": "000000",
                                   "newPassword": "NewPassw0rd1"},
                             headers=headers, environ_base={"REMOTE_ADDR": "127.0.0.2"})
            self.assertEqual(r.status_code, 400)
        self.assertIsNone(db_one("SELECT value FROM app_settings WHERE key=?",
                                 (f"reset:{uid}",)))
        r = guest.c.post("/api/auth/reset",
                         json={"email": email, "code": code,
                               "newPassword": "NewPassw0rd1"},
                         headers=headers, environ_base={"REMOTE_ADDR": "127.0.0.3"})
        self.assertEqual(r.status_code, 400)

    def test_reset_success_still_works(self):
        _cl, email, uid = fresh_user()
        code = self._reset_code_for(email, uid)
        r = Client().post("/api/auth/reset", {"email": email, "code": code,
                                              "newPassword": "NewPassw0rd9"})
        self.assertEqual(r.status_code, 200)
        login(email, "NewPassw0rd9")

    # ---- B-02: partial profile PATCH preserves stored fields ----
    def test_profile_partial_patch_preserves_fields(self):
        cl, _email, uid = fresh_user()
        r = cl.patch("/api/me/profile", {"name": "Keep Me", "phone": "+919999999998",
                                         "bio": "my bio", "privacyPublicName": False,
                                         "avatarColor": "green", "language": "hi"})
        self.assertEqual(r.status_code, 200)
        me = cl.get("/api/me").get_json()["user"]
        self.assertEqual(me["phone"], "+919999999998")
        self.assertEqual(me["bio"], "my bio")
        self.assertIs(me["privacyPublicName"], False)
        r = cl.patch("/api/me/profile", {"name": "New Name Only"})
        self.assertEqual(r.status_code, 200)
        me = cl.get("/api/me").get_json()["user"]
        self.assertEqual(me["name"], "New Name Only")
        self.assertEqual(me["phone"], "+919999999998")
        self.assertEqual(me["bio"], "my bio")
        self.assertIs(me["privacyPublicName"], False)

    # ---- B-03: session rotation + invalidation on password change ----
    def test_csrf_rotated_on_login_and_register(self):
        _other, email, _uid = fresh_user()
        cl = Client()
        before = cl.c.get("/api/csrf").get_json()["csrfToken"]
        r = cl.post("/api/auth/login", {"email": email, "password": "Passw0rd1"})
        self.assertEqual(r.status_code, 200)
        after = cl.c.get("/api/csrf").get_json()["csrfToken"]
        self.assertNotEqual(before, after)
        # The pre-login token is now rejected on the same session.
        r = cl.c.post("/api/feedback", json={"category": "General", "rating": 5,
                                             "message": "hello world"},
                      headers={"x-csrf-token": before})
        self.assertEqual(r.status_code, 403)
        # A fresh register also rotates the token.
        cl2 = Client()
        tok_before = cl2.c.get("/api/csrf").get_json()["csrfToken"]
        r = cl2.post("/api/auth/register", {"name": "Rot Test",
                                            "email": "rot-phase4@example.com",
                                            "password": "Passw0rd1"})
        self.assertEqual(r.status_code, 201)
        tok_after = cl2.c.get("/api/csrf").get_json()["csrfToken"]
        self.assertNotEqual(tok_before, tok_after)

    def test_password_change_invalidates_other_session(self):
        cl1, email, uid = fresh_user()
        cl2 = login(email, "Passw0rd1")
        r = cl1.post("/api/me/change-password", {"currentPassword": "Passw0rd1",
                                                 "newPassword": "NewPassw0rd2"})
        self.assertEqual(r.status_code, 200)
        # Other session is dead; the session that changed the password lives.
        self.assertIsNone(cl2.get("/api/me").get_json()["user"])
        self.assertIsNotNone(cl1.get("/api/me").get_json()["user"])
        self.assertIsNotNone(db_one(
            "SELECT * FROM audit_log WHERE action='password_changed' AND target_user_id=?",
            (uid,)))
        self.assertIsNotNone(db_one(
            "SELECT * FROM activity WHERE action='password_changed' AND user_id=?",
            (uid,)))
        login(email, "NewPassw0rd2")

    # ---- B-04: notification prefs honoured ----
    def test_announcement_prefs_honoured(self):
        cl_off, _e, _u = fresh_user()
        cl_off.patch("/api/notifications/prefs", {"announcements": False, "alerts": True,
                                                  "emailOptIn": False})
        cl_on, _e2, _u2 = fresh_user()
        adm = admin()
        r = adm.post("/api/admin/announcements",
                     {"title": "Phase4 pref test", "body": "hello", "kind": "announcement",
                      "publishAt": ""})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(cl_off.get("/api/notifications").get_json()["notifications"], [])
        titles = [n["title"] for n in cl_on.get("/api/notifications").get_json()["notifications"]]
        self.assertIn("Phase4 pref test", titles)

    def test_guide_alert_prefs_honoured(self):
        cl_off, _e, _u = fresh_user()
        cl_off.patch("/api/notifications/prefs", {"announcements": True, "alerts": False,
                                                  "emailOptIn": False})
        cl_on, _e2, _u2 = fresh_user()
        adm = admin()
        r = adm.post("/api/admin/guides",
                     {"title": "Phase4 Pref Guide", "category": "tech",
                      "summary": "A test guide summary for prefs.", "steps": ["Step one"],
                      "dont": "", "report": ""})
        self.assertEqual(r.status_code, 201)
        gid = r.get_json()["id"]
        self.assertEqual(cl_off.get("/api/notifications").get_json()["notifications"], [])
        titles = [n["title"] for n in cl_on.get("/api/notifications").get_json()["notifications"]]
        self.assertIn("New guide: Phase4 Pref Guide", titles)
        self.assertEqual(adm.delete(f"/api/admin/guides/{gid}").status_code, 200)

    # ---- B-05: account deletion removes every personal row ----
    def test_delete_user_removes_all_personal_rows(self):
        cl, email, uid = fresh_user()
        login(email, "Passw0rd1")  # creates a login_activity row
        self.assertEqual(cl.post("/api/guides/upi-fraud/view").status_code, 200)
        self.assertEqual(cl.post("/api/tools/calc/emi",
                                 {"principal": 100000, "annualRate": 12,
                                  "months": 24}).status_code, 200)
        self.assertEqual(cl.post("/api/ai/feedback",
                                 {"messageId": None, "helpful": True}).status_code, 201)
        self.assertEqual(cl.post("/api/action-plans", {"guideId": "upi-fraud"}).status_code, 201)
        self.assertEqual(cl.post("/api/ai/chat",
                                 {"message": "How do I apply for a PAN card?",
                                  "language": "en"}).status_code, 200)
        self.assertEqual(cl.get("/api/search?q=upi").status_code, 200)
        plan = db_one("SELECT id FROM action_plans WHERE user_id=?", (uid,))
        self.assertIsNotNone(plan)
        for table in ("ai_feedback", "login_activity", "guide_views", "calculator_usage",
                      "ai_messages", "search_history"):
            self.assertGreater(db_count(table, "user_id=?", (uid,)), 0, table)
        self.assertGreater(db_count("action_plan_steps", "plan_id=?", (plan["id"],)), 0)
        self.assertEqual(cl.delete("/api/me").status_code, 200)
        for table in ("feedback", "reports", "bookmarks", "search_history", "activity",
                      "notifications", "ai_messages", "ai_conversations", "quiz_results",
                      "guide_comments", "guide_reviews", "community_answers",
                      "community_questions", "content_reports", "downloads",
                      "success_stories", "action_plans", "ai_feedback", "login_activity",
                      "guide_views", "calculator_usage"):
            self.assertEqual(db_count(table, "user_id=?", (uid,)), 0, table)
        self.assertEqual(db_count("notification_prefs", "user_id=?", (uid,)), 0)
        self.assertEqual(db_count("action_plan_steps", "plan_id=?", (plan["id"],)), 0)
        self.assertIsNone(db_one("SELECT * FROM users WHERE id=?", (uid,)))

    # ---- B-06: /api/search/popular requires auth ----
    def test_search_popular_requires_auth(self):
        self.assertEqual(Client().get("/api/search/popular").status_code, 401)
        cl, _e, _u = fresh_user()
        r = cl.get("/api/search/popular")
        self.assertEqual(r.status_code, 200)
        self.assertIn("popular", r.get_json())

    # ---- B-07: public writes rate-limited; gid validated ----
    def test_guide_view_and_comments_require_existing_guide(self):
        cl, _e, _u = fresh_user()
        self.assertEqual(cl.post("/api/guides/nope/view").status_code, 404)
        self.assertEqual(cl.post("/api/guides/upi-fraud/view").status_code, 200)
        self.assertEqual(cl.post("/api/guides/nope/comments", {"body": "hi"}).status_code, 404)
        self.assertEqual(cl.post("/api/guides/nope/review", {"rating": 5}).status_code, 404)

    def test_ai_feedback_rate_limited(self):
        guest = Client()
        headers = guest._headers()
        for _ in range(30):
            r = guest.c.post("/api/ai/feedback", json={"helpful": True}, headers=headers,
                             environ_base={"REMOTE_ADDR": "127.0.0.99"})
            self.assertEqual(r.status_code, 201)
        r = guest.c.post("/api/ai/feedback", json={"helpful": True}, headers=headers,
                         environ_base={"REMOTE_ADDR": "127.0.0.99"})
        self.assertEqual(r.status_code, 429)

    def test_scam_check_and_letter_rate_limited(self):
        guest = Client()
        headers = guest._headers()
        for _ in range(60):
            r = guest.c.post("/api/tools/scam-check", json={"message": "test"},
                             headers=headers, environ_base={"REMOTE_ADDR": "127.0.0.98"})
            self.assertEqual(r.status_code, 200)
        r = guest.c.post("/api/tools/scam-check", json={"message": "test"},
                         headers=headers, environ_base={"REMOTE_ADDR": "127.0.0.98"})
        self.assertEqual(r.status_code, 429)
        for _ in range(30):
            r = guest.c.post("/api/tools/generate-letter",
                             json={"kind": "general", "subject": "s"},
                             headers=headers, environ_base={"REMOTE_ADDR": "127.0.0.97"})
            self.assertEqual(r.status_code, 200)
        r = guest.c.post("/api/tools/generate-letter", json={"kind": "general", "subject": "s"},
                         headers=headers, environ_base={"REMOTE_ADDR": "127.0.0.97"})
        self.assertEqual(r.status_code, 429)

    # ---- B-08: action-plan creation is atomic ----
    def test_action_plan_create_is_atomic(self):
        cl, _e, uid = fresh_user()

        class FailingConn:
            """Fails the first action_plan_steps insert, like a mid-loop error."""

            def __init__(self, conn):
                self._c = conn

            def execute(self, sql, params=()):
                if "INSERT INTO action_plan_steps" in sql:
                    raise sqlite3.Error("simulated mid-loop failure")
                return self._c.execute(sql, params)

            def commit(self):
                return self._c.commit()

            def rollback(self):
                return self._c.rollback()

            def __getattr__(self, name):
                return getattr(self._c, name)

        conn = sqlite3.connect(os.environ["DATABASE_PATH"])
        conn.row_factory = sqlite3.Row
        try:
            # TESTING=True makes Flask re-raise view exceptions instead of
            # rendering the 500 handler; either outcome proves the failure.
            try:
                with mock.patch.object(appmod, "db_conn", return_value=FailingConn(conn)):
                    r = cl.post("/api/action-plans", {"guideId": "upi-fraud"})
                status = r.status_code
            except sqlite3.Error:
                status = 500
            self.assertEqual(status, 500)
        finally:
            conn.close()
        self.assertEqual(db_count("action_plans", "user_id=? AND guide_id=?",
                                  (uid, "upi-fraud")), 0)

    # ---- B-10: health DB probe, 413, publish_at, quiz shuffle/limit ----
    def test_health_db_probe_ok_and_fail(self):
        r = Client().get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json(), {"status": "ok", "db": "ok"})
        with mock.patch.object(appmod, "db_conn", side_effect=sqlite3.Error("boom")):
            r = Client().get("/api/health")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.get_json(), {"status": "degraded", "db": "fail"})

    def test_oversize_body_returns_json_413(self):
        r = Client().post("/api/tools/scam-check", {"message": "x" * (200 * 1024)})
        self.assertEqual(r.status_code, 413)
        self.assertIn("error", r.get_json())

    def test_announcement_publish_at_validated(self):
        adm = admin()
        r = adm.post("/api/admin/announcements",
                     {"title": "Bad date", "body": "hello", "kind": "announcement",
                      "publishAt": "not-a-date"})
        self.assertEqual(r.status_code, 400)
        r = adm.post("/api/admin/announcements",
                     {"title": "Phase4 future", "body": "hello", "kind": "announcement",
                      "publishAt": "2028-01-01T00:00:00Z"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(adm.delete(f"/api/admin/announcements/{r.get_json()['id']}").status_code, 200)

    def test_quiz_questions_shuffled_with_limit(self):
        a = Client().get("/api/quiz/questions?limit=35").get_json()["questions"]
        b = Client().get("/api/quiz/questions?limit=35").get_json()["questions"]
        self.assertEqual(len(a), 35)
        self.assertEqual({q["id"] for q in a}, {q["id"] for q in b})
        self.assertNotEqual([q["id"] for q in a], [q["id"] for q in b])
        self.assertEqual(len(Client().get("/api/quiz/questions?limit=3").get_json()["questions"]), 3)
        self.assertEqual(len(Client().get("/api/quiz/questions").get_json()["questions"]), 20)

    # ---- F-06: AI mode badge data (API mode persisted per message) ----
    def test_ai_mode_returned_and_persisted(self):
        cl, _e, _u = fresh_user()
        d = cl.post("/api/ai/chat", {"message": "How do I apply for a PAN card?",
                                     "language": "en"}).get_json()
        self.assertEqual(d["mode"], "guide-based")
        conv = cl.get(f"/api/ai/conversations/{d['conversationId']}").get_json()
        modes = [m.get("mode") for m in conv["messages"] if m["role"] == "assistant"]
        self.assertEqual(modes, ["guide-based"])

    # ---- F-12: guide trust metadata in the API payload ----
    def test_guide_trust_metadata_present(self):
        g = Client().get("/api/guides/upi-fraud").get_json()["guide"]
        self.assertEqual(g["lastReviewed"], "2027-01-01")
        self.assertTrue(g["disclaimer"])
        h = Client().get("/api/helplines").get_json()["helplines"]
        self.assertTrue(all(x.get("lastVerified") == "2027-01-01" for x in h))


class TestPhase4FrontendWiring(unittest.TestCase):
    def setUp(self):
        with open(APP_JS, encoding="utf-8") as fh:
            self.js = fh.read()

    def test_ai_listen_uses_guide_suniye_helpers(self):
        # F-02: no direct speechSynthesis.speak outside the Guide Suniye
        # chunk speaker; the AI Listen button goes through aiSpeakAnswer.
        self.assertEqual(self.js.count("speechSynthesis.speak"), 1)
        self.assertIn("aiSpeakAnswer", self.js)
        self.assertIn("startGuideSpeech({id:'ai-answer'", self.js)
        self.assertIn("Reading the first 1,200 characters of this answer.", self.js)
        self.assertNotIn("new SpeechSynthesisUtterance(b.closest", self.js)

    def test_ai_mode_badge_rendered(self):
        # F-06: per-answer badge from the API mode, in the message HTML.
        self.assertIn("aiModeBadge", self.js)
        self.assertIn("🤖 Live AI model", self.js)
        self.assertIn("📖 Guide-based answer", self.js)
        self.assertIn("mode:d.mode", self.js)
        self.assertIn("mode:m.mode", self.js)

    def test_quiz_timer_cleared_on_nav_and_submit_guarded(self):
        # F-08: nav() clears the timer; submitQuiz guards a missing result box.
        self.assertIn("if(quizState&&quizState.timer){clearInterval(quizState.timer);quizState.timer=null;}",
                      self.js)
        self.assertIn("const resEl=$('#quizResult');if(!resEl)return;", self.js)

    def test_centre_deep_links_and_debounce(self):
        # F-01/F-10: cards carry a tab target; search inputs are debounced.
        self.assertIn("data-centre-target", self.js)
        self.assertIn("pendingCentreTab", self.js)
        self.assertIn("debounce(", self.js)
        self.assertIn("function debounce(fn,ms)", self.js)

    def test_accessibility_wiring(self):
        # F-04/F-09: tab semantics, aria labels on search inputs.
        self.assertIn('role="tab"', self.js)
        self.assertIn('aria-selected', self.js)
        self.assertIn('aria-label="Search guides"', self.js)
        self.assertIn('aria-label="Search a problem"', self.js)
        self.assertIn('aria-label="Paste the suspicious message here"', self.js)


if __name__ == "__main__":
    unittest.main()
