# Security — Dukh Harta, Sukh Karta

## Reporting a vulnerability

If you find a security problem, please report it privately instead of
opening a public issue:

1. Use **Feedback** or **Report / Support Ticket** on the site after
   logging in, addressed to the administrator, or
2. Contact the site administrator through a known channel (the address
   shown on the live site).

Please include what you found, the steps to reproduce it, and what you
think the impact is. Do not try to access other users' data, do not
attempt password guessing against real accounts, and do not publish the
issue before the administrator has had a chance to fix it.

## What is already in place (P0 security pack, verified by tests)

- **No demo accounts by default.** Demo accounts are seeded only in local
  development with an explicit `DEMO_SEED=1` opt-in and operator-chosen
  passwords; production never seeds them. A one-time script
  (`scripts/disable_demo_accounts.py`) disables demo rows left in older
  databases.
- **Secret handling.** In production the app refuses to start without a
  strong `SECRET_KEY` (32+ characters, not a known development value).
- **Transport security.** `Strict-Transport-Security` (1 year,
  includeSubDomains) on HTTPS, secure `HttpOnly` `SameSite=Lax` session
  cookies in production, `X-Frame-Options: DENY`, `X-Content-Type-Options:
  nosniff`, and a restrictive Content Security Policy.
- **Sessions.** Sessions are invalidated when an account is blocked or
  removed, when a password is reset, and when a user changes their own
  password. Login and registration rotate the session and issue a fresh
  CSRF token (session-fixation defence). CSRF protection applies to all
  non-GET `/api/` requests.
- **Passwords.** Passwords are stored only as Werkzeug hashes, never in
  plain text. Password-reset codes are 6-digit, SHA-256 hashed, single-use,
  valid for 1 hour, rate-limited to 5 attempts per hour per email+IP, and
  invalidated after 5 wrong guesses. Reset codes are issued by an admin
  only after verifying the user's identity through a known channel.
- **Rate limiting.** Login, registration, password recovery, AI chat,
  feedback, reports, community posts, comments, scam checks, letter
  generation and AI feedback are rate-limited.
- **Privacy.** Search history is per-user and the popular-searches endpoint
  requires login. Notification preferences (announcements / alerts) are
  honoured by admin fan-out. Account deletion removes the user's rows from
  every user-linked table (feedback, reports, bookmarks, search history,
  activity, notifications, AI messages/conversations/feedback, quiz results,
  comments, reviews, community posts, reports, downloads, success stories,
  action plans and steps, login activity, guide views, calculator usage,
  notification preferences). Admin user lists mask email and phone.
- **Backups.** The admin backup export excludes password hashes.

## Known limitations (documented, not hidden)

- Rate limits are in-memory per process and reset on restart.
- There is no email verification, no MFA for admins, and no server-side
  session lifetime beyond the browser session.
- The AI assistant stores logged-in users' questions and answers; guest
  conversations are not saved. The live-AI response read is capped at 64 KB.
- Guides are in English with a Hindi interface; guide bodies are not yet
  translated into Hindi.
