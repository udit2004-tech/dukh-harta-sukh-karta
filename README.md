# Dukh Harta, Sukh Karta — Python Edition (for PythonAnywhere)


**Live:** https://dukharta.pythonanywhere.com/
**Removes Sorrow, Brings Happiness**

AI-powered public help and problem-solving platform with a Hindi interface and English guides,
converted from the Node.js/Express v2 project to **Python + Flask** so it can
run on PythonAnywhere free hosting. The frontend, API contract and all v2
features are preserved; the Node project remains untouched as backup.

Current status (verified 2027-01-02): 38 guides, 14 templates and 10 helplines.
Production is running the P0 security release deployed on 2027-01-01. The
Phase 4 update in this repository is tested locally (95 automated tests in
total) and its production deployment is deferred pending owner review, so
Phase 4 changes should not be described as live yet.

## Quick start (local)

Requirements: Python 3.10+.

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000 — the first page is the premium login page.
Guest browse (no account needed) also works.

Tests (95 automated tests, no extra test dependency):

```bash
python -m unittest discover -s tests -v
```

### VS Code setup
1. Open this folder in VS Code (`code .`).
2. Create/select the `venv` interpreter.
3. Terminal: `pip install -r requirements.txt`, then `python app.py`.
4. Edit `content.json` for seed guides/centres/quiz, `app.py` for routes.

### CMD (Windows) commands
```bat
cd dukh-harta-sukh-karta-python
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
```

## Administrator and local demo accounts

There are no default or demo logins in production. The real administrator
account is created only when both `ADMIN_EMAIL` and `ADMIN_PASSWORD` are set
in the environment (choose a long password only you know; never commit it).

For local development only, you may opt in to demo accounts by setting
`DEMO_SEED=1` together with `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` and/or
`DEMO_USER_EMAIL` / `DEMO_USER_PASSWORD` using passwords you choose yourself.
Demo seeding is ignored completely when `APP_ENV=production` (or on Vercel),
even if `DEMO_SEED=1` is set by mistake. Never enable it on a public host.

In production the app refuses to start unless `SECRET_KEY` is a strong
random value of at least 32 characters.

## What's inside

See **FEATURES.md** for the full parity list, credentials needed and
limitations. Highlights: premium login first; admin block/remove fake users
+ audit log; private feedback/report-to-admin; AI assistant (Hindi/English,
voice/TTS in browser, labelled guide-based fallback without an API key);
Government/Financial/Cybersecurity/Education/Health/Daily-Life centres;
11 tested calculators; Scam Checker; community Q&A; quiz centre;
notifications/announcements; advanced search; personal dashboard;
My Action Plan (Mera Action Plan) step-by-step tracker;
Guide Suniye read-aloud for every guide;
PWA offline saved guides; SEO sitemap/robots.

## Configuration

Set these in PythonAnywhere **Web tab → Environment variables** (see
`.env.example`). Never commit real values.

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Session signing secret (long random value) |
| `APP_ENV=production` | Production mode: secure session cookie, HSTS, demo seeding disabled, strong `SECRET_KEY` required |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Real administrator account (both required; no defaults) |
| `DEMO_SEED=1` + `DEMO_*` | Local-only demo accounts with your own passwords; ignored in production |
| `DATABASE_PATH` | SQLite file path (persistent on PythonAnywhere) |
| `SITE_NAME`, `SITE_TAGLINE` | Rename site in one place |
| `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` | Optional external AI (backend only) |
| `EMAIL_PROVIDER_API_KEY`, `EMAIL_FROM` | Optional email notifications |

### Database
Stdlib SQLite file (`data/app.db` by default). On PythonAnywhere the
filesystem is persistent, so users/feedback/reports survive restarts —
unlike a free host with an ephemeral filesystem. Schema is created
additively on startup and preserves existing rows. Backup: Admin →
Security → Download Backup JSON (password hashes excluded), plus download
the `.db` file from the Files tab regularly.

### Privacy and security
Email/phone never shown to other users (masked even in the admin list);
Werkzeug password hashing; role checks on every admin API (guest 401,
user 403, moderator limited); CSRF token; rate limiting; parameterised
SQL; secure session cookie; security headers; session invalidation when
an account is blocked/removed or its password is reset. The site never
asks for OTP, PIN, bank passwords or Aadhaar numbers.

## Deployment (free, PythonAnywhere)

See **DEPLOY_PYTHONANYWHERE.md**. Important: PythonAnywhere free allows
**one web app per account** — the existing `nexoracrm` account already
hosts NEXORA CRM, so this site needs a **separate free account**
(suggested username `dukharta` → `dukharta.pythonanywhere.com`).

## Folder structure

```
app.py                  Flask app: all routes, auth, admin, AI, community…
calculators.py          Pure tested financial calculators
content.json            Seed data extracted from Node v2 (guides, centres, quiz…)
static/                 Frontend SPA (index.html, app.js, style.css, logo, PWA)
tests/test_app.py       60 automated tests
tests/test_p0_security.py 10 P0 security regression tests
tests/test_phase4.py      25 Phase 4 regression tests
wsgi.py                 PythonAnywhere WSGI entry (edit username inside)
requirements.txt        Flask only
DEPLOY_PYTHONANYWHERE.md Free publishing guide
FEATURES.md             Parity list, credentials needed, limitations
data/                   SQLite database file lives here (created on first run)
```

## Fixed in Python v2 (empty modal on login page)

The guide modal appeared on page load as an empty white bar with only a
"Close" button, dimming the login page. Root cause: CSS rules such as
`.modal{display:flex}` overrode the HTML `hidden` attribute, so the modal
rendered even while marked hidden. Fixed by adding
`[hidden]{display:none!important}` as the first CSS rule (this also fixes
the login view and Install button, which had the same pattern), guarding
the modal so it only opens with real content, closing it with the Close
button, backdrop click or Escape key, showing a clear error toast instead
of an empty modal when a template preview fails, and bumping the
service-worker cache (`dhsk-py-v2`) so browsers drop the old cached CSS.
Three regression tests cover this; the suite was then 48 tests.
If you ran the old version before, hard-refresh once (Ctrl+Shift+R) after
updating so the browser picks up the new files.

## New in Python v3 — My Action Plan (Mera Action Plan)

Week 1 feature, approved by the owner on 2026-12-21. A logged-in user
opens any guide and taps **Add to My Action Plan**; the guide's own
step-by-step steps become a personal tick-off checklist. Progress saves
to their account the moment a step is ticked, shows as a progress bar/%
on the My Action Plan page and the dashboard, and they can pause/resume
anytime, mark completed, reopen, or delete the plan. Steps come only
from the existing guide content — no invented official/legal/medical
steps. Duplicate active plans for the same guide return the existing
plan. Guests see a clear log-in prompt. New additive tables
`action_plans` + `action_plan_steps` (existing live data preserved);
API under `/api/action-plans`. Service-worker cache bumped to
`dhsk-py-v3`. Suite: **56 automated tests**, including create/list/
toggle/progress/isolation/guest-401/duplicate/complete/delete coverage.

## New in Python v4 — Guide Suniye (Read Aloud)

Week 2 feature, approved by the owner on 2026-12-28. Every guide card
and guide detail has a **Guide Suniye / Listen** button that reads the
guide aloud — title, summary, numbered steps, warning and report/help —
using the phone/computer's built-in `speechSynthesis` voice. No
external API, no cost, and no personal data is collected or sent.
Controls: Listen, Pause, Resume, Stop and speed (0.75x / 1x / 1.25x);
long guides are spoken in short chunks, and speech stops on modal
close, page change or language change. Language follows the site
setting: Hindi uses a `hi-IN` voice, English uses `en-IN`. Honest
note: guide body text is currently English, so Hindi mode uses a
Hindi voice/pronunciation for the same guide text plus Hindi
intro/labels — it is not a full Hindi translation of guide bodies.
Voice availability and quality depend on the device/browser; browsers
without speech support show a clear message instead of a dead button.
Guests and logged-in users can both listen. No backend/DB change.
Service-worker cache bumped to `dhsk-py-v5`. Suite: **95 automated
tests**, including frontend-wiring and node known-value checks of the
spoken-text builder/chunker (step numbering, chunk limits, empty
guide, language mapping, speed options), plus a no-voice truthfulness
check: Listen never claims "Finished listening" when no voice was
available or reading failed — it says so clearly instead.
