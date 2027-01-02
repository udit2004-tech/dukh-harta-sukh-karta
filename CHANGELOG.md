# Changelog — Dukh Harta, Sukh Karta

All notable changes to this project are documented here.

## Unreleased (Phase 5)

- Phase 4 deployed live (2027-01-02): service worker cache bumped to
  `dhsk-py-v7` so returning visitors receive the Phase 4 frontend instead
  of the cached P0 shell.

- Added MIT License (`LICENSE`).
- Added `CONTRIBUTING.md` and this changelog.
- Added GitHub Actions CI (`.github/workflows/ci.yml`): runs the test
  suite on push and pull requests to `main` with Python 3.10.
- Added `.dockerignore` for consistency (the repo has no Dockerfile).

## 2027-01-01 — Phase 4 corrections

- Corrections to the Phase 1 work, verified by 95 automated tests
  (`python -m unittest discover -s tests -v`).

## 2027-01-01 — P0 security fixes

- Security fixes: no demo accounts by default (local-only opt-in demo
  seeding, ignored in production), strong `SECRET_KEY` required in
  production, demo UI removed, security headers, and related hardening.
  Verified by the P0 security test suite.
