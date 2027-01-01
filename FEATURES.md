# Features — Dukh Harta, Sukh Karta (Python Edition)

Converted from Node.js/Express v2 to Python/Flask + stdlib sqlite3 for
PythonAnywhere. Same frontend SPA and API contract; **95 automated tests** (60 baseline + 10 P0 + 25 Phase 4).

## Feature parity with Node v2 (implemented and tested)
- Premium login first, register/login/logout/guest, change password,
  delete account, admin-assisted password recovery (one-time hashed code),
  duplicate/weak-password rejection, blocked/removed users cannot log in
  and their existing sessions are invalidated (session-version check).
- Roles user/moderator/admin. Admin: counts, user search with masked
  email/phone, block/unblock, remove fake users (not self/admin),
  feedback inbox, report inbox with status/reply, guide CRUD, resource
  upload, announcements with publish-at, quiz question management,
  community moderation, real analytics, login activity + failed-login
  alerts, audit log, backup JSON export without password hashes,
  AI config status (key never shown) + daily limit + reported answers.
- My Action Plan (Mera Action Plan, Week 1, approved 2026-12-21):
  create a personal checklist from any guide's own steps, tick/untick
  with progress saved immediately, progress bar/% on the plan page
  and dashboard, pause/resume, complete/reopen/delete, duplicate
  active plan prevented, strict per-user isolation, guest log-in
  prompt, Hindi/English labels. API: GET/POST /api/action-plans,
  GET/DELETE /api/action-plans/<id>, PATCH .../steps/<stepId>,
  POST .../complete and .../reopen.
- Guide Suniye / Read Aloud (Week 2, approved 2026-12-28): Listen
  button on every guide card and guide detail; browser built-in
  speechSynthesis only (no external API/cost, no personal data sent);
  reads only the guide's own title/summary/numbered steps/warning/
  report text in short chunks; Play/Pause/Resume/Stop + speed
  0.75x/1x/1.25x; Hindi site language uses hi-IN voice, English uses
  en-IN; speech stops on modal close/navigation/language change;
  unsupported browsers show a bilingual message; guest + logged-in.
  Honest limit: guide bodies are English, so Hindi mode is a Hindi
  voice for the same text plus Hindi labels, not full translation;
  voice availability depends on device/browser. No backend/DB
  change; service-worker cache dhsk-py-v6.
- User dashboard: profile (initials/colour), account-saved guides,
  recently viewed, search/AI/calculator/download history, notifications
  read/unread/preferences, activity, privacy settings.
- Content: 10 areas/38 guides (search/filter/detail/related/typo-tolerant/
  highlighting), saved/copy/WhatsApp share, comments/ratings, Scam Checker
  (30 patterns), 11 financial calculators (known-value tested),
  Government Centre (14 services, official links, warnings, last-verified,
  not-affiliated disclaimer), Cybersecurity/Education/Health/Daily-Life
  centres, editable letter generators, limited labelled phrase helper,
  Document Centre (14 templates, search/preview/download).
- Community Q&A/answers, report content, success stories with explicit
  permission + admin approval; Quiz (35 MCQs, 7 categories, timer, score,
  explanations, history); Notifications/announcements.
- AI assistant: Hindi/English, history, copy/clear, helpful/unhelpful,
  report answer, related guides, browser voice input + text-to-speech.
  Backend OpenAI-compatible API via env vars (stdlib urllib, key never in
  frontend); labelled guide-based fallback without a key; OTP refusal and
  medical/legal/financial disclaimers.
- Privacy: email/phone never in non-admin API responses (tested);
  reports/feedback private; no Aadhaar/OTP collection.
- PWA manifest + service worker (offline saved guides, private API never
  cached), SEO meta/OG, sitemap.xml, robots.txt, /api/health and /health/.
- Security: Werkzeug password hashing, CSRF token, rate limiting,
  parameterised SQL, HttpOnly/SameSite session cookie (Secure in
  production), security headers.

## Requires external credentials (not faked)
- **Live AI model**: AI_API_KEY (+ optional AI_BASE_URL/AI_MODEL).
  Without it, guide-based fallback answers and is labelled as such.
- **Email notifications**: EMAIL_PROVIDER_API_KEY + EMAIL_FROM and user
  opt-in. Preference is saved; no email is sent without a provider.
- **Real admin account**: ADMIN_EMAIL/ADMIN_PASSWORD + SECRET_KEY
  before launch.
- **Separate PythonAnywhere free account** for this site (one web app
  per free account; nexoracrm already hosts NEXORA CRM).

## Known limitations (honest)
- Guide bodies are English; Hindi coverage is UI/headings/AI/suggested
  questions/phrases. Admin can publish Hindi guides.
- Profile picture is initials + colour, not photo upload.
- Translation helper is a limited phrase dictionary, not full translation.
- Sessions are signed cookies; restart does not log users out, but
  changing SECRET_KEY does.
- PythonAnywhere free: one web app, limited CPU/filesystem, outbound
  internet restricted to an allowlist — a live AI API call may be blocked
  on the free tier unless the provider host is allowlisted; the labelled
  guide-based fallback still works. Free web apps need a periodic
  extension click in the Web tab to stay live long-term.
- Government information is guidance last checked 2026-12-19; verify on
  official websites. No government affiliation.
- AI (live or fallback) can be wrong; not medical/legal/financial advice.
- No absolute fraud guarantee; admin review and user caution still matter.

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
