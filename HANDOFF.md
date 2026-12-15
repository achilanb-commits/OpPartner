# Handoff to the technical owner (Mahdi)

Version v0.9.2, 15 Dec 2026. From Behrang Mohseni. Written for the person who brings this site to production.

## What you are receiving
A working first version of the OP Partner platform: the site that runs the commission sales network
(sellers, coordinator, partners). It is a separate site. **opdata.cc is not touched.**

- Code: https://github.com/achilanb-commits/OpPartner (branch `main`, public, no secrets in it). The zip sent with
  this note is the same code.
- Test site: https://oppartner-test.onrender.com (free Render plan, sample data only, data is reset on every restart).
- Stack: Python 3.10+, Flask, SQLite, Jinja templates, gunicorn. No build step. One server file, `app.py`.

Read these four files first, in this order:

| File | What it tells you |
| --- | --- |
| `REQUIREMENTS.md` | Every decision of the owner, one line each, with an honest status and the evidence |
| `test_flow.py` | 107 end-to-end checks. What is tested is here, and nothing else is claimed as tested |
| `README.md` | How to run it and which environment variables exist |
| `CHANGELOG.md` | What changed in each version |

The business rules come from the Sales Network Policy (SN-01). The owner has the PDF.

In `docs/` there are three PDFs for a first read: the PRD (v2.0), the user flows and the wireframes.

## What it is, and what it is not
It is a **working prototype with real server-side logic**, not a production system.

What is real: 15 database tables; 32 server routes; login with password plus a 6-digit code; six roles with access
checks on the server; the Register rules (90-day ownership, 30-day extensions, 60-day market hold, rate lock,
duplicate check that never names the owner); advances; disputes; shared deals; the commission window.
`python test_flow.py` proves these on a fresh database.

What is not production-grade, and is yours to decide:

| Point | State today | What production needs |
| --- | --- | --- |
| Database | SQLite file in `DATA_DIR`. No indexes | A persistent disk or Postgres, indexes on `customers(seller_id)`, `customers(norm, product)`, `payments(customer_id)`, `reports(user_id)`, `steps(project_id)`. Only the helpers `db/q/q1/ex` touch the database |
| Data on the test site | Sample data, created by `seed_demo()` when `DEMO_PASSWORD` is set | Never set `DEMO_PASSWORD` in production |
| Login code | Generated and checked on the server. **No mail server is configured**, so the test site shows the code on the page (`DEV_SHOW_CODE=1`) | Set `SMTP_*`. **Never set `DEV_SHOW_CODE` in production.** Without SMTP nobody can log in |
| Code structure | One file, no controller / service / DTO layers, no migrations tool (columns are added in `init_db`) | Keep and harden it, or rewrite it in your own structure using `REQUIREMENTS.md` and `test_flow.py` as the specification. Your call, with the owner |
| Backups | None | Daily backup of `DATA_DIR` (database and uploaded files) |
| Hosting | Render free plan, Frankfurt | A server in the EU: personal and bank data of EU residents will be stored |
| DocuSign | Not connected. Contracts are sent by hand and the signed copy is uploaded | The company's DocuSign API keys. The place is the `approve` action in `person()` |
| Contract text | Not filled in automatically | Later |
| Commission statement | Only an indicative figure per payment | Phase 2 (see `REQUIREMENTS.md`, P2 lines) |
| Translations | German, Arabic and Turkish were not reviewed by native speakers | Review before real users |
| Security review | CSRF token, session cookie, lockout after 5 failures, audit log, security headers exist | An independent review before real personal and bank data goes in. Uploaded files are served from `DATA_DIR/uploads` |

## Bringing it up
1. Clone the repository. `pip install -r requirements.txt`. Run `python test_flow.py`: it must end with
   "ALL 107 CHECKS PASSED".
2. Follow "Put it on a server" in `README.md`: HTTPS in front, `gunicorn`, the environment variables, the daily
   `flask --app app remind`.
3. Create the first admin with `flask --app app create-admin`, then invite everyone else from the People pages.
4. Open decisions that wait for the owner: the site name (`oppartner.cc` or `opsales.cc`, line R-02) and the
   name of the "Library" (R-53).

## Content from opdata.cc
The owner wants the material of opdata.cc in this site's Library (line R-51, blocked). It needs an export from you:
the files, and for each one the title, product, audience, language, date and whether it is internal. It goes
straight into the production site, never onto the public test site.

## Rules of the repository
Short version of `CLAUDE.md`: write an owner decision into `REQUIREMENTS.md` before building it; a line is
`VERIFIED` only with a test or a named manual check; every change gets a version in `CHANGELOG.md`; no force-push;
money, personal data and access changes need a test; real data never goes on the test site.
