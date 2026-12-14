"""OP partner / sales platform - Phase 1 (see PRD v1, 14 Dec 2026).
Flask + SQLite. One process, one data folder. See README.md."""
import os, re, io, csv, json, calendar, zipfile, secrets, sqlite3, smtplib, datetime as dt
from email.message import EmailMessage
from functools import wraps
from flask import (Flask, g, request, session, redirect, url_for, render_template,
                   abort, send_from_directory, send_file, flash)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from i18n import T, LANGS, RTL

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_DIR", os.path.join(BASE, "data"))
UP = os.path.join(DATA, "uploads")
os.makedirs(UP, exist_ok=True)
SITE = os.environ.get("SITE_NAME", "OP Partner")
DEV = os.environ.get("DEV_SHOW_CODE") == "1"       # never set in production

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=1024 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "1") == "1",
                  PERMANENT_SESSION_LIFETIME=dt.timedelta(hours=12))

ROLES = ["admin", "coordinator", "employee", "seller", "specialist", "partner"]
ROLE_NAMES = {"admin": "Management", "coordinator": "Coordinator", "employee": "Salaried sales employee",
              "seller": "Commission seller or referrer", "specialist": "Young specialist with advance",
              "partner": "Partner"}
RATE_GROUPS = ["seller", "referrer", "employee"]
# Names set by the owner on 14 Dec 2026 (R-88). RENAMED maps the earlier names, for data entered before that.
PRODUCTS = ["White-label AI", "White-label Legal AI", "AI Content Signer", "OP Inference", "OP Capture SDK", "Bokamo Social Media", "Bokamo Phone"]
# "StickyCapture" was never a product of its own: it was OP Capture SDK, misheard. Its place in the list goes to OP Inference.
RENAMED = {"Counselina": "White-label Legal AI", "StickyCapture": "OP Capture SDK", "Original Pictures": "Bokamo Social Media"}
INFO_ONLY = ("Bokamo Social Media", "Bokamo Phone")     # shown with their files only: no customers are registered for them (Policy 1.4)
# slug, colour and icon (24x24 stroke paths) of each product, used by the product pages
PRODUCT_META = {
    "White-label AI": ("white-label-ai", "#5b5bd6", '<path d="M12 3 3 8l9 5 9-5-9-5Z"/><path d="m3 13 9 5 9-5"/>'),
    "White-label Legal AI": ("white-label-legal-ai", "#0f9d8a", '<path d="M12 4v16M7 20h10M5 8h14"/><path d="M5 8l-2.5 6a3 3 0 0 0 5 0L5 8Zm14 0-2.5 6a3 3 0 0 0 5 0L19 8Z"/>'),
    "AI Content Signer": ("ai-content-signer", "#0b1826", '<path d="M12 3l2.5 2 3.2-.2.8 3.1 2.5 2-1.5 2.8.4 3.2-3 .9-1.7 2.7-3.2-1-3.2 1-1.7-2.7-3-.9.4-3.2L2.9 9.9l2.5-2 .8-3.1 3.2.2L12 3Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>'),
    "OP Inference": ("op-inference", "#e5484d", '<rect x="7" y="7" width="10" height="10" rx="2"/><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>'),
    "OP Capture SDK": ("op-capture-sdk", "#2f7a96", '<path d="M4 8h3l2-3h6l2 3h3v11H4V8Z"/><circle cx="12" cy="13" r="3.5"/>'),
    "Bokamo Social Media": ("bokamo-social-media", "#4aa3c7", '<circle cx="6" cy="12" r="2.5"/><circle cx="17" cy="6" r="2.5"/><circle cx="17" cy="18" r="2.5"/><path d="m8.2 10.8 6.6-3.6M8.2 13.2l6.6 3.6"/>'),
    "Bokamo Phone": ("bokamo-phone", "#7c5cc4", '<rect x="7" y="3" width="10" height="18" rx="2.5"/><path d="M11 18h2"/>'),
}
SLUGS = {v[0]: k for k, v in PRODUCT_META.items()}
PACK = ["Introduction", "Video", "Questions and answers", "Product demo", "Price list", "Reference customer"]  # Policy 12.2
CATEGORIES = ["Introduction", "Video", "Questions and answers", "Product demo", "Sales presentation", "Price list",
              "Reference customer", "Certificate",
              "Contract draft", "Policy", "Other"]
AUDIENCES = ["Sales", "Partners", "End users"]
STAGES = ["Introduced", "Meeting held", "Demo or price offer", "Contract negotiation", "Signed", "Paid"]
STATUSES = ["pending", "approved", "company", "rejected", "released", "archived"]
# R-86: what management may archive (hide everywhere, keep on record, restore later): kind -> (table, column shown as its name)
ARCHIVABLE = {"file": ("library", "title"), "customer": ("customers", "company"), "project": ("projects", "name"),
              "document": ("documents", "title"), "payment": ("payments", "amount")}
DELETABLE = ("file", "document", "project")       # these can also be deleted for good; customers and payments carry commission records and are only archived
REPORT_KINDS = ["Contact", "Meeting", "Demo", "Price offer", "Contract negotiation"]
DOC_KINDS = ["Signed contract", "Draft", "Amendment", "Company document", "Commission statement"]
# A partner's status page has four sections, each with its own items (R-56)
SECTIONS = [("Contract", ["Draft sent", "Partner signed", "We signed", "Signed file on record"]),
            ("Payment", ["Upfront invoice issued", "Upfront payment received", "Next payment due"]),
            ("Administrative", ["Partner company registered", "App Store account", "Google Play account",
                                "Stripe connected", "Logo and brand name received"]),
            ("Technical", ["Build", "Testing", "Submitted to stores", "Store approval", "Launch"])]
OLD_STEP_SECTION = {"Contract signed": "Contract", "Payment received": "Payment", "Set-up": "Administrative",
                    "Payment connection (Stripe)": "Administrative"}        # projects made before v0.3.0
GROUPS = [("admin", "Management"), ("coordinator", "Coordinator"), ("employee", "Our sales staff"),
          ("seller", "Commission sellers"), ("specialist", "Specialists"), ("partner", "Partners")]
STEP_STATUS = ["Not started", "In progress", "Done"]
MARKET_STATUS = ["Open", "In negotiation", "Sold"]
OWN_DAYS, EXT_DAYS, HOLD_DAYS, MAX_NO_MEETING, REREG_WAIT = 90, 30, 60, 30, 30
ADVANCE_MAX, ADVANCE_MONTHS, CLOSING_MONTH = 1000, 3, 6           # Policy section 9
WINDOW_MONTHS, DISPUTE_DAYS, APPEAL_DAYS, HOLD_EXTRA = 24, 5, 10, 30  # Policy 2 (Commission Window), 5.13, 6.6
OUTCOMES = ["owner", "claimant", "shared"]                         # result of an ownership dispute
OUTCOME_NAMES = {"owner": "Stays with the current owner", "claimant": "Goes to the person who raised it", "shared": "Shared in equal parts"}
CHECKS = ["Not already on the candidate list", "Sanctions check done", "No conflict of interest, or it is recorded",   # Tools SN-05, form part E
          "Contract type chosen and Key Terms filled in", "Contract signed by both sides, with the Policy attached",
          "Tax forms collected, if required", "Data room access limited to the products in the contract",
          "Register access given and explained", "Welcome call held"]
MUST_CHECK = "Sanctions check done"                               # access is not opened without it

SCHEMA = """
create table if not exists users(id integer primary key, email text unique, name text, pw_hash text,
 role text, rate_group text, lang text default 'en', active integer default 0, status text default 'invited',
 contract_type text, products text default '', address text, country text, bank text, tax text, phone text,
 invite_token text, introduced_by integer, start_date text, end_date text, consent_ts text,
 otp_hash text, otp_exp text, otp_tries integer default 0, fails integer default 0, lock_until text, created text);
create table if not exists audit(id integer primary key, ts text, user_id integer, action text, detail text);
create table if not exists library(id integer primary key, title text, product text, category text, audience text,
 language text, internal integer default 0, filename text, stored text, current integer default 1,
 replaces integer, ts text, uploaded_by integer);
create table if not exists rates(id integer primary key, rate_group text, one_time real, recurring real,
 effective text, note text, changed_by integer, ts text);
create table if not exists documents(id integer primary key, owner_id integer, title text, kind text,
 filename text, stored text, ts text, uploaded_by integer);
create table if not exists customers(id integer primary key, ts text, seller_id integer, company text, norm text,
 contact text, product text, market text, source text, status text default 'pending', stage text default 'Introduced',
 owner_until text, extensions integer default 0, rate_one real, rate_rec real, rate_group text,
 next_followup text, released_on text, decided_by integer);
create table if not exists notes(id integer primary key, customer_id integer, ts text, user_id integer, text text);
create table if not exists reports(id integer primary key, ts text, user_id integer, customer_id integer,
 kind text, result text, next_step text);
create table if not exists projects(id integer primary key, name text, customer_id integer, partner_id integer, ts text,
 product text, requests text);
create table if not exists steps(id integer primary key, project_id integer, idx integer, name text,
 status text default 'Not started', date text, note text, updated text, section text);
create table if not exists payments(id integer primary key, customer_id integer, amount real, currency text,
 date text, kind text, recorded_by integer, ts text);
create table if not exists markets(country text primary key, status text, customer_id integer, hold_until text, note text);
create table if not exists meta(k text primary key, v text);
create table if not exists advances(id integer primary key, user_id integer, month integer, gate_met integer, note text,
 decided_by integer, decided_ts text, approved_by integer, approved_ts text, amount real, paid_date text, unique(user_id, month));
create table if not exists disputes(id integer primary key, customer_id integer, opened_by integer, owner_before integer, ts text,
 text text, due text, outcome text, reasons text, decided_by integer, decided_ts text, appeal_due text, appeal_by integer,
 appeal_text text, appeal_ts text, final_outcome text, final_reasons text, final_by integer, final_ts text);
"""

# ---------- helpers ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(os.path.join(DATA, "site.db"))
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def _close(e):
    d = g.pop("db", None)
    if d: d.close()

def q(sql, *a): return db().execute(sql, a).fetchall()
def q1(sql, *a): return db().execute(sql, a).fetchone()
def ex(sql, *a):
    c = db().execute(sql, a); db().commit(); return c.lastrowid

def now(): return dt.datetime.utcnow().replace(microsecond=0).isoformat()
def today(): return dt.date.today().isoformat()
def plus(days, start=None):
    d = dt.date.fromisoformat((start or today())[:10]); return (d + dt.timedelta(days=days)).isoformat()

def biz_plus(n, start=None):
    """n business days later (Monday to Friday)."""
    d = dt.date.fromisoformat((start or today())[:10])
    while n > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5: n -= 1
    return d.isoformat()

def init_db():
    with app.app_context():
        db().executescript(SCHEMA)
        def add_col(table, col):                                   # databases made by earlier versions
            if col not in [r[1] for r in db().execute(f"pragma table_info({table})")]:
                db().execute(f"alter table {table} add column {col} text")
        add_col("projects", "product"); add_col("projects", "requests"); add_col("steps", "section")
        for col in ("country", "website", "contact_role", "first_contact", "decision_note", "role", "stage_ts"): add_col("customers", col)
        add_col("payments", "refunded"); add_col("library", "customer_ready"); add_col("users", "closed_on")
        for col in ("partner_id", "share", "share_note", "rereg_ok"): add_col("customers", col)          # v0.6.0
        for col in ("checks", "notice_start", "last_day", "max_idle"): add_col("users", col)
        add_col("markets", "extended")
        for tb in ("library", "customers", "projects", "documents", "payments"): add_col(tb, "archived")   # v0.7.0
        add_col("customers", "prev_status"); add_col("library", "link")
        for was, is_now in RENAMED.items():                             # v0.9.0: products renamed by the owner
            for tb in ("customers", "library", "projects"): db().execute(f"update {tb} set product=? where product=?", (is_now, was))
            for u in db().execute("select id,products from users where products like ?", ("%" + was + "%",)).fetchall():
                db().execute("update users set products=? where id=?", (",".join(is_now if p == was else p for p in u["products"].split(",")), u["id"]))
        for r in db().execute("select id,name from steps where section is null").fetchall():
            db().execute("update steps set section=? where id=?", (OLD_STEP_SECTION.get(r["name"], "Technical"), r["id"]))
        db().commit()
        if not q1("select 1 from rates"):
            for grp, a, b in (("seller", 15, 7), ("referrer", 7.5, 3.5), ("employee", 7.5, 3.5)):
                ex("insert into rates(rate_group,one_time,recurring,effective,note,ts) values(?,?,?,?,?,?)",
                   grp, a, b, today(), "Initial schedule (SN-01 Schedule A)", now())
        if not q1("select 1 from markets"):
            ex("insert into markets(country,status,note) values('Canada','Sold','Existing partner contract')")

def lang():
    # the language chosen in this browser comes first, so it survives even when the test site resets its data (R-81)
    l = session.get("lang") or (g.user["lang"] if getattr(g, "user", None) else None) or "en"
    return l if l in LANGS else "en"

def t(s, **kw):
    out = T.get(lang(), {}).get(s, s)
    return out.format(**kw) if kw else out

def audit(action, detail=""):
    uid = g.user["id"] if getattr(g, "user", None) else None
    ex("insert into audit(ts,user_id,action,detail) values(?,?,?,?)", now(), uid, action, str(detail)[:500])

def send_mail(to, subject, body):
    host = os.environ.get("SMTP_HOST")
    if not host:
        app.logger.warning("MAIL (no SMTP configured) to=%s subject=%s\n%s", to, subject, body); return False
    m = EmailMessage(); m["From"] = os.environ.get("SMTP_FROM", "no-reply@localhost"); m["To"] = to
    m["Subject"] = subject; m.set_content(body)
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=20) as s:
        s.starttls()
        if os.environ.get("SMTP_USER"): s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASS", ""))
        s.send_message(m)
    return True

def csrf():
    if "csrf" not in session: session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]

def staff(): return g.user and g.user["role"] in ("admin", "coordinator")
def admin(): return g.user and g.user["role"] == "admin"
def sells(): return g.user and g.user["role"] in ("employee", "seller", "specialist")

def need(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if not g.user: return redirect(url_for("login"))
            if roles and g.user["role"] not in roles: abort(403)
            return f(*a, **k)
        return w
    return deco

def save_file(fs):
    name = secure_filename(fs.filename or "") or "file"
    stored = secrets.token_hex(12) + "_" + name
    fs.save(os.path.join(UP, stored)); return name, stored

def norm_company(s):
    s = re.sub(r"\b(gmbh|inc|ltd|llc|ag|co|corp|limited|company|fze|fzco|sarl|bv)\b\.?", " ", s.lower())
    return re.sub(r"[\W_]+", "", s)

def mine_sql(uid): return "(c.seller_id=%d or ifnull(c.partner_id,'')='%d')" % (uid, uid)     # own customers, and shared ones (Policy 5.12)

def share_of(c, uid):
    """Part of the commission on this customer that belongs to this person."""
    if not c["partner_id"]: return 1.0 if c["seller_id"] == uid else 0.0
    first = float(c["share"] or 50)
    return first / 100 if c["seller_id"] == uid else (100 - first) / 100 if int(c["partner_id"]) == uid else 0.0

def window_end(cid):
    """End of the Commission Window: 24 months from the first payment received (Policy 2). None before any payment."""
    f = q1("select min(date) d from payments where customer_id=? and archived is null", cid)["d"]
    if not f: return None
    d = dt.date.fromisoformat(f[:10]); y, m = divmod(d.month - 1 + WINDOW_MONTHS, 12); y += d.year; m += 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1])).isoformat()

def commission(p, c, uid=None):
    """Indicative commission on one payment -> (amount, part, outside). Nothing on a refunded payment (8.6) or on cash
    received after the Commission Window (7.2, 7.6). For a shared deal, uid gets only their part (5.12)."""
    part = 1.0 if uid is None else share_of(c, uid)
    end = window_end(p["customer_id"]); outside = bool(end and p["date"] >= end)
    rate = (c["rate_one"] if p["kind"] == "One-time" else c["rate_rec"]) or 0
    return (0.0 if p["refunded"] or outside else p["amount"] * rate / 100 * part), part, outside

def current_rate(group, day=None):
    return q1("select * from rates where rate_group=? and effective<=? order by effective desc,id desc limit 1", group, (day or today())[:10])

def sweep():
    """Daily: release expired ownership, free expired market holds."""
    if (q1("select v from meta where k='sweep'") or {"v": ""})["v"] == today(): return
    for c in q("select id,market,product from customers where status='approved' and owner_until<? "
               "and stage not in ('Signed','Paid')", today()):
        ex("update customers set status='released', released_on=? where id=?", today(), c["id"])
    ex("update markets set status='Open', customer_id=null, hold_until=null "
       "where status='In negotiation' and hold_until is not null and hold_until<?", today())
    ex("insert into meta(k,v) values('sweep',?) on conflict(k) do update set v=excluded.v", today())

@app.before_request
def _before():
    g.user = None
    if session.get("uid"):
        g.user = q1("select * from users where id=? and active=1", session["uid"])
        if not g.user: session.clear()
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        # stale page (for example after the browser's back button): reload it instead of showing an error
        flash(t("The page was out of date. Please try again."))
        return redirect(request.path)
    sweep()

@app.context_processor
def _ctx():
    u = g.user; nav = []          # nav: (label, url); url None = a heading inside the menu
    if u:
        nav = [("Home", url_for("home")), ("Library", url_for("library"))]
        if staff():
            nav += [("People", None)] + [(label, url_for("group", role=role)) for role, label in GROUPS] + [("", None)]
        elif u["role"] == "partner": nav += [("My contracts", url_for("documents"))]
        else: nav += [("My work", url_for("me"))]
        if u["role"] != "partner": nav += [("Prices and commissions", url_for("rates"))]
        nav += [("Account", url_for("account"))]
    return dict(t=t, user=u, lang=lang(), rtl=lang() in RTL, csrf=csrf, nav=nav, staff=staff(), admin=admin(),
                sells=sells(), SITE=SITE, PM=PRODUCT_META, GROUP_NAMES=dict(GROUPS), INFO_ONLY=INFO_ONLY, LANGS=LANGS, today=today(), ROLE_NAMES=ROLE_NAMES)

@app.after_request
def _after(resp):
    # keep ISO dates readable in right-to-left pages
    if lang() in RTL and resp.mimetype == "text/html" and not resp.direct_passthrough:
        resp.set_data(re.sub(r'(?<![\w"=/-])(\d{4}-\d{2}-\d{2}|\d+ / \d+)(?![\w"-])', r'<bdi dir="ltr">\1</bdi>', resp.get_data(as_text=True)))
    resp.headers["X-Frame-Options"] = "DENY"; resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp

# ---------- login ----------
@app.route("/lang/<code>")
def set_lang(code):
    if code in LANGS:
        session["lang"] = code
        if g.user: ex("update users set lang=? where id=?", code, g.user["id"])
    return redirect(request.referrer or url_for("home"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        u = q1("select * from users where email=? and active=1", email)
        if u and u["lock_until"] and u["lock_until"] > now():
            flash(t("Too many attempts. Try again in 15 minutes.")); return redirect(url_for("login"))
        pw = request.form.get("password", "")     # a password pasted from a message often carries a space or line break at the end (R-84)
        if u and u["pw_hash"] and (check_password_hash(u["pw_hash"], pw) or (pw != pw.strip() and check_password_hash(u["pw_hash"], pw.strip()))):
            code = f"{secrets.randbelow(10**6):06d}"
            ex("update users set otp_hash=?,otp_exp=?,otp_tries=0,fails=0 where id=?", generate_password_hash(code),
               (dt.datetime.utcnow() + dt.timedelta(minutes=10)).isoformat(), u["id"])
            send_mail(u["email"], f"{SITE}: login code", f"Your login code is {code}. It is valid for 10 minutes.")
            keep = {k: session[k] for k in ("lang", "csrf") if k in session}
            session.clear(); session.update(keep); session["pending"] = u["id"]
            if DEV: session["dev_code"] = code      # test sites only: the code is filled in on the next page
            return redirect(url_for("verify"))
        if u:
            f = u["fails"] + 1
            ex("update users set fails=?, lock_until=? where id=?", f,
               (dt.datetime.utcnow() + dt.timedelta(minutes=15)).isoformat() if f >= 5 else None, u["id"])
        flash(t("Wrong email or password."))
    return render_template("login.html")

@app.route("/verify", methods=["GET", "POST"])
def verify():
    uid = session.get("pending")
    if not uid: return redirect(url_for("login"))
    if request.method == "POST":
        u = q1("select * from users where id=? and active=1", uid)
        ok = (u and u["otp_hash"] and u["otp_tries"] < 5 and u["otp_exp"] > dt.datetime.utcnow().isoformat()
              and check_password_hash(u["otp_hash"], request.form.get("code", "").strip()))
        if ok:
            ex("update users set otp_hash=null where id=?", uid)
            session.pop("pending"); session.pop("dev_code", None); session["uid"] = uid; session.permanent = True
            g.user = u; audit("login"); return redirect(url_for("home"))
        if u: ex("update users set otp_tries=otp_tries+1 where id=?", uid)
        flash(t("Wrong or expired code."))
    return render_template("verify.html", dev_code=session.get("dev_code", "") if DEV else "")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.route("/account", methods=["GET", "POST"])
@need()
def account():
    if request.method == "POST":
        p = request.form.get("password", "")
        if len(p) < 10: flash(t("Password must have at least 10 characters."))
        else:
            ex("update users set pw_hash=? where id=?", generate_password_hash(p), g.user["id"])
            audit("password changed"); flash(t("Saved."))
    return render_template("account.html")

# ---------- home ----------
@app.route("/")
@need()
def home():
    u = g.user; d = {}
    if u["role"] != "partner":
        own = "" if staff() else " and " + mine_sql(u["id"])
        d["due"] = q("select c.*,u.name seller from customers c join users u on u.id=c.seller_id where c.status in "
                     "('approved','company') and c.stage not in ('Paid') and c.next_followup is not null and "
                     "c.next_followup<=?" + own + " order by c.next_followup", today())
        d["expiring"] = q("select c.*,u.name seller from customers c join users u on u.id=c.seller_id where "
                          "c.status='approved' and c.stage not in ('Signed','Paid') and c.owner_until<=?" + own +
                          " order by c.owner_until", plus(10))
    if staff():
        d["pending"] = q("select c.*,u.name seller from customers c join users u on u.id=c.seller_id "
                         "where c.status='pending' order by c.ts")
        d["onboard"] = q("select * from users where status in ('submitted','awaiting_signature') order by created")
    d["projects"] = visible_projects()
    d["products"] = [product_card(p) for p in my_products()]
    return render_template("home.html", **d)

# ---------- products (the main way to find things) ----------
def my_products():
    if staff(): return PRODUCTS
    mine = {p.strip() for p in (g.user["products"] or "").split(",") if p.strip()}
    if g.user["role"] == "partner": mine = {r["product"] for r in visible_projects() if r["product"]}
    return [p for p in PRODUCTS if p in mine]

FORMATS = ["PDF", "PowerPoint", "Video", "Video link", "Word and Excel", "Other files"]       # groups of the "OP Data" tab, as the owner named them
_EXT = {"pdf": "PDF"}
_EXT.update({e: "PowerPoint" for e in ("ppt", "pptx", "pps", "ppsx", "key", "odp")})
_EXT.update({e: "Video" for e in ("mp4", "mov", "webm", "m4v", "avi", "mkv")})
_EXT.update({e: "Word and Excel" for e in ("doc", "docx", "rtf", "odt", "pages", "xls", "xlsx", "csv", "ods", "numbers")})
def file_format(filename): return _EXT.get((filename or "").rsplit(".", 1)[-1].lower(), "Other files")
def item_format(r): return "Video link" if r["link"] else file_format(r["filename"])      # an item is a file, or a link to a video

def product_customers(name):
    base = "select c.*,u.name seller from customers c join users u on u.id=c.seller_id where c.product=?"
    if g.user["role"] == "partner": return []
    return q(base + " order by c.ts desc", name) if staff() else q(base + " and " + mine_sql(g.user["id"]) + " order by c.ts desc", name)

def product_card(name):
    slug, color, icon = PRODUCT_META[name]
    return dict(name=name, slug=slug, color=color, icon=icon,
                customers=len([c for c in product_customers(name) if c["status"] in ("pending", "approved", "company")]),
                projects=len([r for r in visible_projects() if r["product"] == name]),
                nfiles=len([r for r in q("select * from library where current=1 and product=?", name) if lib_visible(r)]))

@app.route("/product/<slug>", methods=["GET", "POST"])
@need()
def product(slug):
    """One product, two plain views (R-55): still in negotiation, and signed partners."""
    name = SLUGS.get(slug)
    if not name or name not in my_products(): abort(404)
    if request.method == "POST":          # R-80: a contract signed before this site existed is entered straight as a signed partner
        if not staff(): abort(403)
        fm = request.form; company = fm.get("company", "").strip(); n = norm_company(company)
        mk = fm.get("market", "").strip() if name == "White-label AI" else ""
        if not n: flash(t("Company and product are required."))
        elif q1("select 1 from customers where norm=? and product=? and status in ('pending','approved','company')", n, name):
            flash(t("This company is already on record for this product."))
        else:
            day = fm.get("signed_on") or today()
            cid = ex("insert into customers(ts,seller_id,company,norm,contact,product,market,source,status,stage,stage_ts,rate_one,rate_rec,"
                     "rate_group,role,country,decided_by,decision_note) values(?,?,?,?,?,?,?,?,'company','Signed',?,0,0,'referrer','seller',?,?,?)",
                     now(), g.user["id"], company, n, fm.get("contact", ""), name, mk, "Signed before the platform", day, fm.get("country", ""),
                     g.user["id"], "Existing contract, signed on %s. No commission." % day)
            if mk:
                ex("insert into markets(country,status,customer_id,note) values(?,'Sold',?,'Existing partner contract') on conflict(country) do update set "
                   "status='Sold',customer_id=excluded.customer_id,hold_until=null", mk, cid)
            pid = ex("insert into projects(name,customer_id,partner_id,ts,product) values(?,?,?,?,?)", company, cid, None, now(), name)
            new_steps(pid); audit("existing signed partner added", f"{company} ({name})")
            return redirect(url_for("project", i=pid))
        return redirect(url_for("product", slug=slug, view="signed"))
    partner = g.user["role"] == "partner"
    first = "docs" if name in INFO_ONLY else "signed" if partner else "negotiation"
    view = request.args.get("view", first)
    if view not in ("negotiation", "signed", "docs") or (partner and view == "negotiation"): view = first
    # R-87: the "Documents" tab holds every file of the product (the place of opdata.cc), filtered by audience and by format.
    # Files in the language of the site come first; the rest follow under "In other languages".
    files = [r for r in q("select * from library where current=1 and product=? order by category,ts desc", name) if lib_visible(r)]
    auds = [a for a in AUDIENCES if staff() or any(r["audience"] == a for r in files)]
    aud = request.args.get("aud", ""); fmt = request.args.get("fmt", "")
    fmts = FORMATS
    lib = [dict(r, fmt=item_format(r)) for r in files if (aud not in auds or r["audience"] == aud)]
    lib = [r for r in lib if fmt not in fmts or r["fmt"] == fmt]
    custs = [c for c in product_customers(name) if c["status"] in ("pending", "approved", "company")]
    projs = {r["customer_id"]: r for r in visible_projects() if r["product"] == name and r["customer_id"]}
    d = dict(card=product_card(name), view=view, partner=partner, auds=auds, aud=aud if aud in auds else "", fmts=fmts, fmt=fmt if fmt in fmts else "",
             lib=[r for r in lib if r["language"] == lang()], lib_other=[r for r in lib if r["language"] != lang()],
             pack=[(c, any(r["category"] == c and r["audience"] in ("Sales", "End users") for r in files)) for c in PACK],
             custs=[], stages=[], signed=[], markets=[])
    if view == "docs": pass
    elif view == "negotiation":
        d["custs"] = [c for c in custs if c["stage"] not in ("Signed", "Paid")]
        live = [c for c in d["custs"] if c["status"] != "pending"]
        d["stages"] = [(st, len([c for c in live if c["stage"] == st])) for st in STAGES[:4]]
    else:
        seen = set()
        for r in visible_projects():
            if r["product"] != name: continue
            seen.add(r["customer_id"])
            d["signed"].append(dict(project=r["id"], name=r["company"] or r["name"], who=r["partner"] or "", **progress(r["id"])))
        for c in custs:                                   # signed, but no status page yet
            if c["stage"] in ("Signed", "Paid") and c["id"] not in seen:
                d["signed"].append(dict(project=None, customer=c["id"], name=c["company"], who=c["seller"], done=0, total=0, now=None))
        if name == "White-label AI" and not partner:
            d["markets"] = [dict(r, project=projs[r["customer_id"]]["id"] if r["customer_id"] in projs else None)
                            for r in q("select * from markets order by country")]
    return render_template("product.html", **d)

def progress(pid):
    st = q("select status,name from steps where project_id=? order by idx", pid)
    return dict(done=len([x for x in st if x["status"] == "Done"]), total=len(st),
                now=next((x["name"] for x in st if x["status"] == "In progress"), None))

# ---------- advance of a young specialist (Policy section 9, R-65) ----------
def advance_view(u):
    """Months 1 to 3 with gate figures, the coordinator's decision, management's approval and payment; totals; closing date."""
    if u["role"] != "specialist" or not u["start_date"]: return None
    gs = {x["month"]: x for x in gates(u)}
    recs = {r["month"]: r for r in q("select * from advances where user_id=?", u["id"])}
    months = [dict(gs[m], rec=recs.get(m)) for m in range(1, ADVANCE_MONTHS + 1)]
    paid = sum(r["amount"] or 0 for r in recs.values() if r["paid_date"])
    earned = sum(commission(p, p, u["id"])[0] for p in q("select p.*,c.rate_one,c.rate_rec,c.seller_id,c.partner_id,c.share from payments p "
                 "join customers c on c.id=p.customer_id where p.archived is null and " + mine_sql(u["id"])))
    closing = add_months(dt.date.fromisoformat(u["start_date"]), CLOSING_MONTH).isoformat()
    return dict(months=months, paid=paid, earned=earned, open=max(0.0, paid - earned), closing=closing, closed=u["closed_on"],
                unsigned=q1("select count(*) n from customers where seller_id=? and status='approved' and stage not in ('Signed','Paid')", u["id"])["n"])

@app.route("/people/<int:i>/advance", methods=["POST"])
@need("admin", "coordinator")
def advance(i):
    u = q1("select * from users where id=? and role='specialist'", i)
    if not u: abort(404)
    fm = request.form; a = fm.get("action"); m = int(fm.get("month") or 0)
    view = advance_view(u); info = next((x for x in (view["months"] if view else []) if x["month"] == m), None)
    rec = info["rec"] if info else None
    if a == "decide" and info and info["over"] and not (rec and rec["approved_ts"]):
        met = 1 if fm.get("gate") == "met" else 0
        ex("insert into advances(user_id,month,gate_met,note,decided_by,decided_ts) values(?,?,?,?,?,?) on conflict(user_id,month) do update set "
           "gate_met=excluded.gate_met,note=excluded.note,decided_by=excluded.decided_by,decided_ts=excluded.decided_ts",
           i, m, met, fm.get("note", "").strip(), g.user["id"], now())
        audit("advance gate decided", f'{u["email"]} month {m}: {"met" if met else "not met"}')
    elif a == "pay" and admin() and rec and rec["gate_met"] and not rec["paid_date"]:
        amount = min(float(fm.get("amount") or 0), ADVANCE_MAX)
        if amount <= 0: flash(t("Please enter the amount."))
        else:
            ex("update advances set approved_by=?,approved_ts=?,amount=?,paid_date=? where id=?", g.user["id"], now(), amount, fm.get("date") or today(), rec["id"])
            audit("advance approved and paid", f'{u["email"]} month {m}: {amount}')
    elif a == "close" and admin() and view and not u["closed_on"] and view["closing"] <= today():
        if view["open"] > 0:              # 9.8(b): unsigned customers are released; the open balance is forgiven
            ex("update customers set status='released',released_on=? where seller_id=? and status='approved' and stage not in ('Signed','Paid')", today(), i)
        ex("update users set closed_on=? where id=?", today(), i)
        audit("advance file closed", f'{u["email"]}: open balance {view["open"]:.2f}')
    else: flash(t("This step is not possible yet."))
    return redirect(url_for("person", i=i))

# ---------- weekly summary for management (coordinator's job description, R-74) ----------
@app.route("/summary")
@need("admin", "coordinator")
def summary():
    since = plus(-7); base = "select c.*,u.name seller from customers c join users u on u.id=c.seller_id where c.status!='archived' and "
    quiet = []
    for u in q("select * from users where active=1 and role in ('employee','seller','specialist') order by name"):
        last = q1("select max(date(ts)) d from reports where user_id=?", u["id"])["d"]
        limit = plus(-14) if u["role"] == "seller" else since         # commission-only sellers: two weeks
        if not last or last < limit: quiet.append(dict(id=u["id"], name=u["name"], role=u["role"], last=last))
    return render_template("summary.html", since=since, quiet=quiet,
        disputes=[d for d in my_disputes() if d["state"] != "closed"],
        leaving=q("select * from users where active=1 and role='employee' and last_day is not null and last_day<=? order by last_day", plus(14)),
        new=q(base + "date(c.ts)>=? order by c.ts desc", since),
        signed=q(base + "c.stage in ('Signed','Paid') and date(c.stage_ts)>=? order by c.stage_ts desc", since),
        pending=q(base + "c.status='pending' order by c.ts"),
        ending=q(base + "c.status='approved' and c.stage not in ('Signed','Paid') and c.owner_until<=? order by c.owner_until", plus(10)),
        pays=q("select p.*,c.company from payments p join customers c on c.id=p.customer_id where p.archived is null and p.date>=? order by p.date desc", since),
        stuck=q("select s.name,s.updated,s.note,p.id pid,p.name pname from steps s join projects p on p.id=s.project_id "
                "where p.archived is null and s.status='In progress' and date(s.updated)<=? order by s.updated", plus(-14)))

# ---------- search (R-58) ----------
PRODUCT_WORDS = {"White-label AI": ("whitelabel", "وایت لیبل", "وایت‌لیبل"),
                 "White-label Legal AI": ("counselina", "legal", "کانسلینا", "لیگال", "حقوقی", "وایت لیبل لیگال"),
                 "AI Content Signer": ("ai signer", "ساینر", "امضای محتوا"), "OP Inference": ("inference", "اینفرنس", "اوپی اینفرنس"),
                 "OP Capture SDK": ("sdk", "اس دی کی", "کپچر"), "Bokamo Social Media": ("bokamo", "social", "بوکامو", "سوشال مدیا", "سوشال"),
                 "Bokamo Phone": ("bokamo", "phone", "بوکامو", "بوکامو فون", "بوکاموفون", "گوشی")}

def fold(text):
    """For matching only: lower case, no spaces, hyphens or half-spaces, Arabic and Persian letter forms made equal."""
    return re.sub(r"[\W_]+", "", (text or "").lower().replace("ي", "ی").replace("ك", "ک"))

@app.route("/search")
@need()
def search():
    term = request.args.get("q", "").strip(); d = dict(term=term, custs=[], people=[], projs=[], files=[], products=[], free=None)
    if len(term) >= 2:
        low = fold(term); role = g.user["role"]; hit = lambda *parts: low in fold(" ".join(x or "" for x in parts))
        # a product can be typed in any spelling or in Persian ("white label", "وایت لیبل"): its own words are added to what is searched
        also = lambda prod: (prod or "") + " " + " ".join(PRODUCT_WORDS.get(prod, ()))
        d["products"] = [product_card(p) for p in my_products() if hit(also(p))]
        if role != "partner":
            base = "select c.*,u.name seller from customers c join users u on u.id=c.seller_id"
            base += " where c.status!='archived'"
            rows = q(base) if staff() else q(base + " and " + mine_sql(g.user["id"]))
            d["custs"] = [c for c in rows if hit(c["company"], c["contact"], c["market"], c["country"], also(c["product"]))][:30]
        if staff():
            d["people"] = [u for u in q("select * from users") if hit(u["name"], u["email"])][:30]
        d["projs"] = [p for p in visible_projects() if hit(p["name"], p["company"], p["partner"], also(p["product"]))][:30]
        d["files"] = [r for r in q("select * from library where current=1 order by ts desc") if lib_visible(r) and hit(r["title"], also(r["product"]), r["category"], t(r["category"]))][:30]
        if sells() and len(term) >= 3:        # Policy 5.14: is this customer free? Exact company name only; never names the owner
            taken = q("select c.product,c.status from customers c where c.norm=? and not " + mine_sql(g.user["id"]) +
                      " and c.status in ('pending','approved','company')", norm_company(term))
            d["free"] = [(x["product"], "Company" if x["status"] == "company" else "owned") for x in taken]
    return render_template("search.html", **d)

# ---------- people by group (R-52) ----------
@app.route("/group/<role>")
@need("admin", "coordinator")
def group(role):
    if role not in dict(GROUPS): abort(404)
    rows = q("select * from users where role=? order by active desc,name", role)
    counts = {r["id"]: q1("select count(*) n from customers where seller_id=? and status in ('pending','approved','company')", r["id"])["n"] for r in rows}
    return render_template("group.html", role=role, rows=rows, counts=counts, ROLES=ROLES, RATE_GROUPS=RATE_GROUPS, PRODUCTS=PRODUCTS,
                           employees=q("select id,name from users where role in ('employee','coordinator') and active=1"))

@app.route("/me")
@need("employee", "seller", "specialist")
def me():
    uid = g.user["id"]
    n = lambda sql: q1(sql, uid)["n"]
    return render_template("me.html", ndis=len(my_disputes()), gates=gates(g.user) if g.user["role"] == "specialist" else None, adv=advance_view(g.user),
        nc=n("select count(*) n from customers where seller_id=? and status in ('pending','approved','company')"),
        nr=n("select count(*) n from reports where user_id=?"),
        np=n("select count(*) n from payments p join customers c on c.id=p.customer_id where c.seller_id=? and p.archived is null"),
        nd=n("select count(*) n from documents where owner_id=? and archived is null"))

# ---------- library ----------
def lib_visible(row):
    if staff(): return True
    if row["internal"] or not row["current"]: return False
    prods = [p.strip() for p in (g.user["products"] or "").split(",") if p.strip()]
    if row["product"] not in prods and row["product"] not in INFO_ONLY: return False
    if g.user["role"] == "partner": return row["audience"] in ("Partners", "End users")
    return row["audience"] in ("Sales", "End users")

@app.route("/library")
@need()
def library():
    f = {k: request.args.get(k, "") for k in ("product", "category", "language", "s")}
    rows = [r for r in q("select * from library where current=1 order by product,category,ts desc") if lib_visible(r)]
    for k in ("product", "category", "language"):
        if f[k]: rows = [r for r in rows if r[k] == f[k]]
    if f["s"]: rows = [r for r in rows if f["s"].lower() in (r["title"] + " " + r["product"]).lower()]
    return render_template("library.html", rows=rows, f=f, PRODUCTS=PRODUCTS, CATEGORIES=CATEGORIES,
                           AUDIENCES=AUDIENCES)

@app.route("/library/new", methods=["POST"])
@need("admin", "coordinator")
def library_new():
    fm = request.form; fs = request.files.get("file")
    link = fm.get("link", "").strip(); has_file = bool(fs and fs.filename)
    if not fm.get("title") or has_file == bool(link): flash(t("Give a title and either a file or a video link, not both.")); return redirect(url_for("library"))
    if link and not re.match(r"https://[\w.-]+\.[a-z]{2,}(/\S*)?$", link, re.I): flash(t("The link must start with https://")); return redirect(url_for("library"))
    if fm.get("category") == "Price list" and not admin(): abort(403)
    name, stored = save_file(fs) if has_file else (None, None)
    rep = fm.get("replaces") or None
    if rep: ex("update library set current=0 where id=?", rep)
    ex("insert into library(title,product,category,audience,language,internal,filename,stored,replaces,ts,uploaded_by,customer_ready,link)"
       " values(?,?,?,?,?,?,?,?,?,?,?,?,?)", fm["title"], fm["product"], fm["category"], fm["audience"], fm["language"],
       1 if fm.get("internal") else 0, name, stored, rep, now(), g.user["id"],
       "1" if fm.get("customer_ready") and not fm.get("internal") else None, link or None)
    audit("library upload", fm["title"]); flash(t("Saved.")); return redirect(url_for("library"))

@app.route("/library/<int:i>")
@need()
def library_get(i):
    r = q1("select * from library where id=?", i)
    if not r or not lib_visible(r): abort(404)
    if r["link"]: return redirect(r["link"])
    return send_from_directory(UP, r["stored"], download_name=r["filename"], as_attachment=False)

# ---------- rates ----------
@app.route("/rates", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def rates():
    if request.method == "POST":
        if not admin(): abort(403)
        fm = request.form
        ex("insert into rates(rate_group,one_time,recurring,effective,note,changed_by,ts) values(?,?,?,?,?,?,?)",
           fm["rate_group"], float(fm["one_time"]), float(fm["recurring"]), fm.get("effective") or today(),
           fm.get("note", ""), g.user["id"], now())
        audit("rate change", f'{fm["rate_group"]} {fm["one_time"]}/{fm["recurring"]} from {fm.get("effective")}')
        flash(t("Saved. Customers already registered keep their locked rate."))
        return redirect(url_for("rates"))
    cur = {grp: current_rate(grp) for grp in RATE_GROUPS}
    hist = q("select r.*,u.name who from rates r left join users u on u.id=r.changed_by order by r.ts desc,r.id desc")
    prices = []                                   # price lists per product (R-57), newest version of each
    for name in my_products():
        if name in INFO_ONLY: continue
        items = [r for r in q("select * from library where current=1 and product=? and category='Price list' order by ts desc", name) if lib_visible(r)]
        prices.append(dict(product_card(name), lists=items))
    return render_template("rates.html", cur=cur, hist=hist, RATE_GROUPS=RATE_GROUPS, prices=prices)

# ---------- people / onboarding ----------
@app.route("/people", methods=["GET", "POST"])
@need("admin", "coordinator")
def people():
    if request.method == "POST":
        fm = request.form; email = fm["email"].strip().lower()
        if fm["role"] not in ROLES or (fm["role"] in ("admin", "coordinator") and not admin()): abort(403)
        if q1("select 1 from users where email=?", email): flash(t("This email already exists."))
        else:
            tok = secrets.token_urlsafe(24)
            ex("insert into users(email,name,role,rate_group,lang,contract_type,products,invite_token,introduced_by,"
               "created) values(?,?,?,?,?,?,?,?,?,?)", email, fm.get("name", ""), fm["role"], fm.get("rate_group") or None,
               fm.get("lang", "en"), fm.get("contract_type", ""), ",".join(request.form.getlist("products")), tok,
               fm.get("introduced_by") or None, now())
            link = url_for("join", token=tok, _external=True)
            send_mail(email, f"{SITE}: invitation", f"You are invited to {SITE}. Complete your details here:\n{link}")
            audit("invite", email); flash(t("Invitation created. Link: {link}", link=link))
        return redirect(url_for("group", role=fm["role"]) if fm["role"] in ROLES else url_for("people"))
    return render_template("people.html", rows=q("select * from users order by active desc,role,name"), ROLES=ROLES,
                           RATE_GROUPS=RATE_GROUPS, PRODUCTS=PRODUCTS,
                           employees=q("select id,name from users where role in ('employee','coordinator') and active=1"))

@app.route("/join/<token>", methods=["GET", "POST"])
def join(token):
    u = q1("select * from users where invite_token=? and status='invited'", token)
    if not u: abort(404)
    if request.method == "POST":
        fm = request.form
        if len(fm.get("password", "")) < 10 or not fm.get("consent") or not fm.get("declare"):
            flash(t("Please fill in every field, choose a password of at least 10 characters and tick both boxes."))
        else:
            ex("update users set name=?,address=?,country=?,phone=?,bank=?,tax=?,pw_hash=?,status='submitted',"
               "consent_ts=?,invite_token=null where id=?", fm["name"], fm["address"], fm["country"], fm.get("phone", ""),
               fm["bank"], fm.get("tax", ""), generate_password_hash(fm["password"]), now(), u["id"])
            return render_template("joined.html")
    return render_template("join.html", u=u)

@app.route("/people/<int:i>", methods=["GET", "POST"])
@need("admin", "coordinator")
def person(i):
    u = q1("select * from users where id=?", i)
    if not u: abort(404)
    if request.method == "POST":
        a = request.form.get("action")
        if a == "approve" and admin() and u["status"] == "submitted":
            ex("update users set status='awaiting_signature' where id=?", i)
            audit("onboarding approved", u["email"])
            flash(t("Approved. Send the contract for signature through DocuSign, then upload the signed copy here."))
        elif a == "activate" and u["status"] == "awaiting_signature":
            if not q1("select 1 from documents where owner_id=? and kind='Signed contract' and archived is null", i):
                flash(t("Upload the signed contract first."))
            elif u["role"] in ("employee", "seller", "specialist") and MUST_CHECK not in json.loads(u["checks"] or "{}"):
                flash(t("Tick the sanctions check in the checklist first."))
            else:
                ex("update users set status='active',active=1,start_date=? where id=?", request.form.get("start") or today(), i)
                audit("activated", u["email"]); flash(t("Saved."))
        elif a == "end" and admin():
            ex("update users set status='ended',active=0,end_date=? where id=?", request.form.get("end") or today(), i)
            audit("access closed", u["email"]); flash(t("Access closed. Customers follow the Policy: signed stay, running ownership stays until it ends."))
        elif a == "checks":               # coordinator's onboarding checklist (Tools SN-05, form part E)
            old = json.loads(u["checks"] or "{}"); ticked = request.form.getlist("check")
            new = {k: old.get(k) or f'{today()} · {g.user["name"]}' for k in CHECKS if k in ticked}
            ex("update users set checks=? where id=?", json.dumps(new), i)
            audit("onboarding checklist", f'{u["email"]}: {len(new)} of {len(CHECKS)}'); flash(t("Saved."))
        elif a == "limit":                # Policy 5.9
            try: n = int(request.form.get("max_idle") or 0)
            except ValueError: n = 0
            if n < MAX_NO_MEETING: flash(t("The limit cannot be lower than 30."))
            else:
                ex("update users set max_idle=? where id=?", str(n), i); audit("limit without a meeting raised", f'{u["email"]}: {n}'); flash(t("Saved."))
        elif a == "transition" and admin() and u["role"] == "employee":     # Policy 10.2: notice period, last day, Seller rate from day one
            ex("update users set notice_start=?,last_day=?,rate_group='seller',contract_type='B + Part 2' where id=?",
               request.form.get("notice_start") or None, request.form.get("last_day") or None, i)
            audit("transition dates recorded", u["email"]); flash(t("Saved."))
        elif a == "contract_a" and admin() and u["role"] == "employee" and u["last_day"]:      # 10.2(e)
            if q1("select count(*) n from documents where owner_id=? and kind='Signed contract' and archived is null", i)["n"] < 2:
                flash(t("Upload the signed Contract A first."))
            else:
                ex("update users set role='seller',rate_group='seller',contract_type='A' where id=?", i)
                audit("continues under Contract A", u["email"]); flash(t("Saved. The customers stay with this person and running ownership continues."))
        elif a == "edit":                 # products = data room access: coordinator or management; rate group: management only
            ex("update users set products=?,lang=? where id=?", ",".join(request.form.getlist("products")), request.form.get("lang", "en"), i)
            if admin(): ex("update users set rate_group=? where id=?", request.form.get("rate_group") or None, i)
            audit("user edited", u["email"]); flash(t("Saved."))
        return redirect(url_for("person", i=i))
    audit("viewed personal and bank details", u["email"])
    return render_template("person.html", p=u, docs=q("select * from documents where owner_id=? and archived is null order by ts desc", i),
                           custs=q("select * from customers where seller_id=? and status!='archived' order by ts desc", i),
                           reps=q("select r.*,c.company from reports r left join customers c on c.id=r.customer_id where r.user_id=? order by r.ts desc limit 20", i),
                           pays=q("select p.*,c.company from payments p join customers c on c.id=p.customer_id where c.seller_id=? and p.archived is null order by p.date desc", i),
                           projs=[r for r in visible_projects() if r["partner_id"] == i], adv=advance_view(u),
                           CHECKS=CHECKS, checks=json.loads(u["checks"] or "{}"), MUST_CHECK=MUST_CHECK, limit=int(u["max_idle"] or MAX_NO_MEETING),
                           introducer=q1("select name from users where id=?", u["introduced_by"]) if u["introduced_by"] else None,
                           gates=gates(u) if u["role"] == "specialist" else None, PRODUCTS=PRODUCTS,
                           RATE_GROUPS=RATE_GROUPS, DOC_KINDS=DOC_KINDS)

def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12); return dt.date(d.year + y, m + 1, min(d.day, 28))

def gates(u):
    if not u["start_date"]: return []
    s = dt.date.fromisoformat(u["start_date"]); out = []
    pros = q1("select count(*) n from customers where seller_id=? and status='approved' and stage in "
              "('Demo or price offer','Contract negotiation','Signed','Paid')", u["id"])["n"]
    nego = q1("select count(*) n from customers where seller_id=? and status='approved' and stage in "
              "('Contract negotiation','Signed','Paid')", u["id"])["n"]
    for m in (1, 2, 3):
        a, b = add_months(s, m - 1), add_months(s, m)
        reps = q("select date(ts) d,kind from reports where user_id=? and date(ts)>=? and date(ts)<?",
                 u["id"], a.isoformat(), b.isoformat())
        weeks = [0, 0, 0, 0]
        for r in reps: weeks[min((dt.date.fromisoformat(r["d"]) - a).days // 7, 3)] += 1
        meet = sum(1 for r in reps if r["kind"] in ("Meeting", "Demo"))
        met = min(weeks) >= 20 and meet >= 4 and (m < 2 or pros >= 3) and (m < 3 or nego >= 1)
        out.append(dict(month=m, start=a.isoformat(), end=b.isoformat(), weeks=weeks, meetings=meet,
                        prospects=pros, nego=nego, met=met, over=b <= dt.date.today()))
    return out

# ---------- documents (contracts) ----------
@app.route("/documents", methods=["GET", "POST"])
@need()
def documents():
    if request.method == "POST":
        if not staff(): abort(403)
        fs = request.files.get("file"); fm = request.form
        if not fs or not fs.filename: flash(t("Title and file are required."))
        else:
            name, stored = save_file(fs)
            ex("insert into documents(owner_id,title,kind,filename,stored,ts,uploaded_by) values(?,?,?,?,?,?,?)",
               int(fm["owner_id"]), fm.get("title") or name, fm["kind"], name, stored, now(), g.user["id"])
            audit("document upload", f'{fm["kind"]} for user {fm["owner_id"]}'); flash(t("Saved."))
        return redirect(request.form.get("back") or url_for("documents"))
    if staff():
        rows = q("select d.*,u.name owner from documents d join users u on u.id=d.owner_id where d.archived is null order by d.ts desc")
    else:
        rows = q("select d.*,u.name owner from documents d join users u on u.id=d.owner_id where d.archived is null and owner_id=? "
                 "order by d.ts desc", g.user["id"])
    return render_template("documents.html", rows=rows, DOC_KINDS=DOC_KINDS,
                           users=q("select id,name,email from users order by name") if staff() else [])

@app.route("/documents/<int:i>")
@need()
def document_get(i):
    d = q1("select * from documents where id=?", i)
    if not d or not (staff() or d["owner_id"] == g.user["id"]) or (d["archived"] and not admin()): abort(404)
    audit("document opened", d["title"])
    return send_from_directory(UP, d["stored"], download_name=d["filename"], as_attachment=False)

# ---------- customers (Register) ----------
def can_see_customer(c): return staff() or share_of(c, g.user["id"]) > 0

@app.route("/customers", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def customers():
    if request.method == "POST":
        fm = request.form; n = norm_company(fm.get("company", "")); uid = g.user["id"]
        if staff() and fm.get("seller_id"): uid = int(fm["seller_id"])
        seller = q1("select * from users where id=?", uid)
        dup = q1("select * from customers where norm=? and product=? and status in ('pending','approved','company')",
                 n, fm.get("product"))
        again = q1("select 1 from customers where norm=? and product=? and seller_id=? and status='released' and "
                   "released_on>? and rereg_ok is null", n, fm.get("product"), uid, plus(-REREG_WAIT))
        limit = int(seller["max_idle"] or MAX_NO_MEETING)
        idle = q1("select count(*) n from customers where seller_id=? and status='approved' and stage='Introduced'", uid)["n"]
        mk = fm.get("market", "").strip() if fm.get("product") == "White-label AI" else ""
        mrow = q1("select * from markets where lower(country)=lower(?)", mk) if mk else None
        allowed = [p.strip() for p in (seller["products"] or "").split(",")]        # Policy 3.3: only the products named in the contract
        if not n or fm.get("product") not in PRODUCTS: flash(t("Company and product are required."))
        elif fm["product"] not in allowed: flash(t("This product is not in the contract of this person."))
        elif mrow and mrow["status"] == "Sold":
            flash(t("This market is already sold. Please pass the lead to the coordinator."))
        elif dup:
            flash(t("Already registered. Not free before {date}.", date=dup["owner_until"] or "-"))
        elif again: flash(t("You can register this customer again 30 days after it was released."))
        elif idle >= limit: flash(t("You have {n} registered customers without a meeting. Log meetings or release some first.", n=idle))
        else:
            grp = seller["rate_group"] or ("employee" if seller["role"] == "employee" else "seller")
            role = "referrer" if fm.get("role") == "referrer" else "seller"
            r = deal_rate(grp, role, today())
            ex("insert into customers(ts,seller_id,company,norm,contact,product,market,source,rate_one,rate_rec,rate_group,"
               "country,website,contact_role,first_contact,role,stage_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", now(), uid,
               fm["company"].strip(), n, fm.get("contact", ""), fm["product"], mk, fm.get("source", ""), r[0], r[1], grp,
               fm.get("country", ""), fm.get("website", ""), fm.get("contact_role", ""), fm.get("first_contact") or None, role, now())
            flash(t("Registered. The coordinator will confirm within 3 working days."))
            if mrow and mrow["status"] == "In negotiation":
                flash(t("Note: this market is under negotiation with another customer until {date}.", date=mrow["hold_until"] or "-"))
        return redirect(url_for("customers"))
    base = "select c.*,u.name seller from customers c join users u on u.id=c.seller_id"
    base += " where c.status!='archived'"
    rows = q(base + " order by c.ts desc") if staff() else q(base + " and " + mine_sql(g.user["id"]) + " order by c.ts desc")
    pf = request.args.get("product", "")
    if pf: rows = [r for r in rows if r["product"] == pf]
    return render_template("customers.html", rows=rows, PRODUCTS=PRODUCTS, pf=pf, can_sell=[p for p in my_products() if p not in INFO_ONLY], can_refer=sells() and g.user["rate_group"] != "referrer", mine=[p for p in my_products() if p not in INFO_ONLY],
                           sellers=q("select id,name,role from users where active=1 and role in ('employee','seller','specialist') order by name") if staff() else [],
                           SELLER_GROUPS=[x for x in GROUPS if x[0] in ("employee", "seller", "specialist")])

def deal_rate(group, role, day):
    """Rate for a deal (Policy 7.3): own group's rate, or the referrer rate when the person only introduced, whichever is lower."""
    own = current_rate(group, day); out = (own["one_time"], own["recurring"])
    if role == "referrer":
        ref = current_rate("referrer", day); out = (min(out[0], ref["one_time"]), min(out[1], ref["recurring"]))
    return out

@app.route("/customers/<int:i>", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def customer(i):
    c = q1("select c.*,u.name seller from customers c join users u on u.id=c.seller_id where c.id=?", i)
    if not c or not can_see_customer(c): abort(404)
    if request.method == "POST":
        fm = request.form; a = fm.get("action")
        if a == "stage" and fm.get("stage") in STAGES and c["status"] in ("approved", "company"):
            ex("update customers set stage=?,stage_ts=? where id=?", fm["stage"], now(), i)
            if c["product"] == "White-label AI" and c["market"]:
                if fm["stage"] == "Contract negotiation":
                    m = q1("select * from markets where country=?", c["market"])
                    if not m or m["status"] == "Open":
                        ex("insert into markets(country,status,customer_id,hold_until) values(?,?,?,?) on conflict(country) "
                           "do update set status=excluded.status,customer_id=excluded.customer_id,hold_until=excluded.hold_until",
                           c["market"], "In negotiation", i, plus(HOLD_DAYS))
                elif fm["stage"] in ("Signed", "Paid"):
                    ex("insert into markets(country,status,customer_id) values(?,?,?) on conflict(country) do update set "
                       "status='Sold',customer_id=excluded.customer_id,hold_until=null", c["market"], "Sold", i)
        elif a == "followup":
            ex("update customers set next_followup=? where id=?", fm.get("date") or None, i)
        elif a == "note" and fm.get("text", "").strip():
            ex("insert into notes(customer_id,ts,user_id,text) values(?,?,?,?)", i, now(), g.user["id"], fm["text"].strip())
        elif staff() and a in ("company", "reject") and c["status"] == "pending" and not fm.get("reason", "").strip():
            flash(t("Please give the reason."))
        elif staff() and a in ("approve", "company") and c["status"] == "pending":
            ex("update customers set status=?,owner_until=?,decided_by=?,decision_note=? where id=?",
               "approved" if a == "approve" else "company", plus(OWN_DAYS, c["ts"]) if a == "approve" else None, g.user["id"],
               fm.get("reason", "").strip(), i)
            if a == "company":
                r = current_rate("referrer")
                ex("update customers set rate_one=?,rate_rec=?,rate_group='referrer' where id=?", r["one_time"], r["recurring"], i)
            audit("registration " + a, c["company"])
        elif staff() and a == "reject" and c["status"] == "pending":
            ex("update customers set status='rejected',decided_by=?,decision_note=? where id=?", g.user["id"], fm["reason"].strip(), i)
            audit("registration rejected", c["company"])
        elif staff() and a == "role" and fm.get("role") in ("seller", "referrer") and c["status"] in ("approved", "pending"):
            r = deal_rate(c["rate_group"] if c["rate_group"] != "referrer" else "seller", fm["role"], c["ts"])
            ex("update customers set role=?,rate_one=?,rate_rec=? where id=?", fm["role"], r[0], r[1], i)
            audit("role in the deal set", f'{c["company"]}: {fm["role"]}')
        elif staff() and a == "extend" and c["status"] == "approved":
            met = q1("select 1 from reports where customer_id=? and kind='Meeting'", i)
            recent = q1("select 1 from reports where customer_id=? and kind in ('Demo','Price offer','Contract negotiation') and date(ts)>=?", i, plus(-30))
            if not (met and recent):          # Policy 5.6
                flash(t("Extension needs a logged meeting and a demo, price offer or contract negotiation logged in the last 30 days."))
            else:
                ex("update customers set owner_until=?,extensions=extensions+1 where id=?", plus(EXT_DAYS, max(c["owner_until"], today())), i)
                audit("ownership extended", c["company"])
        elif staff() and a == "share" and c["status"] in ("approved", "pending"):          # Policy 5.12
            other = q1("select * from users where id=? and active=1 and role in ('employee','seller','specialist')", fm.get("partner_id") or 0)
            try: part = float(fm.get("share") or 50)
            except ValueError: part = -1
            if not fm.get("partner_id"):
                ex("update customers set partner_id=null,share=null,share_note=null where id=?", i); audit("shared deal ended", c["company"])
            elif not other or other["id"] == c["seller_id"] or not 0 < part < 100 or not fm.get("share_note", "").strip():
                flash(t("Choose the second person, a split between 1 and 99, and say where the written agreement is."))
            else:
                ex("update customers set partner_id=?,share=?,share_note=? where id=?", other["id"], part, fm["share_note"].strip(), i)
                audit("shared deal recorded", f'{c["company"]}: {c["seller"]} {part:g}% / {other["name"]} {100 - part:g}%')
        elif staff() and a == "rereg" and c["status"] == "released":                       # Policy 5.8
            ex("update customers set rereg_ok='1' where id=?", i); audit("earlier re-registration allowed", c["company"])
        elif a == "release" and c["status"] == "approved":
            ex("update customers set status='released',released_on=? where id=?", today(), i); audit("released", c["company"])
        return redirect(url_for("customer", i=i))
    return render_template("customer.html", c=c, STAGES=STAGES, win=window_end(i), first_part=float(c["share"] or 50),
                           partner=q1("select name from users where id=?", c["partner_id"]) if c["partner_id"] else None,
                           sellers=q("select id,name from users where active=1 and role in ('employee','seller','specialist') and id!=? order by name", c["seller_id"]) if staff() else [],
                           notes=q("select n.*,u.name who from notes n join users u on u.id=n.user_id where customer_id=? order by ts desc", i),
                           reps=q("select r.*,u.name who from reports r join users u on u.id=r.user_id where customer_id=? order by ts desc", i),
                           pays=q("select * from payments where customer_id=? and archived is null order by date desc", i))

# ---------- ownership disputes (Policy 5.13, R-68) ----------
def my_disputes():
    rows = q("select d.*,c.company,c.product,c.seller_id,o.name opener,w.name owner from disputes d join customers c on c.id=d.customer_id "
             "join users o on o.id=d.opened_by join users w on w.id=d.owner_before order by d.id desc")
    out = []
    for d in rows:
        if not staff() and g.user["id"] not in (d["opened_by"], d["owner_before"]): continue
        state = ("open" if not d["outcome"] else "appeal" if d["appeal_ts"] and not d["final_outcome"] else
                 "closed" if d["final_outcome"] or d["appeal_due"] < today() else "decided")
        out.append(dict(d, state=state, late=state == "open" and d["due"] < today(),
                        can_appeal=state == "decided" and not staff() and g.user["id"] in (d["opened_by"], d["owner_before"])))
    return out

def set_owner(c, uid, partner=None):
    """Move a customer after a dispute. The rate is the new owner's own rate on the registration day (7.9)."""
    u = q1("select * from users where id=?", uid); grp = u["rate_group"] or ("employee" if u["role"] == "employee" else "seller")
    r = deal_rate(grp, "seller", c["ts"])
    ex("update customers set seller_id=?,partner_id=?,share=?,share_note=?,rate_one=?,rate_rec=?,rate_group=?,role='seller' where id=?",
       uid, partner, 50 if partner else None, "Dispute decision" if partner else None, r[0], r[1], grp, c["id"])

def apply_outcome(d, outcome):
    c = q1("select * from customers where id=?", d["customer_id"])
    if outcome == "claimant": set_owner(c, d["opened_by"])
    elif outcome == "shared": set_owner(c, d["owner_before"], d["opened_by"])
    elif c["seller_id"] != d["owner_before"] or str(c["partner_id"] or "") == str(d["opened_by"]): set_owner(c, d["owner_before"])

@app.route("/disputes", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def disputes():
    if request.method == "POST":
        fm = request.form; a = fm.get("action"); txt = fm.get("text", "").strip(); uid = g.user["id"]
        d = q1("select * from disputes where id=?", fm.get("id") or 0)
        if a == "open" and sells():
            c = q1("select c.* from customers c where c.norm=? and c.product=? and c.status in ('pending','approved') and not " + mine_sql(uid),
                   norm_company(fm.get("company", "")), fm.get("product"))
            if not txt: flash(t("Please describe your case."))
            elif not c: flash(t("No customer with this name and product is owned by someone else."))
            elif q1("select 1 from disputes where customer_id=? and opened_by=? and final_outcome is null and (outcome is null or appeal_due>=?)", c["id"], uid, today()):
                flash(t("You already have a dispute running on this customer."))
            else:
                ex("insert into disputes(customer_id,opened_by,owner_before,ts,text,due) values(?,?,?,?,?,?)", c["id"], uid, c["seller_id"], now(), txt, biz_plus(DISPUTE_DAYS))
                audit("dispute opened", c["company"]); flash(t("Recorded. The coordinator decides within 5 working days and gives the reasons in writing."))
        elif a == "decide" and staff() and d and not d["outcome"]:
            if fm.get("outcome") not in OUTCOMES or not txt: flash(t("Choose the result and give the reasons."))
            else:
                ex("update disputes set outcome=?,reasons=?,decided_by=?,decided_ts=?,appeal_due=? where id=?", fm["outcome"], txt, uid, now(), biz_plus(APPEAL_DAYS), d["id"])
                apply_outcome(d, fm["outcome"]); audit("dispute decided", f'dispute {d["id"]}: {fm["outcome"]}')
        elif a == "appeal" and d and d["outcome"] and not d["appeal_ts"] and d["appeal_due"] >= today() and uid in (d["opened_by"], d["owner_before"]):
            if not txt: flash(t("Please describe your case."))
            else:
                ex("update disputes set appeal_by=?,appeal_text=?,appeal_ts=? where id=?", uid, txt, now(), d["id"])
                audit("dispute appealed", f'dispute {d["id"]}'); flash(t("Your appeal is with management. Its decision is final."))
        elif a == "final" and admin() and d and d["appeal_ts"] and not d["final_outcome"]:
            if fm.get("outcome") not in OUTCOMES or not txt: flash(t("Choose the result and give the reasons."))
            else:
                ex("update disputes set final_outcome=?,final_reasons=?,final_by=?,final_ts=? where id=?", fm["outcome"], txt, uid, now(), d["id"])
                apply_outcome(d, fm["outcome"]); audit("dispute appeal decided", f'dispute {d["id"]}: {fm["outcome"]}')
        else: flash(t("This step is not possible yet."))
        return redirect(url_for("disputes"))
    return render_template("disputes.html", rows=my_disputes(), OUTCOMES=OUTCOMES, ON=OUTCOME_NAMES, PRODUCTS=PRODUCTS[:5],
                           company=request.args.get("company", ""), product=request.args.get("product", ""))

# ---------- reports ----------
@app.route("/reports", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def reports():
    if request.method == "POST":
        fm = request.form; cid = int(fm["customer_id"]) if fm.get("customer_id") else None
        if cid:
            c = q1("select * from customers where id=?", cid)
            if not c or not can_see_customer(c): abort(403)
            if fm.get("next_date"): ex("update customers set next_followup=? where id=?", fm["next_date"], cid)
        if fm.get("kind") not in REPORT_KINDS or not fm.get("result", "").strip(): flash(t("Please fill in the result."))
        else:
            ex("insert into reports(ts,user_id,customer_id,kind,result,next_step) values(?,?,?,?,?,?)", now(), g.user["id"],
               cid, fm["kind"], fm["result"].strip(), fm.get("next_step", "").strip()); flash(t("Saved."))
        return redirect(url_for("reports"))
    base = ("select r.*,u.name who,c.company from reports r join users u on u.id=r.user_id "
            "left join customers c on c.id=r.customer_id")
    rows = q(base + " order by r.ts desc limit 300") if staff() else q(base + " where r.user_id=? order by r.ts desc limit 300", g.user["id"])
    mine = q("select c.id,c.company from customers c where c.status in ('approved','company','pending')" +
             ("" if staff() else " and " + mine_sql(g.user["id"])) + " order by c.company")
    return render_template("reports.html", rows=rows, mine=mine, REPORT_KINDS=REPORT_KINDS,
                           gates=gates(g.user) if g.user["role"] == "specialist" else None)

# ---------- projects ----------
def visible_projects():
    base = ("select p.id,p.name,p.customer_id,p.partner_id,p.ts,p.requests,coalesce(p.product,c.product) product,c.company,c.seller_id,c.partner_id cpartner,"
            "pu.name partner from projects p left join customers c on c.id=p.customer_id "
            "left join users pu on pu.id=p.partner_id")
    rows = q(base + " where p.archived is null order by p.ts desc")
    if staff(): return rows
    return [r for r in rows if g.user["id"] in (r["partner_id"], r["seller_id"]) or str(g.user["id"]) == str(r["cpartner"] or "")]

@app.route("/projects", methods=["GET", "POST"])
@need()
def projects():
    if request.method == "POST":
        if not staff(): abort(403)
        fm = request.form
        prod = fm.get("product") if fm.get("product") in PRODUCTS else None
        cust = q1("select * from customers where id=?", fm["customer_id"]) if fm.get("customer_id") else None
        pid = ex("insert into projects(name,customer_id,partner_id,ts,product) values(?,?,?,?,?)",
                 fm.get("name") or (cust["company"] if cust else "Project"), cust["id"] if cust else None,
                 fm.get("partner_id") or None, now(), prod or (cust["product"] if cust else None))
        new_steps(pid)
        audit("project created", fm["name"]); return redirect(url_for("project", i=pid))
    return render_template("projects.html", rows=visible_projects(), PRODUCTS=PRODUCTS,
                           custs=q("select id,company from customers where stage in ('Signed','Paid') and status!='archived'") if staff() else [],
                           partners=q("select id,name from users where role='partner'") if staff() else [])

def new_steps(pid):
    k = 0
    for sec, items in SECTIONS:
        for name in items:
            ex("insert into steps(project_id,idx,name,section) values(?,?,?,?)", pid, k, name, sec); k += 1

@app.route("/projects/<int:i>", methods=["GET", "POST"])
@need()
def project(i):
    p = next((r for r in visible_projects() if r["id"] == i), None)
    if not p: abort(404)
    if request.method == "POST":
        if not staff(): abort(403)
        fm = request.form
        if fm.get("action") == "requests":
            ex("update projects set requests=? where id=?", fm.get("requests", "").strip(), i); audit("project requests updated", p["name"])
        elif fm.get("action") == "partner":
            ex("update projects set partner_id=? where id=?", fm.get("partner_id") or None, i)
        elif fm.get("status") in STEP_STATUS:
            ex("update steps set status=?,date=?,note=?,updated=? where id=? and project_id=?", fm["status"],
               fm.get("date") or None, fm.get("note", "").strip(), now(), int(fm["step_id"]), i)
        return redirect(url_for("project", i=i))
    steps = q("select * from steps where project_id=? order by idx", i)
    secs = []
    for sec, _ in SECTIONS:
        mine = [x for x in steps if x["section"] == sec]
        secs.append(dict(name=sec, steps=mine, done=len([x for x in mine if x["status"] == "Done"])))
    mine_or_staff = staff() or p["partner_id"] == g.user["id"]
    return render_template("project.html", p=p, secs=secs, STEP_STATUS=STEP_STATUS, **progress(i),
        pays=q("select * from payments where customer_id=? and archived is null order by date desc", p["customer_id"]) if p["customer_id"] else [],
        docs=q("select * from documents where owner_id=? and kind in ('Signed contract','Amendment') and archived is null order by ts desc", p["partner_id"])
             if p["partner_id"] and mine_or_staff else [],
        partners=q("select id,name from users where role='partner' order by name") if staff() else [])

# ---------- payments ----------
@app.route("/payments", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def payments():
    if request.method == "POST":
        if not staff(): abort(403)
        fm = request.form
        if fm.get("action") == "refund":
            ex("update payments set refunded=? where id=? and refunded is null", fm.get("date") or today(), int(fm["payment_id"]))
            audit("payment marked refunded", f'payment {fm["payment_id"]}'); flash(t("Marked as refunded. The commission on it is reversed."))
            return redirect(url_for("payments"))
        ex("insert into payments(customer_id,amount,currency,date,kind,recorded_by,ts) values(?,?,?,?,?,?,?)",
           int(fm["customer_id"]), float(fm["amount"]), fm.get("currency", "USD"), fm.get("date") or today(),
           fm["kind"], g.user["id"], now())
        audit("payment recorded", f'customer {fm["customer_id"]} {fm["amount"]} {fm.get("currency")}'); flash(t("Saved."))
        return redirect(url_for("payments"))
    base = ("select p.*,c.company,c.rate_one,c.rate_rec,c.seller_id,c.partner_id,c.share,u.name seller from payments p join customers c on "
            "c.id=p.customer_id join users u on u.id=c.seller_id")
    base += " where p.archived is null"
    rows = q(base + " order by p.date desc") if staff() else q(base + " and " + mine_sql(g.user["id"]) + " order by p.date desc")
    out = []
    for p in rows:
        com, part, outside = commission(p, p, None if staff() else g.user["id"])
        out.append(dict(p, com=com, part=part, outside=outside, shared=bool(p["partner_id"])))
    return render_template("payments.html", rows=out,
                           custs=q("select id,company from customers where status in ('approved','company') order by company") if staff() else [])

# ---------- markets ----------
@app.route("/markets", methods=["GET", "POST"])
@need("admin", "coordinator", "employee", "seller", "specialist")
def markets():
    if request.method == "POST":
        if not staff(): abort(403)
        fm = request.form
        if fm.get("action") == "extend_hold":
            m = q1("select * from markets where country=?", fm.get("country", ""))
            try: days = int(fm.get("days") or HOLD_EXTRA)
            except ValueError: days = 0
            if not admin() or not m or m["status"] != "In negotiation" or not m["hold_until"] or m["extended"] or not 1 <= days <= HOLD_EXTRA:
                flash(t("A hold can be extended once, by up to 30 days, by management only."))
            else:
                ex("update markets set hold_until=?,extended=? where country=?", plus(days, m["hold_until"]), str(days), m["country"])
                audit("market hold extended", f'{m["country"]} +{days} days')
        elif fm.get("status") in MARKET_STATUS and fm.get("country", "").strip():
            ex("insert into markets(country,status,note,hold_until) values(?,?,?,?) on conflict(country) do update set "
               "status=excluded.status,note=excluded.note,hold_until=excluded.hold_until,extended=null", fm["country"].strip(), fm["status"],
               fm.get("note", ""), plus(HOLD_DAYS) if fm["status"] == "In negotiation" else None)
            audit("market updated", fm["country"] + " " + fm["status"])
        return redirect(url_for("markets"))
    return render_template("markets.html", rows=q("select * from markets order by country"), MARKET_STATUS=MARKET_STATUS)

# ---------- archive (R-86): management hides a wrong or old entry; nothing is destroyed, everything can be restored ----------
@app.route("/archive", methods=["GET", "POST"])
@need("admin")
def archive():
    if request.method == "POST":
        fm = request.form; kind = fm.get("kind"); a = fm.get("action")
        if kind not in ARCHIVABLE: abort(400)
        tb, col = ARCHIVABLE[kind]; row = q1(f"select * from {tb} where id=?", fm.get("id") or 0)
        if not row: abort(404)
        if a == "archive" and not row["archived"]:
            if kind == "customer": ex("update customers set archived=?,prev_status=status,status='archived' where id=?", now(), row["id"])
            elif kind == "file": ex("update library set archived=?,current=0 where id=?", now(), row["id"])
            else: ex(f"update {tb} set archived=? where id=?", now(), row["id"])
            audit("archived", f"{kind} {row['id']}: {row[col]}"); flash(t("Archived. It is hidden everywhere and can be restored from the Archive page."))
        elif a == "restore" and row["archived"]:
            if kind == "customer": ex("update customers set archived=null,status=coalesce(prev_status,'released'),prev_status=null where id=?", row["id"])
            elif kind == "file": ex("update library set archived=null,current=1 where id=?", row["id"])
            else: ex(f"update {tb} set archived=null where id=?", row["id"])
            audit("restored from archive", f"{kind} {row['id']}: {row[col]}"); flash(t("Restored."))
        elif a == "delete" and row["archived"] and kind in DELETABLE:      # second step, from the Archive page only; cannot be undone
            if kind == "project": ex("delete from steps where project_id=?", row["id"])
            elif row["stored"] and os.path.exists(os.path.join(UP, row["stored"])): os.remove(os.path.join(UP, row["stored"]))
            ex(f"delete from {tb} where id=?", row["id"])
            audit("deleted for good", f"{kind} {row['id']}: {row[col]}"); flash(t("Deleted for good."))
        back = fm.get("back", "")
        return redirect(back if back.startswith("/") and not back.startswith("//") else url_for("archive"))
    groups = []
    for kind, (tb, col) in ARCHIVABLE.items():
        extra = ",(select company from customers c where c.id=x.customer_id) company" if kind in ("payment", "project") else ""
        groups.append((kind, col, q(f"select x.*{extra} from {tb} x where x.archived is not null order by x.archived desc")))
    return render_template("archive.html", groups=groups, DELETABLE=DELETABLE)

# ---------- admin ----------
@app.route("/log")
@need("admin")
def audit_log():
    return render_template("audit.html", rows=q("select a.*,u.name who from audit a left join users u on u.id=a.user_id "
                                                "order by a.id desc limit 500"))

@app.route("/export")
@need("admin")
def export():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for tb in ("users", "customers", "notes", "reports", "projects", "steps", "payments", "markets", "rates",
                   "documents", "library", "audit", "advances", "disputes"):
            cur = db().execute(f"select * from {tb}"); cols = [c[0] for c in cur.description]
            keep = [k for k, c in enumerate(cols) if c not in ("pw_hash", "otp_hash", "invite_token")]
            s = io.StringIO(); w = csv.writer(s); w.writerow([cols[k] for k in keep])
            for row in cur: w.writerow([row[k] for k in keep])
            z.writestr(tb + ".csv", s.getvalue())
    buf.seek(0); audit("export")
    return send_file(buf, download_name=f"export-{today()}.zip", as_attachment=True)

# ---------- command line ----------
@app.cli.command("create-admin")
def create_admin():
    """flask --app app create-admin   (reads ADMIN_EMAIL, ADMIN_NAME, ADMIN_PASSWORD)"""
    e, p = os.environ["ADMIN_EMAIL"].lower(), os.environ["ADMIN_PASSWORD"]
    assert len(p) >= 10, "ADMIN_PASSWORD must have at least 10 characters"
    ex("insert into users(email,name,pw_hash,role,active,status,products,created) values(?,?,?,'admin',1,'active',?,?) "
       "on conflict(email) do update set pw_hash=excluded.pw_hash,active=1,role='admin'", e,
       os.environ.get("ADMIN_NAME", "Admin"), generate_password_hash(p), ",".join(PRODUCTS), now())
    print("admin ready:", e)

@app.cli.command("remind")
def remind():
    """Run once a day (cron). Emails follow-ups due and ownership ending within 10 days."""
    sweep()
    for u in q("select * from users where active=1 and role in ('employee','seller','specialist')"):
        due = q("select company,next_followup from customers where seller_id=? and status in ('approved','company') and "
                "next_followup is not null and next_followup<=? and stage!='Paid'", u["id"], today())
        exp = q("select company,owner_until from customers where seller_id=? and status='approved' and stage not in "
                "('Signed','Paid') and owner_until<=?", u["id"], plus(10))
        if due or exp:
            body = "".join(f"Follow up today: {c['company']}\n" for c in due)
            body += "".join(f"Ownership ends {c['owner_until']}: {c['company']}\n" for c in exp)
            send_mail(u["email"], f"{SITE}: reminders for today", body)
    print("reminders done")

def tiny_pdf(text):
    """A one-line PDF, for the sample files of the test site."""
    body = ("BT /F1 14 Tf 60 760 Td (%s) Tj ET" % text.replace("\\", "").replace("(", "[").replace(")", "]")).encode("latin-1", "replace")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"; offs = []
    for k, o in enumerate(objs): offs.append(len(out)); out += b"%d 0 obj\n" % (k + 1) + o + b"\nendobj\n"
    xref = len(out); out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)

def seed_demo():
    """Test sites only: if DEMO_PASSWORD is set and there are no users, create one login per role and sample data."""
    pw = os.environ.get("DEMO_PASSWORD")
    if not pw: return
    with app.app_context():
        if q1("select 1 from users"): return
        h = generate_password_hash(pw); ids = {}
        for email, name, role, grp in (("boss@demo.test", "Demo Management", "admin", None),
                ("coordinator@demo.test", "Demo Coordinator", "coordinator", None),
                ("employee@demo.test", "Demo Employee", "employee", "employee"),
                ("seller@demo.test", "Demo Seller", "seller", "seller"),
                ("specialist@demo.test", "Demo Specialist", "specialist", "seller"),
                ("partner@demo.test", "Demo Partner", "partner", None)):
            ids[role] = ex("insert into users(email,name,pw_hash,role,rate_group,active,status,products,contract_type,country,"
                           "address,bank,start_date,created) values(?,?,?,?,?,1,'active',?,?,?,?,?,?,?)", email, name, h, role, grp,
                           ",".join(PRODUCTS), "A", "Sampleland", "1 Sample Street", "SAMPLE-IBAN-0000", today(), now())
        def cust(seller, company, product, market, status, stage, days_left, follow):
            r = current_rate("employee" if seller == "employee" else "seller")
            return ex("insert into customers(role,stage_ts,ts,seller_id,company,norm,contact,product,market,source,status,stage,owner_until,"
                      "rate_one,rate_rec,rate_group,next_followup) values('seller',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", now(), now(), ids[seller],
                      company, norm_company(company), "Sample Contact", product, market, "sample data", status, stage,
                      plus(days_left) if status == "approved" else None, r["one_time"], r["recurring"], r["rate_group"],
                      plus(follow) if follow is not None else None)
        c1 = cust("seller", "Example GmbH", "White-label AI", "Austria", "approved", "Signed", 60, None)
        cust("seller", "Sample Trading LLC", "White-label AI", "Turkey", "approved", "Contract negotiation", 8, 0)
        cust("seller", "Demo Media AG", "White-label Legal AI", "", "pending", "Introduced", 0, None)
        cust("specialist", "Placeholder Insurance Ltd", "OP Capture SDK", "", "approved", "Demo or price offer", 70, 2)
        cust("specialist", "Fictional Delivery Co", "OP Inference", "", "approved", "Meeting held", 45, 0)
        cust("employee", "Test Retail Group", "AI Content Signer", "", "approved", "Introduced", 85, 5)
        ex("insert into markets(country,status,customer_id) values('Austria','Sold',?) on conflict(country) do update set status='Sold'", c1)
        ex("insert into markets(country,status,hold_until) values('Turkey','In negotiation',?)", plus(40))
        ex("insert into payments(customer_id,amount,currency,date,kind,recorded_by,ts) values(?,?,?,?,?,?,?)", c1, 49960, "USD", today(), "One-time", ids["coordinator"], now())
        for title, prod, cat, aud in (("Sample: white-label introduction", "White-label AI", "Introduction", "Sales"),
                ("Sample: white-label sales deck", "White-label AI", "Sales presentation", "Sales"),
                ("Sample: white-label price list", "White-label AI", "Price list", "Sales"),
                ("Sample: partner introduction", "White-label AI", "Introduction", "Partners"),
                ("Sample: partner agreement draft", "White-label AI", "Contract draft", "Partners"),
                ("Sample: White-label Legal AI introduction", "White-label Legal AI", "Introduction", "Sales"),
                ("Sample: OP Capture industry deck", "OP Capture SDK", "Sales presentation", "Sales"),
                ("Sample: white-label contract draft", "White-label AI", "Contract draft", "Sales")):     # placeholder; the real draft goes on the production site
            text = "Sample file for the test site. It stands in for: " + title[8:]
            ext = "pdf" if cat in ("Sales presentation", "Price list", "Contract draft") else "txt"      # two groups, so the format filter shows
            stored = secrets.token_hex(8) + "_sample." + ext
            with open(os.path.join(UP, stored), "wb") as f: f.write(tiny_pdf(text) if ext == "pdf" else (text + "\n").encode())
            ex("insert into library(title,product,category,audience,language,internal,filename,stored,ts,uploaded_by) "
               "values(?,?,?,?,'en',0,?,?,?,?)", title, prod, cat, aud, "sample." + ext, stored, now(), ids["admin"])
        pid = ex("insert into projects(name,customer_id,partner_id,ts,product) values(?,?,?,?,?)", "Austria white-label app", c1, ids["partner"], now(), "White-label AI")
        new_steps(pid)
        state = {"Draft sent": "Done", "Partner signed": "Done", "We signed": "Done", "Signed file on record": "Done",
                 "Upfront invoice issued": "Done", "Upfront payment received": "Done", "Next payment due": "In progress",
                 "Partner company registered": "Done", "App Store account": "In progress", "Google Play account": "In progress",
                 "Logo and brand name received": "Done", "Build": "In progress"}
        notes = {"App Store account": "Waiting for Apple to approve the developer account", "Next payment due": "Sample: second instalment",
                 "Build": "Sample: branding applied, chat screen in work"}
        for name, st in state.items():
            ex("update steps set status=?,date=?,note=?,updated=? where project_id=? and name=?", st, today(), notes.get(name, ""), now(), pid, name)
        ex("update projects set requests=? where id=?", "Sample: wants German and Turkish in the app, and its own colours.", pid)
        ex("update users set start_date=? where id=?", plus(-40), ids["specialist"])       # so that month 1 of the advance is over
        ex("insert into advances(user_id,month,gate_met,note,decided_by,decided_ts) values(?,1,0,?,?,?)", ids["specialist"],
           "Sample: too few contacts logged in weeks 1 to 4", ids["coordinator"], now())
        # samples for v0.6.0: a shared deal, an open dispute, an employee in transition, a ticked checklist
        ex("update customers set partner_id=?,share=50,share_note='Sample: email of both sellers' where company='Placeholder Insurance Ltd'", ids["seller"])
        ex("insert into disputes(customer_id,opened_by,owner_before,ts,text,due) select id,?,seller_id,?,?,? from customers where company='Sample Trading LLC'",
           ids["employee"], now(), "Sample: I met this customer at a fair before the entry was made.", biz_plus(DISPUTE_DAYS))
        ex("update users set notice_start=?,last_day=?,rate_group='seller',contract_type='B + Part 2' where id=?", plus(-20), plus(10), ids["employee"])
        ex("update users set checks=? where id=?", json.dumps({k: today() + " · Demo Coordinator" for k in CHECKS[:5]}), ids["seller"])
        for k in range(6):
            ex("insert into reports(ts,user_id,customer_id,kind,result,next_step) values(?,?,?,?,?,?)", now(), ids["specialist"], None,
               "Meeting" if k % 2 else "Contact", "Sample report %d" % (k + 1), "Follow up")

init_db()
seed_demo()
if __name__ == "__main__":
    app.run(debug=False)
