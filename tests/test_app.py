"""Parity tests for the Python (Flask) edition. Run: python -m unittest discover -s tests -v"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.mkdtemp(prefix="dhsk-py-test-")
os.environ["DATABASE_PATH"] = os.path.join(_tmp, "test.db")
os.environ.pop("AI_API_KEY", None)
os.environ.pop("APP_ENV", None)
os.environ.pop("FLASK_ENV", None)
os.environ.pop("VERCEL", None)
# Local test fixtures only: explicit demo opt-in with test-chosen passwords.
os.environ["DEMO_SEED"] = "1"
os.environ["DEMO_ADMIN_EMAIL"] = "test-admin@example.test"
os.environ["DEMO_ADMIN_PASSWORD"] = "Admin@123"
os.environ["DEMO_USER_EMAIL"] = "test-user@example.test"
os.environ["DEMO_USER_PASSWORD"] = "User@123"

import app as appmod  # noqa: E402

appmod.app.config["TESTING"] = True


_client_ip = [0]


class Client:
    def __init__(self):
        self.c = appmod.app.test_client()
        self.csrf = None
        # Distinct fake IP per client: per-IP rate limits (register 20/15min,
        # login 30/15min) are per test client, so the whole suite sharing
        # 127.0.0.1 cannot trip them. Tests that assert a rate limit use an
        # explicit REMOTE_ADDR of their own instead.
        _client_ip[0] += 1
        self.ip = f"127.0.1.{_client_ip[0] % 250 + 1}"

    def _env(self):
        return {"REMOTE_ADDR": self.ip}

    def _headers(self):
        if not self.csrf:
            self.csrf = self.c.get("/api/csrf", environ_base=self._env()).get_json()["csrfToken"]
        return {"x-csrf-token": self.csrf}

    def _with_csrf_retry(self, method, url, data=None):
        # Login/register rotate the CSRF token (B-03 session fixation
        # defence), so a token fetched before login is stale afterwards.
        # Refresh once and retry on a security-token 403.
        r = getattr(self.c, method)(url, json=data or {},
                                    headers=self._headers(), environ_base=self._env())
        if r.status_code == 403 and "Security token" in r.get_data(as_text=True):
            self.csrf = None
            r = getattr(self.c, method)(url, json=data or {},
                                        headers=self._headers(), environ_base=self._env())
        return r

    def get(self, url):
        return self.c.get(url, environ_base=self._env())

    def post(self, url, data=None):
        return self._with_csrf_retry("post", url, data)

    def patch(self, url, data=None):
        return self._with_csrf_retry("patch", url, data)

    def delete(self, url):
        return self._with_csrf_retry("delete", url)


def login(email, password):
    cl = Client()
    r = cl.post("/api/auth/login", {"email": email, "password": password})
    assert r.status_code == 200, (email, r.status_code, r.get_data(as_text=True))
    return cl


def admin():
    return login("test-admin@example.test", "Admin@123")


_counter = [0]


def fresh_user():
    _counter[0] += 1
    email = f"user{_counter[0]}@example.com"
    cl = Client()
    r = cl.post("/api/auth/register", {"name": "Test Person", "email": email,
                                       "phone": "+919999999999", "password": "Passw0rd1"})
    assert r.status_code == 201, r.get_data(as_text=True)
    return cl, email, r.get_json()["user"]["id"]


class TestPublic(unittest.TestCase):
    def test_health(self):
        r = Client().get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json(), {"status": "ok", "db": "ok"})
        self.assertEqual(Client().get("/health/").get_json(), {"status": "ok", "db": "ok"})

    def test_login_page_first(self):
        html = Client().get("/").get_data(as_text=True)
        self.assertIn("login", html.lower())
        self.assertIn("Dukh Harta", html)

    def test_site_and_categories(self):
        self.assertIn("Dukh Harta", Client().get("/api/site").get_json()["name"])
        self.assertEqual(len(Client().get("/api/categories").get_json()["categories"]), 10)

    def test_guides_38(self):
        d = Client().get("/api/guides").get_json()
        self.assertEqual(d["total"], 38)
        self.assertEqual(len(d["guides"]), 38)

    def test_guide_detail_and_404(self):
        self.assertEqual(Client().get("/api/guides/upi-fraud").status_code, 200)
        self.assertEqual(Client().get("/api/guides/nope").status_code, 404)

    def test_helplines(self):
        h = Client().get("/api/helplines").get_json()["helplines"]
        self.assertEqual(len(h), 10)
        self.assertIn("112", [x["number"] for x in h])

    def test_templates_14_and_download(self):
        t = Client().get("/api/templates").get_json()["templates"]
        self.assertGreaterEqual(len(t), 14)
        r = Client().get("/api/templates/resume/download")
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r.headers.get("Content-Disposition", ""))

    def test_centres_government(self):
        d = Client().get("/api/centres/government").get_json()
        self.assertEqual(len(d["services"]), 14)
        self.assertIn("not affiliated", d["disclaimer"])
        for s in d["services"]:
            self.assertTrue(s.get("official", "").startswith("http"), s)

    def test_centres_no_quiz_answers(self):
        d = Client().get("/api/centres").get_json()
        self.assertNotIn("quizQuestions", d)
        self.assertEqual(len(d["education"]), 18)

    def test_search_and_typo(self):
        d = Client().get("/api/search?q=upi").get_json()
        self.assertTrue(d["guides"])
        d2 = Client().get("/api/search?q=upifraud").get_json()
        self.assertIn("guides", d2)

    def test_scam_checker_high_risk(self):
        d = Client().post("/api/tools/scam-check",
                          {"message": "Share OTP and PIN now, your KYC is blocked, click http://bit.ly/x and pay Rs 999 urgent"}).get_json()
        self.assertEqual(d["verdict"], "HIGH RISK")
        self.assertGreaterEqual(d["score"], 3)

    def test_pwa_seo_files(self):
        for path in ("/manifest.webmanifest", "/sw.js", "/logo.svg", "/sitemap.xml", "/robots.txt"):
            self.assertEqual(Client().get(path).status_code, 200, path)
        self.assertIn("Disallow: /api/", Client().get("/robots.txt").get_data(as_text=True))

    def test_csrf_required(self):
        raw = appmod.app.test_client()
        r = raw.post("/api/auth/login", json={"email": "a@b.com", "password": "x"})
        self.assertEqual(r.status_code, 403)


class TestCalculators(unittest.TestCase):
    def calc(self, name, data):
        r = Client().post(f"/api/tools/calc/{name}", data)
        self.assertEqual(r.status_code, 200, (name, r.get_data(as_text=True)))
        return r.get_json()["result"]

    def test_emi_known(self):
        r = self.calc("emi", {"principal": 100000, "annualRate": 12, "months": 24})
        self.assertEqual(r["emi"], 4707)
        self.assertEqual(r["totalInterest"], 12976)

    def test_budget_known(self):
        r = self.calc("budget", {"income": 20000})
        self.assertEqual((r["needs"], r["wants"], r["savings"]), (10000, 6000, 4000))

    def test_all_calculators(self):
        cases = {
            "simple-interest": ({"principal": 10000, "annualRate": 10, "years": 2}, "interest", 2000),
            "compound-interest": ({"principal": 10000, "annualRate": 10, "years": 2}, "total", 12100),
            "savings": ({"monthly": 1000, "annualRate": 0, "years": 1}, "total", 12000),
            "monthly-budget": ({"income": 30000, "rent": 8000, "food": 6000}, "remaining", 16000),
            "loan-comparison": ({"principal": 100000, "rateA": 10, "rateB": 12, "months": 24}, "cheaper", "A"),
            "debt-repayment": ({"balance": 12000, "annualRate": 0, "monthlyPayment": 1000}, "months", 12),
            "fd": ({"principal": 10000, "annualRate": 0, "years": 1}, "maturity", 10000),
            "rd": ({"monthly": 500, "annualRate": 0, "years": 1}, "total", 6000),
            "inflation": ({"amount": 1000, "inflationRate": 0, "years": 5}, "futureCost", 1000),
            "goal-savings": ({"goal": 12000, "annualRate": 0, "years": 1}, "monthlySaving", 1000),
        }
        for name, (data, key, expected) in cases.items():
            self.assertEqual(self.calc(name, data)[key], expected, name)
        names = Client().get("/api/tools/calculators").get_json()["calculators"]
        self.assertGreaterEqual(len(names), 11)

    def test_calculator_invalid(self):
        self.assertEqual(Client().post("/api/tools/calc/emi", {"principal": -1}).status_code, 400)
        self.assertEqual(Client().post("/api/tools/calc/nope", {}).status_code, 404)


class TestAuth(unittest.TestCase):
    def test_register_login_me(self):
        cl, email, _ = fresh_user()
        me = cl.get("/api/me").get_json()["user"]
        self.assertEqual(me["email"], email)

    def test_duplicate_email_blocked(self):
        cl = Client()
        r = cl.post("/api/auth/register", {"name": "Dup User", "email": "test-user@example.test", "password": "Passw0rd1"})
        self.assertEqual(r.status_code, 409)

    def test_weak_password_rejected(self):
        r = Client().post("/api/auth/register", {"name": "Weak User", "email": "weak@example.com", "password": "abc"})
        self.assertEqual(r.status_code, 400)

    def test_wrong_password(self):
        r = Client().post("/api/auth/login", {"email": "test-user@example.test", "password": "Wrong123"})
        self.assertEqual(r.status_code, 401)

    def test_guest_admin_401_user_403(self):
        self.assertEqual(Client().get("/api/admin/stats").status_code, 401)
        self.assertEqual(login("test-user@example.test", "User@123").get("/api/admin/stats").status_code, 403)
        self.assertEqual(Client().get("/api/dashboard").status_code, 401)

    def test_admin_login_stats(self):
        d = admin().get("/api/admin/stats").get_json()["stats"]
        self.assertEqual(d["guides"], 38)
        self.assertEqual(d["areas"], 10)
        self.assertGreaterEqual(d["templates"], 14)

    def test_change_password_and_delete(self):
        cl, email, _ = fresh_user()
        self.assertEqual(cl.post("/api/me/change-password",
                                 {"currentPassword": "Passw0rd1", "newPassword": "NewPass123"}).status_code, 200)
        self.assertEqual(cl.delete("/api/me").status_code, 200)
        self.assertEqual(Client().post("/api/auth/login",
                                       {"email": email, "password": "NewPass123"}).status_code, 401)


class TestFeedbackReportsAdmin(unittest.TestCase):
    def test_feedback_flow(self):
        cl, _, _ = fresh_user()
        r = cl.post("/api/feedback", {"category": "general", "rating": 5, "message": "Very helpful site"})
        self.assertEqual(r.status_code, 201)
        fid = r.get_json()["feedback"]["id"]
        self.assertEqual(cl.patch(f"/api/feedback/{fid}",
                                  {"category": "general", "rating": 4, "message": "Updated feedback text"}).status_code, 200)
        self.assertTrue(cl.get("/api/feedback/mine").get_json()["feedback"])
        adm = admin()
        self.assertTrue(any(f["id"] == fid for f in adm.get("/api/admin/feedback").get_json()["feedback"]))
        self.assertEqual(adm.patch(f"/api/admin/feedback/{fid}", {"status": "reviewed"}).status_code, 200)
        self.assertEqual(cl.delete(f"/api/feedback/{fid}").status_code, 400)  # no longer new

    def test_report_flow_admin_reply(self):
        cl, _, _ = fresh_user()
        r = cl.post("/api/reports", {"type": "fraud", "title": "Fake job offer",
                                     "description": "Someone asked money for a job offer"})
        self.assertEqual(r.status_code, 201)
        rid = r.get_json()["report"]["id"]
        adm = admin()
        self.assertEqual(adm.patch(f"/api/admin/reports/{rid}",
                                   {"status": "resolved", "adminReply": "Reported. Stay safe."}).status_code, 200)
        mine = cl.get("/api/reports/mine").get_json()["reports"][0]
        self.assertEqual(mine["status"], "resolved")
        self.assertIn("Stay safe", mine["adminReply"])

    def test_block_and_remove_fake_user(self):
        cl, email, uid = fresh_user()
        adm = admin()
        self.assertEqual(adm.post(f"/api/admin/users/{uid}/block", {"blocked": True}).status_code, 200)
        self.assertIsNone(cl.get("/api/me").get_json()["user"])  # session invalidated
        self.assertEqual(Client().post("/api/auth/login",
                                       {"email": email, "password": "Passw0rd1"}).status_code, 403)
        self.assertEqual(adm.post(f"/api/admin/users/{uid}/block", {"blocked": False}).status_code, 200)
        self.assertEqual(adm.delete(f"/api/admin/users/{uid}").status_code, 200)
        self.assertEqual(Client().post("/api/auth/login",
                                       {"email": email, "password": "Passw0rd1"}).status_code, 401)
        actions = [a["action"] for a in adm.get("/api/admin/audit").get_json()["audit"]]
        self.assertIn("block_user", actions)
        self.assertIn("remove_user", actions)

    def test_cannot_remove_self_or_admin(self):
        adm = admin()
        me = adm.get("/api/me").get_json()["user"]
        self.assertEqual(adm.delete(f"/api/admin/users/{me['id']}").status_code, 400)
        self.assertEqual(adm.post(f"/api/admin/users/{me['id']}/block", {"blocked": True}).status_code, 400)

    def test_privacy_no_email_phone_leak(self):
        cl, email, _ = fresh_user()
        cl.post("/api/community/questions", {"title": "How to check a fake website?",
                                             "body": "Please guide me to verify a shopping website safely"})
        for url in ("/api/community/questions", "/api/guides/upi-fraud/comments", "/api/search?q=upi"):
            text = Client().get(url).get_data(as_text=True)
            self.assertNotIn(email, text, url)
            self.assertNotIn("9999999999", text, url)
        adm_users = admin().get("/api/admin/users").get_json()["users"]
        self.assertTrue(all("@" not in u.get("email", "@") or "***" in u["emailMasked"] for u in adm_users))
        self.assertNotIn(email, str(adm_users))

    def test_backup_excludes_hashes(self):
        r = admin().get("/api/admin/backup")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("password_hash", r.get_data(as_text=True))


class TestDashboardAIQuizCommunity(unittest.TestCase):
    def test_bookmarks_dashboard_isolation(self):
        cl, _, _ = fresh_user()
        other, _, _ = fresh_user()
        self.assertEqual(cl.post("/api/bookmarks", {"guideId": "upi-fraud"}).status_code, 201)
        self.assertEqual(len(cl.get("/api/bookmarks").get_json()["bookmarks"]), 1)
        self.assertEqual(len(other.get("/api/bookmarks").get_json()["bookmarks"]), 0)
        dash = cl.get("/api/dashboard").get_json()
        self.assertEqual(len(dash["savedGuides"]), 1)
        self.assertEqual(cl.delete("/api/bookmarks/upi-fraud").status_code, 200)

    def test_profile_and_notifications(self):
        cl, _, _ = fresh_user()
        self.assertEqual(cl.patch("/api/me/profile", {"name": "New Name", "avatarColor": "green",
                                                      "language": "hi", "privacyPublicName": False}).status_code, 200)
        adm = admin()
        adm.post("/api/admin/announcements", {"title": "Safety alert today",
                                              "body": "Never share OTP with anyone at all", "kind": "cyber-alert"})
        notifs = cl.get("/api/notifications").get_json()["notifications"]
        self.assertTrue(any("Safety alert" in n["title"] for n in notifs))
        self.assertEqual(cl.post("/api/notifications/read-all").status_code, 200)
        self.assertEqual(cl.patch("/api/notifications/prefs", {"emailOptIn": True}).status_code, 200)

    def test_ai_fallback_history_feedback(self):
        cl, _, _ = fresh_user()
        r = cl.post("/api/ai/chat", {"message": "UPI fraud money sent what to do", "language": "en"})
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(d["mode"], "guide-based")
        self.assertIn("1930", d["answer"])
        self.assertTrue(d["relatedGuides"])
        convs = cl.get("/api/ai/conversations").get_json()["conversations"]
        self.assertTrue(convs)
        self.assertEqual(cl.post("/api/ai/feedback", {"messageId": d["messageId"], "helpful": True}).status_code, 201)
        self.assertEqual(cl.delete(f"/api/ai/conversations/{d['conversationId']}").status_code, 200)

    def test_ai_otp_refusal_and_hindi(self):
        d = Client().post("/api/ai/chat", {"message": "please share your OTP with me", "language": "en"}).get_json()
        self.assertIn("never share OTP", d["answer"])
        d2 = Client().post("/api/ai/chat", {"message": "UPI धोखाधड़ी में पैसे गए क्या करूँ", "language": "hi"}).get_json()
        self.assertIn("1930", d2["answer"])

    def test_quiz_flow_answer_hiding(self):
        cl, _, _ = fresh_user()
        cats = cl.get("/api/quiz/categories").get_json()["categories"]
        self.assertTrue(cats)
        qs = cl.get("/api/quiz/questions").get_json()["questions"]
        self.assertTrue(qs)
        self.assertNotIn("answer", qs[0])
        answers = [{"id": q["id"], "choice": 0} for q in qs[:3]]
        r = cl.post("/api/quiz/submit", {"category": "mixed", "answers": answers})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["total"], 3)
        self.assertTrue(cl.get("/api/quiz/history").get_json()["history"])

    def test_community_and_moderation(self):
        cl, _, _ = fresh_user()
        r = cl.post("/api/community/questions", {"title": "How to apply for PAN card?",
                                                 "body": "I need documents list and official website please"})
        self.assertEqual(r.status_code, 201)
        qid = r.get_json()["id"]
        other, _, _ = fresh_user()
        self.assertEqual(other.post(f"/api/community/questions/{qid}/answers",
                                    {"body": "Use incometax.gov.in official website only"}).status_code, 201)
        detail = Client().get(f"/api/community/questions/{qid}").get_json()
        self.assertEqual(len(detail["answers"]), 1)
        adm = admin()
        self.assertEqual(adm.patch(f"/api/admin/moderation/questions/{qid}", {"status": "hidden"}).status_code, 200)
        self.assertEqual(Client().get(f"/api/community/questions/{qid}").status_code, 404)

    def test_guide_comments_review_report(self):
        cl, _, _ = fresh_user()
        self.assertEqual(cl.post("/api/guides/upi-fraud/comments", {"body": "Very useful guide"}).status_code, 201)
        self.assertEqual(cl.post("/api/guides/upi-fraud/review", {"rating": 5}).status_code, 201)
        d = Client().get("/api/guides/upi-fraud/comments").get_json()
        self.assertTrue(d["comments"])
        self.assertEqual(d["rating"]["average"], 5.0)
        self.assertEqual(cl.post("/api/content/report", {"targetType": "guide", "targetId": "upi-fraud",
                                                         "reason": "One step needs update please"}).status_code, 201)

    def test_generators_and_phrases(self):
        d = Client().post("/api/tools/generate-letter",
                          {"kind": "complaint", "name": "Asha", "to": "Bank Manager",
                           "subject": "Wrong charge", "detail": "Please refund the wrong charge"}).get_json()
        self.assertIn("Asha", d["text"])
        p = Client().get("/api/tools/phrases").get_json()
        self.assertIn("Limited", p["note"])

    def test_success_story_permission_approval(self):
        cl, _, _ = fresh_user()
        self.assertEqual(cl.post("/api/success-stories", {"title": "Saved from fraud",
                                                          "body": "x" * 30, "permission": False}).status_code, 400)
        r = cl.post("/api/success-stories", {"title": "Saved from fraud",
                                             "body": "The scam checker helped me stop a fraud call in time",
                                             "permission": True})
        self.assertEqual(r.status_code, 201)
        sid = r.get_json()["id"]
        self.assertFalse(any(s["id"] == sid for s in Client().get("/api/success-stories").get_json()["stories"]))
        admin().patch(f"/api/admin/moderation/stories/{sid}", {"status": "approved"})
        self.assertTrue(any(s["id"] == sid for s in Client().get("/api/success-stories").get_json()["stories"]))


class TestAdminV2(unittest.TestCase):
    def test_admin_guide_crud_and_analytics(self):
        adm = admin()
        r = adm.post("/api/admin/guides", {"title": "Test Safety Guide", "category": "tech",
                                           "summary": "A test guide summary for safety",
                                           "steps": ["Step one", "Step two"]})
        self.assertEqual(r.status_code, 201)
        gid = r.get_json()["id"]
        self.assertTrue(any(g["title"] == "Test Safety Guide"
                            for g in Client().get("/api/guides").get_json()["guides"]))
        self.assertEqual(adm.patch(f"/api/admin/guides/{gid}", {"status": "draft"}).status_code, 200)
        self.assertEqual(adm.delete(f"/api/admin/guides/{gid}").status_code, 200)
        a = adm.get("/api/admin/analytics").get_json()["analytics"]
        self.assertGreaterEqual(a["totalUsers"], 2)

    def test_admin_quiz_and_ai_config(self):
        adm = admin()
        r = adm.post("/api/admin/quiz", {"category": "gk", "difficulty": "easy",
                                         "question": "What is the emergency number in India?",
                                         "options": ["112", "999"], "answer": 0, "explanation": "112"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(adm.delete(f"/api/admin/quiz/{r.get_json()['id']}").status_code, 200)
        cfg = adm.get("/api/admin/ai").get_json()
        self.assertFalse(cfg["configured"])  # no key in tests
        self.assertNotIn("AI_API_KEY", str(cfg.get("model")))
        self.assertEqual(adm.patch("/api/admin/ai/limit", {"dailyLimit": 25}).status_code, 200)
        adm.patch("/api/admin/ai/limit", {"dailyLimit": 50})

    def test_moderator_role_limits(self):
        cl, email, uid = fresh_user()
        adm = admin()
        self.assertEqual(adm.patch(f"/api/admin/users/{uid}/role", {"role": "moderator"}).status_code, 200)
        self.assertEqual(cl.get("/api/admin/moderation").status_code, 200)
        self.assertEqual(cl.get("/api/admin/stats").status_code, 403)

    def test_password_recovery_flow(self):
        cl, email, uid = fresh_user()
        self.assertEqual(Client().post("/api/auth/forgot", {"email": email}).status_code, 200)
        code = admin().post(f"/api/admin/users/{uid}/reset-code").get_json()["code"]
        self.assertEqual(Client().post("/api/auth/reset", {"email": email, "code": code,
                                                           "newPassword": "ResetPass123"}).status_code, 200)
        self.assertEqual(login(email, "ResetPass123").get("/api/me").status_code, 200)

    def test_admin_security_endpoint(self):
        d = admin().get("/api/admin/security").get_json()
        self.assertIn("loginActivity", d)
        self.assertIn("suspicious", d)

    def test_announcements_public(self):
        d = Client().get("/api/announcements").get_json()["announcements"]
        self.assertTrue(any("Welcome" in a["title"] for a in d))


class TestModalRegression(unittest.TestCase):
    """Regression: empty white guide modal overlaying the login page.

    Root cause was CSS `.modal{display:flex}` (and `.auth-wrap{display:grid}`,
    `.btn{display:inline-flex}`) overriding the HTML `hidden` attribute, whose
    UA rule is only `display:none` at lower specificity. The modal therefore
    rendered on page load with an empty body, dimming the login page.
    """

    def test_login_page_modal_hidden_and_css_hidden_rule_wins(self):
        html = Client().get("/").get_data(as_text=True)
        self.assertIn('<div id="guideModal" class="modal" hidden', html)
        self.assertNotIn('<dialog', html)
        css = Client().get("/style.css").get_data(as_text=True)
        self.assertIn("[hidden]{display:none!important}", css)
        # The [hidden] rule must come before component display rules it overrides.
        self.assertLess(css.index("[hidden]"), css.index(".modal{"))

    def test_modal_js_guards_empty_content_and_closes(self):
        js = Client().get("/app.js").get_data(as_text=True)
        self.assertIn("function openModal(html)", js)
        self.assertIn("if(!html||!String(html).trim())", js)
        self.assertIn("function closeModal()", js)
        self.assertIn("e.key==='Escape'", js)
        self.assertIn("$('#guideModal').hidden=true;$('#modalBody').innerHTML='';", js)

    def test_announcements_empty_state_needs_no_modal_and_assets_ok(self):
        r = Client().get("/api/announcements")
        self.assertEqual(r.status_code, 200)
        self.assertIsInstance(r.get_json()["announcements"], list)
        for path in ("/logo.svg", "/favicon.svg", "/manifest.webmanifest",
                     "/sw.js", "/style.css", "/app.js"):
            self.assertEqual(Client().get(path).status_code, 200, path)
        # Service-worker cache must be bumped so browsers drop the old CSS.
        self.assertIn("dhsk-py-v6", Client().get("/sw.js").get_data(as_text=True))


class TestActionPlans(unittest.TestCase):
    """Week 1 feature: My Action Plan (Mera Action Plan).

    One shared user for the whole class (plus the seeded demo user for
    isolation): registration is rate-limited (20/IP/15min in production),
    so each test must not register afresh. Each test uses a different
    guide to avoid duplicate-plan clashes.
    """

    @classmethod
    def setUpClass(cls):
        cls.a, _ea, _ua = fresh_user()
        cls.b = login("test-user@example.test", "User@123")

    def make_plan(self, cl, guide="pan-card"):
        r = cl.post("/api/action-plans", {"guideId": guide})
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        return r.get_json()["plan"]

    def test_create_plan_steps_come_from_guide(self):
        cl = self.a
        guide = Client().get("/api/guides/pan-card").get_json()["guide"]
        plan = self.make_plan(cl)
        self.assertEqual(plan["guideId"], "pan-card")
        self.assertEqual(plan["status"], "active")
        self.assertEqual(plan["totalSteps"], len(guide["steps"]))
        self.assertEqual([st["text"] for st in plan["steps"]], guide["steps"])
        self.assertEqual(plan["progress"], 0)
        listed = cl.get("/api/action-plans").get_json()["plans"]
        self.assertTrue(any(x["id"] == plan["id"] for x in listed))

    def test_toggle_step_progress_known_values(self):
        cl = self.a
        plan = self.make_plan(cl, "upi-fraud")  # 5 steps
        self.assertEqual(plan["totalSteps"], 5)
        s0, s1 = plan["steps"][0]["id"], plan["steps"][1]["id"]
        d = cl.patch(f"/api/action-plans/{plan['id']}/steps/{s0}", {"done": True}).get_json()["plan"]
        self.assertEqual((d["doneSteps"], d["progress"], d["status"]), (1, 20, "active"))
        d = cl.patch(f"/api/action-plans/{plan['id']}/steps/{s1}", {"done": True}).get_json()["plan"]
        self.assertEqual((d["doneSteps"], d["progress"]), (2, 40))
        d = cl.patch(f"/api/action-plans/{plan['id']}/steps/{s0}", {"done": False}).get_json()["plan"]
        self.assertEqual((d["doneSteps"], d["progress"]), (1, 20))
        # toggle without explicit done flips the step
        d = cl.patch(f"/api/action-plans/{plan['id']}/steps/{s0}", {}).get_json()["plan"]
        self.assertEqual((d["doneSteps"], d["progress"]), (2, 40))

    def test_all_steps_done_completes_then_untick_reopens(self):
        cl = self.a
        plan = self.make_plan(cl, "online-shopping")
        for st in plan["steps"]:
            d = cl.patch(f"/api/action-plans/{plan['id']}/steps/{st['id']}",
                         {"done": True}).get_json()["plan"]
        self.assertEqual((d["progress"], d["status"]), (100, "completed"))
        d = cl.patch(f"/api/action-plans/{plan['id']}/steps/{plan['steps'][0]['id']}",
                     {"done": False}).get_json()["plan"]
        self.assertEqual(d["status"], "active")

    def test_duplicate_active_plan_returns_existing(self):
        cl = self.a
        plan = self.make_plan(cl, "voter-id")
        r = cl.post("/api/action-plans", {"guideId": "voter-id"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["existing"])
        self.assertEqual(r.get_json()["plan"]["id"], plan["id"])
        mine = [x for x in cl.get("/api/action-plans").get_json()["plans"]
                if x["guideId"] == "voter-id"]
        self.assertEqual(len(mine), 1)

    def test_complete_reopen_delete(self):
        cl = self.a
        plan = self.make_plan(cl, "passport")
        d = cl.post(f"/api/action-plans/{plan['id']}/complete").get_json()["plan"]
        self.assertEqual(d["status"], "completed")
        d = cl.post(f"/api/action-plans/{plan['id']}/reopen").get_json()["plan"]
        self.assertEqual(d["status"], "active")
        self.assertEqual(cl.delete(f"/api/action-plans/{plan['id']}").status_code, 200)
        self.assertEqual(cl.get(f"/api/action-plans/{plan['id']}").status_code, 404)

    def test_user_isolation(self):
        a, b = self.a, self.b
        plan = self.make_plan(a, "aadhaar-update")
        pid, sid = plan["id"], plan["steps"][0]["id"]
        self.assertEqual(b.get(f"/api/action-plans/{pid}").status_code, 404)
        self.assertEqual(b.patch(f"/api/action-plans/{pid}/steps/{sid}",
                                 {"done": True}).status_code, 404)
        self.assertEqual(b.post(f"/api/action-plans/{pid}/complete").status_code, 404)
        self.assertEqual(b.post(f"/api/action-plans/{pid}/reopen").status_code, 404)
        self.assertEqual(b.delete(f"/api/action-plans/{pid}").status_code, 404)
        self.assertFalse(any(x["id"] == pid
                             for x in b.get("/api/action-plans").get_json()["plans"]))
        # owner plan untouched by B's attempts
        self.assertEqual(a.get(f"/api/action-plans/{pid}").get_json()["plan"]["progress"], 0)

    def test_guest_401_and_unknown_guide_404(self):
        guest = Client()
        self.assertEqual(guest.get("/api/action-plans").status_code, 401)
        self.assertEqual(guest.post("/api/action-plans", {"guideId": "pan-card"}).status_code, 401)
        self.assertEqual(guest.get("/api/action-plans/1").status_code, 401)
        self.assertEqual(guest.patch("/api/action-plans/1/steps/1", {"done": True}).status_code, 401)
        self.assertEqual(guest.delete("/api/action-plans/1").status_code, 401)
        cl = self.a
        self.assertEqual(cl.post("/api/action-plans", {"guideId": "nope"}).status_code, 404)

    def test_dashboard_includes_action_plans_and_frontend_wired(self):
        cl = self.a
        plan = self.make_plan(cl, "online-fir")
        cl.patch(f"/api/action-plans/{plan['id']}/steps/{plan['steps'][0]['id']}", {"done": True})
        d = cl.get("/api/dashboard").get_json()
        mine = [x for x in d["actionPlans"] if x["id"] == plan["id"]]
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]["progress"], 20)
        html = Client().get("/").get_data(as_text=True)
        self.assertIn('data-nav="plans"', html)
        js = Client().get("/app.js").get_data(as_text=True)
        for needle in ("renderActionPlans", "addToActionPlan", "/api/action-plans",
                       "data-plan=", "Mera Action Plan"):
            self.assertIn(needle, js)


class TestGuideSuniye(unittest.TestCase):
    """Week 2 feature: Guide Suniye (Read Aloud).

    Browser speechSynthesis only; no backend/DB change. Pure helpers are
    extracted between markers and run in node for known-value checks.
    """

    def js(self):
        return Client().get("/app.js").get_data(as_text=True)

    def test_frontend_wiring_controls_and_languages(self):
        js = self.js()
        for needle in ("Guide Suniye", "speechSynthesis", "SpeechSynthesisUtterance",
                       "data-speech-play", "data-speech-pause", "data-speech-resume",
                       "data-speech-stop", "data-speech-rate", "data-listen-card",
                       "listenBoxHtml", "bindListenControls", "startGuideSpeech",
                       "pauseGuideSpeech", "resumeGuideSpeech", "stopGuideSpeech",
                       "hi-IN", "en-IN", "voiceschanged", "pickSpeechVoice",
                       "0.75", "1.25", "aria-live"):
            self.assertIn(needle, js, needle)
        # Unsupported browser: clear bilingual message, not a dead button.
        self.assertIn("Listening is not supported in this browser", js)
        self.assertIn("इस browser में सुनने की सुविधा नहीं है", js)
        # Honest Hindi note: guide text English, Hindi voice for same text.
        self.assertIn("Hindi mode uses a Hindi voice for the same text", js)
        # Stop on modal close, navigation and language change.
        self.assertIn("function closeModal(){stopGuideSpeech();", js)
        self.assertIn("function nav(page){stopGuideSpeech();", js)
        self.assertIn("if(lt){stopGuideSpeech();lang=", js)
        # Modal regression fix preserved; cache bumped.
        css = Client().get("/style.css").get_data(as_text=True)
        self.assertTrue(css.startswith("[hidden]{display:none!important}"))
        self.assertIn(".listen-box", css)
        self.assertIn("dhsk-py-v6", Client().get("/sw.js").get_data(as_text=True))

    def test_pure_helpers_known_values_in_node(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available for pure-helper checks")
        js = self.js()
        start = js.index("// === Guide Suniye pure helpers (start) ===")
        end = js.index("// === Guide Suniye pure helpers (end) ===")
        helpers = js[start:end]
        script = helpers + """
const guide={title:'PAN Card',summary:'Apply online.',steps:['Open the site.','Fill the form.'],dont:'Do not pay an agent.',report:'1930'};
const out={
  rates:GUIDE_SPEECH_RATES,
  langHi:speechLangFor('hi'),langEn:speechLangFor('en'),langOther:speechLangFor('fr'),
  partsEn:guideSpeechParts(guide,'en'),
  partsHi:guideSpeechParts(guide,'hi'),
  chunks:buildGuideSpeechChunks(guide,'en'),
  empty:buildGuideSpeechChunks(null,'en'),
  emptyGuide:buildGuideSpeechChunks({},'hi'),
  long:chunkSpeechParts(['word '.repeat(80).trim()],180),
};
console.log(JSON.stringify(out));
"""
        r = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["rates"], [0.75, 1, 1.25])
        self.assertEqual((out["langHi"], out["langEn"], out["langOther"]),
                         ("hi-IN", "en-IN", "en-IN"))
        self.assertEqual(out["partsEn"], [
            "Listen to the guide. PAN Card.", "Apply online.",
            "Step 1: Open the site.", "Step 2: Fill the form.",
            "Warning: Do not pay an agent.", "Report or help: 1930"])
        self.assertTrue(out["partsHi"][0].startswith("Guide suniye. PAN Card."))
        self.assertEqual(out["partsHi"][2], "चरण 1: Open the site.")
        self.assertTrue(out["partsHi"][4].startswith("ध्यान दें"))
        self.assertEqual(out["chunks"], out["partsEn"])  # short parts, no split
        self.assertEqual(out["empty"], [])
        self.assertEqual(out["emptyGuide"], [])
        self.assertTrue(out["long"])
        self.assertTrue(all(len(c) <= 180 for c in out["long"]))

    def test_real_guide_chunks_use_only_guide_text(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available for pure-helper checks")
        guide = Client().get("/api/guides/pan-card").get_json()["guide"]
        js = self.js()
        helpers = js[js.index("// === Guide Suniye pure helpers (start) ==="):
                     js.index("// === Guide Suniye pure helpers (end) ===")]
        script = helpers + f"""
const guide={json.dumps(guide)};
console.log(JSON.stringify(buildGuideSpeechChunks(guide,'en')));
"""
        r = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        chunks = json.loads(r.stdout)
        spoken = " ".join(chunks)
        self.assertIn(guide["title"], spoken)
        for i, step in enumerate(guide["steps"], 1):
            self.assertIn(f"Step {i}:", spoken)
            self.assertIn(step[:40], spoken)
        self.assertTrue(all(len(c) <= 180 for c in chunks))
        # Guest can read/listen to a public guide: no auth on guide API.
        self.assertEqual(Client().get("/api/guides/pan-card").status_code, 200)


    def test_no_voice_and_error_never_claim_finished(self):
        """Truthfulness fix (live check 2026-12-28): with no usable
        voice the UI must warn, not show Finished listening; a real
        utterance error must warn too. Finished only on clean
        completion with a voice available."""
        js = self.js()
        # Bilingual no-voice + could-not-speak messages present.
        self.assertIn("No voice is available in this browser/device, so the "
                      "guide cannot be read aloud here. Try Chrome on your phone.", js)
        self.assertIn("इस browser/device में कोई आवाज़ उपलब्ध नहीं है", js)
        self.assertIn("गाइड सुनाई नहीं जा सकती", js)
        self.assertIn("the guide could not be read aloud in this browser/device", js)
        self.assertIn("गाइड सुनाई नहीं जा सकी", js)
        # Voice gate + error wiring.
        for needle in ("availableSpeechVoices", "waitForSpeechVoices",
                       "getVoices()", "setTimeout(()=>finish(true),1000)",
                       "speechState.status='noVoice'",
                       "speechState.status='failed'",
                       "e.error==='canceled'||e.error==='interrupted'",
                       "(!speechState.failed&&speechState.voiceAvailable)?'done':'failed'"):
            self.assertIn(needle, js, needle)
        self.assertIn("dhsk-py-v6", Client().get("/sw.js").get_data(as_text=True))

        node = shutil.which("node")
        if not node:
            self.skipTest("node not available for speech-state checks")
        helpers = js[js.index("// === Guide Suniye pure helpers (start) ==="):
                     js.index("// === Guide Suniye pure helpers (end) ===")]
        state = js[js.index("let speechState="):
                   js.index("function bindListenControls")]
        # listenBoxHtml/updateSpeechUI are inside `state`; stub $$/t/lang.
        script = """
global.window=globalThis;
let voices=[], utterances=[], cancels=0;
global.speechSynthesis={getVoices:()=>voices,
  addEventListener:()=>{}, removeEventListener:()=>{},
  speak:(u)=>utterances.push(u), cancel:()=>{cancels+=1;},
  pause:()=>{}, resume:()=>{}};
global.SpeechSynthesisUtterance=class{constructor(text){this.text=text;}};
const $$=()=>[]; const t=(k)=>k; let lang='en'; const toast=()=>{};
const realSetTimeout=setTimeout;
global.setTimeout=(fn)=>{fn();return 0;};
""" + helpers + state + """
const guide={id:'g1',title:'PAN Card',summary:'Apply online.',steps:[],dont:'',report:''};
const out={};
// 1) No voices at all -> noVoice warning state, never done.
voices=[]; utterances=[];
startGuideSpeech(guide);
out.noVoice={status:speechState.status, spoken:utterances.length};
// 2) Voice present, every chunk ends cleanly -> done.
voices=[{lang:'en-IN'}]; utterances=[];
startGuideSpeech(guide);
let guard=0;
while(speechState.status==='speaking'&&guard++<10){
  utterances[utterances.length-1].onend();
}
out.clean={status:speechState.status, spoken:utterances.length};
// 3) Real utterance error -> failed warning, queue stopped.
utterances=[]; const cancelsBefore=cancels;
startGuideSpeech(guide);
utterances[utterances.length-1].onerror({error:'synthesis-failed'});
out.error={status:speechState.status, cancelled:cancels>cancelsBefore};
// 4) Own-cancel errors are ignored, clean end still finishes.
utterances=[];
startGuideSpeech(guide);
utterances[utterances.length-1].onerror({error:'interrupted'});
out.interruptedStatus=speechState.status;
guard=0;
while(speechState.status==='speaking'&&guard++<10){
  utterances[utterances.length-1].onend();
}
out.afterInterrupted=speechState.status;
console.log(JSON.stringify(out));
"""
        r = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["noVoice"], {"status": "noVoice", "spoken": 0})
        self.assertEqual(out["clean"]["status"], "done")
        self.assertGreaterEqual(out["clean"]["spoken"], 1)
        self.assertEqual(out["error"], {"status": "failed", "cancelled": True})
        self.assertEqual(out["interruptedStatus"], "speaking")
        self.assertEqual(out["afterInterrupted"], "done")


if __name__ == "__main__":
    unittest.main()
