# Contributing — Dukh Harta, Sukh Karta

Thank you for helping improve this project. Please keep contributions small,
focused, and honest.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

All tests must pass before a change is submitted. Do not add a test
dependency — the suite uses only the Python standard library plus the
packages in `requirements.txt`.

## Rules

- **No secrets in commits.** Never commit real passwords, API keys,
  `SECRET_KEY` values, or any other credential. Use `.env.example`
  placeholders only, and set real values in environment variables.
- **No demo passwords.** Do not add, hardcode, or share any demo password.
  Demo accounts are local-only, opt-in via `DEMO_SEED=1` with passwords
  you choose yourself, and are ignored in production.
- **Guides are English with Hindi UI.** Guide bodies stay in English;
  the interface labels and read-aloud (Guide Suniye) are Hindi. Do not
  present a partial translation as a full Hindi translation.
- **Every button must work.** Do not add fake buttons, decorative
  controls, dummy links, or misleading success messages.
- **No invented claims.** Do not add fabricated stats, partnerships,
  testimonials, or official recognition.
- **Keep the live database safe.** Never commit a database file, and
  never change production data from a local change.
