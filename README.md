# OP Partner platform: Phase 1

New here? Read `HANDOFF.md` first.

Working name `oppartner.cc` (or `opsales.cc`). A separate site; opdata.cc is not touched.
Built to PRD v1 of 14 Dec 2026. Python 3.10+, Flask, SQLite. No build step.

## Run it locally

    pip install -r requirements.txt
    export SECRET_KEY="$(python -c 'import secrets;print(secrets.token_hex(32))')"
    export COOKIE_SECURE=0 DEV_SHOW_CODE=1            # local only
    ADMIN_EMAIL=you@example.com ADMIN_NAME="Your Name" ADMIN_PASSWORD='at-least-10-chars' flask --app app create-admin
    flask --app app run

`python test_flow.py` runs the end-to-end checks (107 at v0.9.0) in a temporary folder.

## Put it on a server

1. A small Linux server **in the EU** (personal and bank data of EU residents is stored).
2. HTTPS in front (Caddy or nginx), then `gunicorn -w 2 -b 127.0.0.1:8000 app:app`.
3. Environment:

| Variable | Meaning |
| --- | --- |
| `SECRET_KEY` | long random text, required, never change it afterwards |
| `DATA_DIR` | folder for the database and uploaded files (back this folder up daily) |
| `SITE_NAME` | name shown in the header, default "OP Partner" |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM` | mail server for login codes, invitations and reminders |
| `COOKIE_SECURE` | leave unset on the server (cookies only over HTTPS) |
| `DEV_SHOW_CODE` | **never** set on the server; it shows the login code on screen |

4. Once a day by cron: `flask --app app remind` (follow-up and ownership emails).
5. Create the first admin with `create-admin` as above, then invite everyone else from the People page.

Without `SMTP_HOST` nobody can log in on the server, because the second login step is a code sent by email.

## What Phase 1 contains

- Six roles (management, coordinator, salaried seller, commission seller, young specialist, partner). Everyone sees only their own data.
- Login with password plus emailed code, lock after 5 wrong attempts, log of sensitive actions.
- Library by product, type, audience and language. Newest version only. Internal items for staff only.
- Rates with change history. Rate is locked per customer on the registration day.
- Contracts and documents per person. Onboarding: invitation, details and consent, management approval, signed contract, access.
- Customer Register: system timestamp, duplicate check without naming the owner, coordinator approval, 90-day ownership, 30-day extensions during negotiation, automatic release, 30-day wait before re-registering, limit of 30 customers without a meeting, deal stages, follow-up date.
- White-label market list, updated from the Register (60-day hold, sold on signature).
- Activity reports and the monthly advance conditions for young specialists.
- Project status page per signed project, ten steps to launch, edited by staff, seen by partner and seller.
- Payments received, with the commission at the locked rate shown as an indication.
- English, German, Arabic, Persian, Turkish, right-to-left where needed. Phone and desktop.
- Export of all data as CSV (Account page, admin).

## Not built yet (deliberately)

- **DocuSign connection.** Today: after approval, send the contract through DocuSign by hand and upload the signed copy on the person's page; access opens after that. An automatic connection needs the company's DocuSign API keys. The place to add it is the `approve` action in `person()`.
- **Automatic filling of the contract text** from the onboarding details.
- Phase 2: automatic commission statement (cap, split, clawback, advance deduction), the bot, WhatsApp and Telegram.
- Text-message login codes. Codes go by email only.

## Notes for whoever maintains it

- All rules (90/30/60 days, limits) are constants at the top of `app.py`.
- Interface texts are in `i18n.py`; English is the key, a missing translation falls back to English.
- SQLite is enough for this number of users. Moving to Postgres later means replacing the four helpers `db/q/q1/ex`.
- The consent text and the hosting location should be checked by counsel before real personal data goes in.
