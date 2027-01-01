# Publish free on PythonAnywhere — Dukh Harta, Sukh Karta (Python)

## Before you start — separate account required
PythonAnywhere free (Beginner) allows **one web app per account**. The
existing `nexoracrm` account already hosts NEXORA CRM, so create a
**separate free account** for this site. Suggested username: `dukharta`
→ live address `https://dukharta.pythonanywhere.com`. Use a different
email address from the NEXORA account if PythonAnywhere asks, confirm the
email, and choose the free Beginner plan (no payment).

## 1. Upload the code
Option A (upload): Files tab → upload `dukh-harta-sukh-karta-python-v1.zip`
→ open a Bash console and unzip it:
```bash
unzip dukh-harta-sukh-karta-python-v1.zip
ls dukh-harta-sukh-karta-python
```
Check the folder contains `app.py`, `requirements.txt`, `static/` and
`content.json` at its top level (no `venv`, no `.env`, no `data/app.db`).

Option B (GitHub): push the unzipped folder to a new GitHub repo, then in
the PythonAnywhere Bash console: `git clone <your-repo-url>`.

## 2. Create the virtualenv and install Flask
In the Bash console:
```bash
cd ~/dukh-harta-sukh-karta-python
python3.10 -m venv venv        # or the newest Python 3.10+ shown
source venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v   # expect 95 tests OK
```

## 3. Create the web app (Web tab)
1. Web tab → **Add a new web app** → your username domain → **Manual
   configuration** (not the Flask quickstart) → Python 3.10+.
2. **Virtualenv**: set to `/home/dukharta/dukh-harta-sukh-karta-python/venv`
   (replace `dukharta` with your username).
3. **WSGI configuration file**: click its link and replace the contents so
   it imports this project. Easiest: copy the contents of this project's
   `wsgi.py` into it, after editing `USERNAME = "dukharta"` inside.
4. **Static files** mapping: URL `/static/` →
   `/home/dukharta/dukh-harta-sukh-karta-python/static/`.
   (The app also serves its frontend files at root paths like `/app.js`
   and `/logo.svg`, which the PWA service worker needs.)
5. **Environment variables** (Web tab): set
   - `SECRET_KEY` = a long random value (never share it)
   - `APP_ENV` = `production`
   - `ADMIN_EMAIL` = your real admin email
   - `ADMIN_PASSWORD` = a strong password only you know
   - `DATABASE_PATH` = `/home/dukharta/dukh-harta-sukh-karta-python/data/app.db`
   - Optional: `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` for live AI.
     Note: free-tier outbound internet is allowlist-restricted, so a live
     AI call may be blocked; the guide-based fallback still works.
6. Click **Reload**.

## 4. Smoke-test the live site
1. Open `https://dukharta.pythonanywhere.com` — premium login page loads.
2. Open `/api/health` — must show `{"status":"ok","db":"ok"}`.
3. Log in as admin with the `ADMIN_EMAIL`/`ADMIN_PASSWORD` you set.
   Demo accounts are never seeded in production. If this database was
   created by an older version that seeded demo accounts, disable them
   once with `python scripts/disable_demo_accounts.py <path-to-app.db>`
   (add `--dry-run` first to preview), then rotate the admin password.
4. Register a test user, save a guide, ask the AI assistant a UPI-fraud
   question, submit feedback and a report, take a quiz.
5. As admin: reply/resolve the report, post an announcement, check
   analytics, download the backup JSON.
6. On your phone, check the install-as-app prompt and offline saved guide.

## 5. Keep it live (free-tier limits)
- Free web apps need a periodic **extension click** in the Web tab to stay
  live long-term — check monthly and click extend when shown.
- One web app per free account; limited CPU and filesystem; outbound
  internet allowlist. The SQLite database file persists on the filesystem,
  so users/feedback/reports survive reloads — download `data/app.db` and
  the admin backup JSON regularly as your own backup.
- After code changes: upload/clone the new code, `pip install -r
  requirements.txt` if it changed, then Web tab → Reload. Existing
  database rows are preserved (additive schema creation on startup).
