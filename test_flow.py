"""End-to-end check of the main Phase 1 flows. Run:  python test_flow.py"""
import os, re, io, json, tempfile, sys
d = tempfile.mkdtemp(); os.environ.update(DATA_DIR=d, DEV_SHOW_CODE="1", COOKIE_SECURE="0", SECRET_KEY="test",
    ADMIN_EMAIL="boss@example.com", ADMIN_PASSWORD="correct-horse-1", ADMIN_NAME="Boss")
import app as A
A.app.config["TESTING"] = True
A.app.test_cli_runner().invoke(A.create_admin)
ok = 0
def check(cond, what):
    global ok
    if not cond: print("FAIL:", what); sys.exit(1)
    ok += 1; print("ok  ", what)

class U:
    def __init__(s): s.c = A.app.test_client()
    def tok(s):
        s.c.get("/login")
        with s.c.session_transaction() as x: return x.get("csrf") or s._mk()
    def _mk(s):
        with s.c.session_transaction() as x: x["csrf"] = "t"; return "t"
    def post(s, url, **data):
        files = data.pop("_files", None)
        data["csrf"] = s.tok()
        if files: data.update(files)
        return s.c.post(url, data=data, follow_redirects=True, content_type="multipart/form-data" if files else None)
    def login(s, email, pw):
        r = s.post("/login", email=email, password=pw)
        m = re.search(r'name="code" value="(\d{6})"', r.get_data(as_text=True))
        if not m: return False
        r = s.post("/verify", code=m.group(1)); return r.status_code == 200 and "Sign in" not in r.get_data(as_text=True)
    def get(s, url): return s.c.get(url, follow_redirects=True)

boss = U(); check(not boss.login("boss@example.com", "wrong-password"), "wrong password is refused")
check(boss.login("boss@example.com", "correct-horse-1"), "admin signs in with password and emailed code")
r0 = boss.c.post("/rates", data={"rate_group": "seller", "one_time": "1", "recurring": "1"})
with A.app.app_context(): check(r0.status_code == 302 and A.q1("select count(*) from rates")[0] == 3, "form without security token changes nothing")

def invite(email, role, grp, products):
    r = boss.post("/people", email=email, name=email.split("@")[0], role=role, rate_group=grp, contract_type="A", lang="en", products=products)
    return re.search(r"/join/([\w\-]+)", r.get_data(as_text=True)).group(1)
def onboard(email, role, grp, products=("White-label AI",)):
    tk = invite(email, role, grp, list(products)); u = U()
    r = u.post("/join/" + tk, name=email.split("@")[0].title(), address="Street 1", country="Germany", bank="DE00 0000", tax="1",
               password="long-password-1", declare="1", consent="1")
    assert "Thank you" in r.get_data(as_text=True)
    assert not u.login(email, "long-password-1")           # no access before signature
    uid = A.app.test_client() and None
    with A.app.app_context(): uid = A.q1("select id from users where email=?", email)["id"]
    boss.post(f"/people/{uid}", action="approve")
    r = boss.post(f"/people/{uid}", action="activate")
    assert "Upload the signed contract first" in r.get_data(as_text=True)
    boss.post("/documents", owner_id=str(uid), kind="Signed contract", title="Contract", _files={"file": (io.BytesIO(b"pdf"), "c.pdf")})
    if role in ("employee", "seller", "specialist"):
        r = boss.post(f"/people/{uid}", action="activate"); blocked.append("Tick the sanctions check" in r.get_data(as_text=True) and not u.login(email, "long-password-1"))
        boss.post(f"/people/{uid}", action="checks", check=["Sanctions check done", "Contract type chosen and Key Terms filled in"])
    boss.post(f"/people/{uid}", action="activate")
    assert u.login(email, "long-password-1"), "login after activation"
    return u, uid

blocked = []
anna, anna_id = onboard("anna@example.com", "seller", "seller"); check(True, "seller: invite, details, approval, signed contract, access")
with A.app.app_context(): ck = json.loads(A.q1("select checks from users where id=?", anna_id)[0])
check(blocked == [True] and len(ck) == 2 and "Boss" in ck["Sanctions check done"],
      "access is not opened before the sanctions check is ticked; the checklist records who ticked and when (Tools SN-05)")
ben, ben_id = onboard("ben@example.com", "specialist", "seller")
coord, coord_id = onboard("mousa@example.com", "coordinator", "")
part, part_id = onboard("farhad@example.com", "partner", "")
check(True, "specialist, coordinator and partner onboarded")

r = anna.post("/customers", company="Example GmbH", contact="Mr X", product="White-label AI", market="Austria", source="fair")
check("Registered." in r.get_data(as_text=True), "seller registers a customer")
r = ben.post("/customers", company="EXAMPLE gmbh.", product="White-label AI", market="Austria")
txt = r.get_data(as_text=True)
check("Already registered" in txt and "Anna" not in txt, "duplicate is refused without naming the owner")
check(ben.get("/customers/1").status_code == 404, "another seller cannot open the customer")
check(part.get("/customers").status_code == 403, "partner has no access to the Register")
check(anna.get("/people").status_code == 403 and anna.get("/log").status_code == 403, "seller cannot see people or the log")
check(coord.post("/rates", rate_group="seller", one_time="10", recurring="5").status_code == 403, "coordinator cannot change rates")

coord.post("/customers/1", action="approve")
with A.app.app_context(): c = A.q1("select * from customers where id=1")
check(c["status"] == "approved" and c["owner_until"] == A.plus(90, c["ts"]) and c["rate_one"] == 15, "approval starts 90 days, rate locked at 15%")
boss.post("/rates", rate_group="seller", one_time="12", recurring="6", effective=A.today(), note="test")
anna.post("/customers", company="Second AG", product="White-label AI")
with A.app.app_context():
    a, b = A.q1("select rate_one from customers where id=1")[0], A.q1("select rate_one from customers where id=2")[0]
check(a == 15 and b == 12, "rate change applies to new customers only")
r = coord.post("/customers/1", action="extend")
check("Extension needs a logged meeting" in r.get_data(as_text=True), "extension refused without a logged meeting and recent progress (Policy 5.6)")
anna.post("/customers/1", action="stage", stage="Contract negotiation")
with A.app.app_context(): m = A.q1("select * from markets where country='Austria'")
check(m["status"] == "In negotiation" and m["hold_until"] == A.plus(60), "negotiation holds the market for 60 days")
coord.post("/customers/1", action="extend")
with A.app.app_context(): check(A.q1("select extensions from customers where id=1")[0] == 0, "a stage change alone does not earn an extension")
anna.post("/reports", customer_id="1", kind="Meeting", result="First meeting", next_step="Demo")
anna.post("/reports", customer_id="1", kind="Contract negotiation", result="Term sheet discussed", next_step="Draft")
coord.post("/customers/1", action="extend")
with A.app.app_context(): check(A.q1("select extensions from customers where id=1")[0] == 1, "30-day extension once a meeting and recent progress are logged")
anna.post("/reports", customer_id="1", kind="Meeting", result="Good meeting", next_step="Send draft", next_date=A.today())
check("Example GmbH" in anna.get("/").get_data(as_text=True), "follow-up reminder shows on the seller's home page")
anna.post("/customers/1", action="stage", stage="Signed")
with A.app.app_context(): check(A.q1("select status from markets where country='Austria'")[0] == "Sold", "signature marks the market as sold")

coord.post("/payments", customer_id="1", amount="49960", currency="USD", date=A.today(), kind="One-time")
t1 = anna.get("/payments").get_data(as_text=True)
check("49960.00" in t1 and "7494.00" in t1, "seller sees payment and commission at the locked rate (15% = 7,494)")
check("49960" not in ben.get("/payments").get_data(as_text=True), "another seller does not see it")

r = coord.post("/projects", name="Austria white-label", customer_id="1", partner_id=str(part_id), product="White-label AI")
with A.app.app_context(): sid = A.q1("select id from steps where project_id=1 and name='App Store account'")["id"]
coord.post("/projects/1", step_id=str(sid), status="In progress", date=A.today(), note="Waiting for Apple review")
check("Waiting for Apple review" in part.get("/projects/1").get_data(as_text=True), "partner sees the daily status of his project")
check("Waiting for Apple review" in anna.get("/projects/1").get_data(as_text=True), "the seller of the deal sees it too")
check(ben.get("/projects/1").status_code == 404, "an unrelated seller does not")
check(part.post("/projects/1", step_id=str(sid), status="Done").status_code == 403, "partner cannot edit the status")

boss.post("/library/new", title="WL deck", product="White-label AI", category="Sales presentation", audience="Sales", language="en",
          _files={"file": (io.BytesIO(b"x"), "deck.pdf")})
boss.post("/library/new", title="Secret plan", product="White-label AI", category="Other", audience="Sales", language="en", internal="1",
          _files={"file": (io.BytesIO(b"x"), "s.pdf")})
boss.post("/library/new", title="White-label Legal AI deck", product="White-label Legal AI", category="Sales presentation", audience="Sales", language="en",
          _files={"file": (io.BytesIO(b"x"), "c.pdf")})
lib = anna.get("/library").get_data(as_text=True)
check("WL deck" in lib and "Secret plan" not in lib and "White-label Legal AI deck" not in lib, "library: only own products, no internal items")
check(anna.get("/library/2").status_code == 404, "internal file cannot be opened by direct link")
boss.post("/library/new", title="WL deck v2", product="White-label AI", category="Sales presentation", audience="Sales", language="en", replaces="1",
          _files={"file": (io.BytesIO(b"y"), "deck2.pdf")})
lib = anna.get("/library").get_data(as_text=True)
check("WL deck v2" in lib and ">WL deck<" not in lib, "only the newest version is shown")
check(anna.get("/documents/1").status_code == 200 and ben.get("/documents/1").status_code == 404, "contracts: own only")

with A.app.app_context():
    A.ex("update customers set owner_until=?, stage='Introduced' where id=2", A.plus(-1)); A.ex("update customers set status='approved' where id=2")
    A.ex("delete from meta"); 
anna.get("/")
with A.app.app_context(): check(A.q1("select status from customers where id=2")[0] == "released", "ownership is released automatically after it ends")
r = anna.post("/customers", company="Second AG", product="White-label AI")
check("30 days after it was released" in r.get_data(as_text=True), "same seller must wait 30 days to register again")

ph = anna.get("/product/white-label-ai?view=docs").get_data(as_text=True)
check("WL deck v2" in ph and "Secret plan" not in ph and "built-in" not in ph and "1 files" in ph, "product page gathers that product's files in one place")
anna.post("/customers", company="Lead One Ltd", product="White-label AI", market="Spain"); coord.post("/customers/3", action="approve")
neg = anna.get("/product/white-label-ai").get_data(as_text=True); sig = anna.get("/product/white-label-ai?view=signed").get_data(as_text=True)
check("Lead One Ltd" in neg and "Example GmbH" not in neg and "Example GmbH" in sig and "Lead One Ltd" not in sig,
      "product page: 'In negotiation' lists open deals, 'Signed partners' lists signed ones")
check('href="/projects/1"' in sig and "steps done" in sig, "a signed partner links to its status page, with progress")
bsig = boss.get("/product/white-label-ai?view=signed").get_data(as_text=True)
check(re.search(r'href="/projects/1"><b>Austria</b>', bsig) is not None, "a sold market row opens that partner's status page")
check('class="no">○ Video' in ph and 'class="no">○ Price list' in ph and "✓" not in ph.split('class="pack"')[1].split("</div>")[0],
      "product page lists the six parts of a sales pack (Policy 12.2) and marks the missing ones")
check(anna.get("/product/white-label-legal-ai").status_code == 404, "a seller cannot open a product that is not in the contract")
check('class="pack"' in ph and 'class="pack"' not in sig and 'class="pack"' not in neg and "WL deck v2" not in neg and "WL deck v2" not in sig,
      "files and the sales pack list (have / missing) live under the 'OP Data' tab, not under 'In negotiation' or 'Signed partners'")
boss.post("/library/new", title="WL partner guide", product="White-label AI", category="Introduction", audience="Partners", language="en", _files={"file": (io.BytesIO(b"x"), "guide.mp4")})
boss.post("/library/new", title="WL slides", product="White-label AI", category="Sales presentation", audience="Sales", language="en", _files={"file": (io.BytesIO(b"x"), "talk.pptx")})
boss.post("/library/new", title="WL price sheet", product="White-label AI", category="Other", audience="Sales", language="en", _files={"file": (io.BytesIO(b"x"), "prices.xlsx")})
boss.post("/library/new", title="WL Persian intro", product="White-label AI", category="Introduction", audience="Sales", language="fa", _files={"file": (io.BytesIO(b"x"), "fa.pdf")})
D = lambda u, qs="": u.get("/product/white-label-ai?view=docs" + qs).get_data(as_text=True)
b_all, b_par, b_vid, b_pdf = D(boss), D(boss, "&aud=Partners"), D(boss, "&fmt=Video"), D(boss, "&fmt=PDF")
check("WL partner guide" in b_all and "WL deck v2" in b_all and "WL partner guide" in b_par and "WL deck v2" not in b_par and "WL partner guide" in b_vid and "WL deck v2" not in b_vid and "WL deck v2" in b_pdf and "WL partner guide" not in b_pdf,
      "OP Data tab: every file of the product, filtered by audience (sales, partners, end users) and by format")
b_ppt, b_wx = D(boss, "&fmt=PowerPoint"), D(boss, "&fmt=Word+and+Excel")
boss.post("/library/new", title="WL demo film", product="White-label AI", category="Video", audience="Sales", language="en", link="https://videos.example.com/watch?v=abc")
bad = boss.post("/library/new", title="Bad link", product="White-label AI", category="Video", audience="Sales", language="en", link="javascript:alert(1)").get_data(as_text=True)
with A.app.app_context(): vl = A.q1("select id from library where title='WL demo film'")["id"]; nbad = A.q1("select count(*) from library where title='Bad link'")[0]
go = anna.c.get(f"/library/{vl}")
check("WL demo film" in D(boss, "&fmt=Video+link") and "WL partner guide" not in D(boss, "&fmt=Video+link") and "WL demo film" not in D(boss, "&fmt=Video") and go.status_code == 302 and go.headers["Location"] == "https://videos.example.com/watch?v=abc"
      and "must start with https://" in bad and nbad == 0 and part.c.get(f"/library/{vl}").status_code == 404 and 'class="yes">✓ Video' in D(anna),
      "a video can be added as a link: it has its own group 'Video link', opens the link for those allowed to see it, and only https links are accepted")
check(">OP Data<" in b_all and "WL slides" in b_ppt and "WL price sheet" not in b_ppt and "WL price sheet" in b_wx and "WL slides" not in b_wx and all(f in D(part) for f in ('fmt=PDF"', 'fmt=PowerPoint"', 'fmt=Video"', 'fmt=Video%20link"', 'fmt=Word%20and%20Excel"', 'fmt=Other%20files"')),
      "the tab is called 'OP Data' and always shows its six groups: PDF, PowerPoint, Video, Video link, Word and Excel, Other files")
check("WL partner guide" not in D(anna) and "aud=Partners" not in D(anna) and "WL partner guide" in D(part) and "WL deck v2" not in D(part) and "?view=docs" in part.get("/product/white-label-ai").get_data(as_text=True),
      "a seller sees no partner files and a partner no sales files in the OP Data tab")
anna.c.get("/lang/fa"); fa_page = D(anna); anna.c.get("/lang/en")
check(fa_page.index("WL Persian intro") < fa_page.index("WL deck v2") and "به زبان‌های دیگر" in fa_page.split("WL Persian intro")[1].split("WL deck v2")[0] and "In other languages" in D(anna).split("WL deck v2")[1],
      "the OP Data tab follows the language of the site: files in that language first, the rest under 'In other languages'")
check("Lead One Ltd" not in ben.get("/product/white-label-ai").get_data(as_text=True), "another seller sees the product without the first seller's customers")
pp = part.get("/product/white-label-ai").get_data(as_text=True)
check('href="/projects/1"' in pp and "Lead One Ltd" not in pp and "?view=negotiation" not in pp, "partner sees only the signed view with his own project")
check("white-label-ai" in boss.get("/").get_data(as_text=True), "home page starts from the products")
pj = part.get("/projects/1").get_data(as_text=True)
check(all(x in pj for x in (">Contract ", ">Payment ", ">Administrative ", ">Technical ", "Overall progress", "49960.00")),
      "status page has four sections (contract, payment, administrative, technical), overall progress and payments received")
coord.post("/projects/1", action="requests", requests="Wants German in the app")
check("Wants German in the app" in part.get("/projects/1").get_data(as_text=True), "partner's special requests are recorded in the technical section")
sr = anna.get("/search?q=example").get_data(as_text=True); sb = ben.get("/search?q=Example+GmbH").get_data(as_text=True)
check("Example GmbH" in sr and "Example GmbH</b>" not in sb, "search finds a seller's own customers and never another seller's")
check("Is this customer free?" in sb and ">owned<" in sb and "Anna" not in sb, "a seller can ask whether a company is free; the answer is 'owned' without the owner's name")
check(">free<" in ben.get("/search?q=Brand+New+Corp").get_data(as_text=True), "an unregistered company is reported as free")
check("Anna" in boss.get("/search?q=anna").get_data(as_text=True) and "Anna" not in ben.get("/search?q=anna").get_data(as_text=True), "people are searchable by staff only")
r = ben.post("/customers", company="Wiener Medien", product="White-label AI", market="austria")
check("already sold" in r.get_data(as_text=True), "white-label customer for a sold market is not registered (Policy 6.3)")
ben.post("/customers", company="Reason Test AG", product="White-label AI", market="Portugal", country="Portugal", website="example.org", contact_role="CEO", first_contact=A.today())
with A.app.app_context(): rid = A.q1("select id from customers where company='Reason Test AG'")["id"]
r = coord.post(f"/customers/{rid}", action="reject")
check("Please give the reason" in r.get_data(as_text=True), "rejecting a registration needs a written reason (Policy 5.3)")
coord.post(f"/customers/{rid}", action="reject", reason="No plausible route to the customer")
cd = ben.get(f"/customers/{rid}").get_data(as_text=True)
check("No plausible route" in cd and "CEO" in cd and "example.org" in cd, "the seller sees the reason; the entry holds country, website, contact role and first contact (Policy 5.2)")
coord.post(f"/people/{ben_id}", action="edit", products=["White-label AI", "White-label Legal AI"], rate_group="referrer", lang="en")
with A.app.app_context(): bu = A.q1("select products,rate_group from users where id=?", ben_id)
check("White-label Legal AI" in bu["products"] and bu["rate_group"] == "seller", "coordinator sets data room access; the rate group stays with management (Policy 13.1)")
bh = boss.get("/").get_data(as_text=True); ah = anna.get("/").get_data(as_text=True)
check(all(f'href="/group/{r}"' in bh for r in ("admin", "coordinator", "employee", "seller", "specialist", "partner")) and 'href="/customers"' not in bh.split("</header>")[0],
      "management menu: six groups of people, no flat list of pages")
check('href="/me"' in ah and "/group/" not in ah and anna.get("/group/seller").status_code == 403, "seller menu: 'My work', and no access to the groups")
gs = boss.get("/group/seller").get_data(as_text=True)
check("Anna" in gs and "Ben" not in gs and "Farhad" not in gs and "Ben" in boss.get("/group/specialist").get_data(as_text=True), "each group page lists only its own people")
check("Example GmbH" in boss.get(f"/people/{anna_id}").get_data(as_text=True), "a person's page gathers their customers, reports, payments and contracts")
boss.post("/library/new", title="WL prices 2027", product="White-label AI", category="Price list", audience="Sales", language="en", _files={"file": (io.BytesIO(b"p"), "p.pdf")})
pr = anna.get("/rates").get_data(as_text=True)
check('class="yes">✓ Price list' in anna.get("/product/white-label-ai?view=docs").get_data(as_text=True), "a part of the pack turns to 'have' once its file is added")
check("WL prices 2027" in pr and "Commission rates" in pr and "White-label Legal AI" not in pr, "'Prices and commissions' shows the price lists of the seller's products and the rates")
check(coord.post("/library/new", title="x", product="White-label Legal AI", category="Price list", audience="Sales", language="en", _files={"file": (io.BytesIO(b"p"), "p.pdf")}).status_code == 403,
      "only management can add a price list")
home = anna.get("/").get_data(as_text=True)
check('class="menu"' in home and all(f'href="/lang/{k}"' in home for k in ("en", "de", "ar", "fa", "tr")) and "/logout" in home,
      "every page has a Menu button with all pages, the five languages and sign out")
fa = anna.c.get("/lang/fa", follow_redirects=True).get_data(as_text=True)
check('dir="rtl"' in fa and "مشتری‌ها" in fa, "Persian interface, right-to-left")
anna.c.get("/lang/en")
# role in the deal (Policy 7.3)
anna.post("/customers", company="Intro Only GmbH", product="White-label AI", market="Norway", role="referrer")
with A.app.app_context(): io_ = A.q1("select * from customers where company='Intro Only GmbH'")
check(io_["role"] == "referrer" and io_["rate_one"] == 7.5 and io_["rate_rec"] == 3.5, "a seller who only introduces gets the referrer rate for that deal")
coord.post(f"/customers/{io_['id']}", action="role", role="seller")
with A.app.app_context(): check(A.q1("select rate_one from customers where id=?", io_["id"])[0] == 12, "coordinator confirms the role; the rate follows, at the rates of the registration day")
# market under negotiation
boss.post("/markets", country="Spain", status="In negotiation", note="")
r = ben.post("/customers", company="Madrid Media", product="White-label AI", market="spain")
check("under negotiation with another customer" in r.get_data(as_text=True), "seller is told when the market is under negotiation (Policy 6.5)")
# customer-ready files
boss.post("/library/new", title="WL one-pager", product="White-label AI", category="Introduction", audience="Sales", language="en", customer_ready="1", _files={"file": (io.BytesIO(b"x"), "o.pdf")})
check("Customer-ready" in anna.get("/library").get_data(as_text=True), "files can be marked customer-ready (Policy 12.3)")
# weekly summary
sm = boss.get("/summary").get_data(as_text=True)
check("Intro Only GmbH" in sm and "49960.00" in sm and re.search(r'id="q".*Ben', sm, re.S) and not re.search(r'id="q".*Anna', sm, re.S) and anna.get("/summary").status_code == 403,
      "weekly summary: new registrations, payments and who has not reported; staff only")
# advance of a young specialist (Policy 9)
ben.post("/customers", company="Ben Lead SA", product="White-label Legal AI"); 
with A.app.app_context():
    bl = A.q1("select id from customers where company='Ben Lead SA'")["id"]; A.ex("update users set start_date=? where id=?", A.plus(-40), ben_id)
coord.post(f"/customers/{bl}", action="approve")
check(anna.post(f"/people/{ben_id}/advance", action="decide", month="1", gate="met").status_code == 403, "a seller cannot touch the advance record")
boss.post(f"/people/{ben_id}/advance", action="pay", month="1", amount="1000")
with A.app.app_context(): check(A.q1("select count(*) from advances")[0] == 0, "no advance is paid before the coordinator has recorded the gate decision")
coord.post(f"/people/{ben_id}/advance", action="decide", month="1", gate="not", note="Only 2 contacts logged")
boss.post(f"/people/{ben_id}/advance", action="pay", month="1", amount="1000")
with A.app.app_context(): check(A.q1("select paid_date from advances where user_id=?", ben_id)[0] is None, "no advance for a month whose gate was missed")
coord.post(f"/people/{ben_id}/advance", action="decide", month="1", gate="met", note="Corrected after late entries")
coord.post(f"/people/{ben_id}/advance", action="pay", month="1", amount="1000")
with A.app.app_context(): check(A.q1("select paid_date from advances where user_id=?", ben_id)[0] is None, "the coordinator cannot approve the payment")
boss.post(f"/people/{ben_id}/advance", action="pay", month="1", amount="5000")
with A.app.app_context(): check(A.q1("select amount from advances where user_id=?", ben_id)[0] == 1000, "management approves; the advance is capped at 1,000 a month")
mb = ben.get("/me").get_data(as_text=True)
check("Advance paid" in mb and ">1000<" in mb and "Corrected after late entries" in mb, "the specialist sees the decision, the advance paid and what is still to set off")
boss.post(f"/people/{ben_id}/advance", action="close")
with A.app.app_context(): check(A.q1("select closed_on from users where id=?", ben_id)[0] is None, "the file cannot be closed before the end of month 6")
with A.app.app_context(): A.ex("update users set start_date=? where id=?", A.plus(-200), ben_id)
boss.post(f"/people/{ben_id}/advance", action="close")
with A.app.app_context():
    check(A.q1("select closed_on from users where id=?", ben_id)[0] == A.today() and A.q1("select status from customers where id=?", bl)[0] == "released",
          "closing with an open balance releases the customers that have not signed (Policy 9.8)")
# refunds (Policy 8.6)
coord.post("/payments", action="refund", payment_id="1")
ap = anna.get("/payments").get_data(as_text=True)
check("reversed" in ap and "7494.00" not in ap and anna.post("/payments", action="refund", payment_id="1").status_code == 403, "a refunded payment reverses its commission; only staff can mark it")
# contract draft on the product page (R-78)
boss.post("/library/new", title="WL contract draft", product="White-label AI", category="Contract draft", audience="Sales", language="en", _files={"file": (io.BytesIO(b"x"), "d.pdf")})
check("WL contract draft" in anna.get("/product/white-label-ai?view=docs").get_data(as_text=True) and "WL contract draft" not in part.get("/product/white-label-ai?view=docs").get_data(as_text=True),
      "a contract draft added for sales shows in the product's OP Data tab next to the price list and the sales deck, for sales people only")
# language chosen in the browser survives a reset of the user record (R-81); seller is picked by type, then name (R-82)
anna.c.get("/lang/fa")
with A.app.app_context(): A.ex("update users set lang='en' where id=?", anna_id)
keeps = 'dir="rtl"' in anna.get("/customers").get_data(as_text=True); anna.c.get("/lang/en")
cf = boss.get("/customers").get_data(as_text=True)
check(keeps and 'id="stype"' in cf and re.search(r'data-role="seller">Anna<', cf) and re.search(r'data-role="specialist">Ben<', cf) and 'id="stype"' not in anna.get("/customers").get_data(as_text=True),
      "the chosen language stays when the user record is reset; staff pick the type of seller first, then the name")
# only the products in the contract (Policy 3.3, R-85)
r1 = anna.post("/customers", company="Not Mine GmbH", product="White-label Legal AI"); r2 = coord.post("/customers", company="Not Hers GmbH", product="White-label Legal AI", seller_id=str(anna_id))
with A.app.app_context(): nm = A.q1("select count(*) from customers where company in ('Not Mine GmbH','Not Hers GmbH')")[0]
af = anna.get("/customers").get_data(as_text=True)
check("not in the contract" in r1.get_data(as_text=True) and "not in the contract" in r2.get_data(as_text=True) and nm == 0 and "<option >White-label Legal AI</option>" not in af and "White-label AI</option>" in af,
      "a seller registers customers only for the products in the contract, also when staff register for them; the form offers only those products")
# login with a pasted password (R-84)
pasted = U(); nope = U()
check(pasted.login(" Anna@Example.com ", "long-password-1 \n") and not nope.login("anna@example.com", "long-password-2 "),
      "login accepts an email or password pasted with spaces or a line break around it; a wrong password is still refused")
# search by product, in any spelling and in Persian (R-83)
s1, s2, s3 = (anna.get("/search?q=" + x).get_data(as_text=True) for x in ("white label", "وایت لیبل", "WHITE-LABEL"))
check(all('href="/product/white-label-ai"' in x and "Lead One Ltd" in x and "WL deck v2" in x for x in (s1, s2, s3)) and "Nothing found" not in s1
      and 'href="/product/white-label-legal-ai"' not in anna.get("/search?q=counselina").get_data(as_text=True),
      "search finds a product, its customers and its files when the product is typed with a space, a hyphen or in Persian; only own products")
# a contract signed before the site existed (R-80)
r = coord.post("/product/white-label-ai", company="Old Partner FZE", market="Oman", contact="Mr Y", signed_on="2026-03-01")
with A.app.app_context(): op = A.q1("select * from customers where company='Old Partner FZE'"); om = A.q1("select status from markets where country='Oman'")
sg = boss.get("/product/white-label-ai?view=signed").get_data(as_text=True)
check(op and op["stage"] == "Signed" and op["rate_one"] == 0 and om[0] == "Sold" and "Overall progress" in r.get_data(as_text=True) and "Old Partner FZE" in sg and "Add a signed partner" in sg
      and anna.post("/product/white-label-ai", company="Fake Co").status_code == 403 and "Add a signed partner" not in anna.get("/product/white-label-ai?view=signed").get_data(as_text=True),
      "staff add a partner whose contract was signed before the site: signed list, status page, market sold, no commission; sellers cannot")
# shared deal (Policy 5.12)
r = coord.post("/customers/3", action="share", partner_id=str(ben_id), share="60")
check("where the written agreement is" in r.get_data(as_text=True) and ben.get("/customers/3").status_code == 404, "a shared deal is not recorded without the written agreement")
coord.post("/customers/3", action="share", partner_id=str(ben_id), share="60", share_note="Email of both, 14 Dec")
coord.post("/payments", customer_id="3", amount="1000", currency="USD", date=A.today(), kind="One-time")
pa, pb = anna.get("/payments").get_data(as_text=True), ben.get("/payments").get_data(as_text=True)
check(ben.get("/customers/3").status_code == 200 and "72.00" in pa and "your part: 60%" in pa and "48.00" in pb and "your part: 40%" in pb,
      "shared deal: both see the customer, and one commission is split 60 / 40 (12% of 1,000 = 72 + 48)")
# commission window (Policy 7.2, 7.6)
coord.post("/payments", customer_id="1", amount="1000", currency="USD", date=A.plus(300), kind="Recurring")
coord.post("/payments", customer_id="1", amount="2000", currency="USD", date=A.plus(800), kind="Recurring")
pa = anna.get("/payments").get_data(as_text=True)
with A.app.app_context(): we = A.window_end(1)
check("70.00" in pa and "140.00" not in pa and "after the 24-month commission window" in pa and we in anna.get("/customers/1").get_data(as_text=True) and we[:4] == str(int(A.today()[:4]) + 2),
      "recurring cash earns commission inside the 24 months after the first payment and nothing after")
# ownership dispute (Policy 5.13)
with A.app.app_context(): io_id = A.q1("select id from customers where company='Intro Only GmbH'")["id"]
coord.post(f"/customers/{io_id}", action="approve")
r = ben.post("/disputes", action="open", company="intro only gmbh", product="White-label AI", text="I met their CEO in October, before this entry")
with A.app.app_context(): dp = A.q1("select * from disputes")
bd = ben.get("/disputes").get_data(as_text=True)
check(dp and dp["due"] == A.biz_plus(5) and "Intro Only GmbH" in bd and "Anna" not in bd and "Intro Only GmbH" in anna.get("/disputes").get_data(as_text=True),
      "a seller raises an ownership dispute; decision is due in 5 working days; the owner is not named to the other side")
anna.post("/disputes", action="decide", id="1", outcome="owner", text="mine"); coord.post("/disputes", action="decide", id="1", outcome="claimant")
with A.app.app_context(): check(A.q1("select outcome from disputes")[0] is None, "only the coordinator or management decides, and not without written reasons")
coord.post("/disputes", action="decide", id="1", outcome="claimant", text="The log shows an earlier meeting")
with A.app.app_context(): c = A.q1("select seller_id,rate_one from customers where id=?", io_id); dp = A.q1("select * from disputes")
check(c["seller_id"] == ben_id and c["rate_one"] == 12 and dp["appeal_due"] == A.biz_plus(10) and "The log shows an earlier meeting" in anna.get("/disputes").get_data(as_text=True),
      "the decision moves the customer, both sides read the reasons, and appeal is open for 10 working days")
anna.post("/disputes", action="appeal", id="1", text="My entry has the earlier timestamp")
coord.post("/disputes", action="final", id="1", outcome="owner", text="x")
with A.app.app_context(): check(A.q1("select final_outcome from disputes")[0] is None and A.q1("select appeal_by from disputes")[0] == anna_id, "the appeal goes to management; the coordinator cannot decide it")
boss.post("/disputes", action="final", id="1", outcome="owner", text="First entry wins (5.4)")
with A.app.app_context(): check(A.q1("select seller_id from customers where id=?", io_id)[0] == anna_id, "management's decision on the appeal is final and is applied")
sm = boss.get("/summary").get_data(as_text=True)
# smaller powers (Policy 5.8, 5.9, 6.6)
coord.post("/customers/2", action="rereg")
check("Registered." in anna.post("/customers", company="Second AG", product="White-label AI").get_data(as_text=True), "with the coordinator's consent the former owner registers again before 30 days")
coord.post("/markets", action="extend_hold", country="Spain", days="30")
with A.app.app_context(): h0 = A.q1("select hold_until from markets where country='Spain'")[0]
boss.post("/markets", action="extend_hold", country="Spain", days="45"); boss.post("/markets", action="extend_hold", country="Spain", days="30"); boss.post("/markets", action="extend_hold", country="Spain", days="30")
with A.app.app_context(): check(h0 == A.plus(60) and A.q1("select hold_until from markets where country='Spain'")[0] == A.plus(90), "management extends a market hold once, by at most 30 days; the coordinator cannot")
# transition participant (Policy 10.2)
dana, dana_id = onboard("dana@example.com", "employee", "employee")
coord.post(f"/people/{dana_id}", action="transition", notice_start=A.today(), last_day=A.plus(10))
with A.app.app_context(): check(A.q1("select last_day from users where id=?", dana_id)[0] is None, "only management records that a position is ending")
boss.post(f"/people/{dana_id}", action="transition", notice_start=A.today(), last_day=A.plus(10))
dana.post("/customers", company="Dana Lead BV", product="White-label AI", market="Belgium")
with A.app.app_context(): dl = A.q1("select * from customers where company='Dana Lead BV'")
coord.post(f"/customers/{dl['id']}", action="approve")
check(dl["rate_one"] == 12 and re.search(r"last day is near.*Dana", boss.get("/summary").get_data(as_text=True), re.S) and "Last day of employment" in dana.get("/me").get_data(as_text=True),
      "transition participant: notice dates on record, Seller rate from the first day, and the summary warns before the last day")
r = boss.post(f"/people/{dana_id}", action="contract_a")
boss.post("/documents", owner_id=str(dana_id), kind="Signed contract", title="Contract A", _files={"file": (io.BytesIO(b"pdf"), "a.pdf")})
boss.post(f"/people/{dana_id}", action="contract_a")
with A.app.app_context(): du = A.q1("select role,contract_type,active from users where id=?", dana_id); dl2 = A.q1("select * from customers where id=?", dl["id"])
check("Upload the signed Contract A first" in r.get_data(as_text=True) and du["role"] == "seller" and du["contract_type"] == "A" and dl2["status"] == "approved"
      and dl2["owner_until"] == A.plus(90, dl["ts"]) and dana.get(f"/customers/{dl['id']}").status_code == 200,
      "after signing Contract A the person continues as a commission seller and keeps the customers, with ownership running on")
with A.app.app_context():
    for k in range(30): A.ex("insert into customers(ts,seller_id,company,norm,product,status,stage) values(?,?,?,?,'White-label Legal AI','approved','Introduced')", A.now(), dana_id, f"Bulk {k}", f"bulk{k}")
r = dana.post("/customers", company="One Too Many NV", product="White-label AI")
coord.post(f"/people/{dana_id}", action="limit", max_idle="10"); 
with A.app.app_context(): lim = A.q1("select max_idle from users where id=?", dana_id)[0]
coord.post(f"/people/{dana_id}", action="limit", max_idle="40")
check("registered customers without a meeting" in r.get_data(as_text=True) and lim is None and "Registered." in dana.post("/customers", company="One Too Many NV", product="White-label AI").get_data(as_text=True),
      "the coordinator may raise a person's limit of customers without a meeting, never lower it under 30")
# product names set by the owner (R-88): old names in stored data are carried over
with A.app.app_context():
    A.ex("insert into library(title,product,category,audience,language,internal,filename,stored,ts,current) values('Old name file','Counselina','Other','Sales','en',0,'o.pdf','x',?,1)", A.now())
    A.ex("update users set products='White-label AI,StickyCapture' where id=?", coord_id)
A.init_db()
with A.app.app_context(): moved = A.q1("select product from library where title='Old name file'")[0]; cp = A.q1("select products from users where id=?", coord_id)[0]
bh = boss.get("/").get_data(as_text=True)
check(moved == "White-label Legal AI" and cp == "White-label AI,OP Capture SDK" and all(x in bh for x in ("White-label Legal AI", "OP Inference", "Bokamo Social Media", "Bokamo Phone")) and not any(x in bh for x in ("Counselina", "StickyCapture", "Original Pictures<"))
      and 'href="/product/white-label-legal-ai"' in boss.get("/search?q=counselina").get_data(as_text=True) and "?view=negotiation" not in boss.get("/product/bokamo-social-media").get_data(as_text=True) and "?view=negotiation" not in boss.get("/product/bokamo-phone").get_data(as_text=True)
      and "Bokamo" not in boss.get("/customers").get_data(as_text=True).split('name="product"')[1].split("</select>")[0] and 'href="/product/bokamo-phone"' in boss.get("/search?q=" + "بوکامو فون").get_data(as_text=True),
      "products carry the owner's names (White-label Legal AI, OP Inference, Bokamo Social Media, Bokamo Phone); old names move over; the two Bokamo entries are information only")
# archive and delete (R-86): management only; hidden everywhere, restorable; files, contracts and status pages can then be deleted for good
with A.app.app_context(): fid = A.q1("select id from library where title='WL one-pager'")["id"]
no = coord.post("/archive", kind="file", id=str(fid), action="archive").status_code
boss.post("/archive", kind="file", id=str(fid), action="archive", back="/library")
gone = "WL one-pager" not in boss.get("/library").get_data(as_text=True) and "WL one-pager" not in anna.get("/product/white-label-ai?view=docs").get_data(as_text=True) and "WL one-pager" in boss.get("/archive").get_data(as_text=True)
boss.post("/archive", kind="file", id=str(fid), action="restore")
check(no == 403 and gone and "WL one-pager" in anna.get("/library").get_data(as_text=True) and "Yes, archive it" in boss.get("/library").get_data(as_text=True) and "Yes, archive it" not in coord.get("/library").get_data(as_text=True),
      "management archives a file: it disappears for everyone, shows on the Archive page and comes back on restore; nobody else can archive")
boss.post("/archive", kind="customer", id="3", action="archive"); boss.post("/archive", kind="payment", id="2", action="archive")
ap2 = anna.get("/payments").get_data(as_text=True); ac = anna.get("/customers").get_data(as_text=True)
boss.post("/archive", kind="customer", id="3", action="restore"); boss.post("/archive", kind="payment", id="2", action="restore")
with A.app.app_context(): st3 = A.q1("select status from customers where id=3")[0]
check("Lead One Ltd" not in ac and "72.00" not in ap2 and st3 == "approved" and "72.00" in anna.get("/payments").get_data(as_text=True),
      "an archived customer leaves the lists and an archived payment earns no commission; restoring brings back the earlier state")
boss.post("/archive", kind="customer", id="3", action="archive"); boss.post("/archive", kind="customer", id="3", action="delete")
boss.post("/archive", kind="file", id=str(fid), action="delete")
with A.app.app_context(): kept = A.q1("select count(*) from customers where id=3")[0]; still = A.q1("select count(*) from library where id=?", fid)[0]
boss.post("/archive", kind="customer", id="3", action="restore")
boss.post("/archive", kind="file", id=str(fid), action="archive"); boss.post("/archive", kind="file", id=str(fid), action="delete")
with A.app.app_context(): check(kept == 1 and still == 1 and A.q1("select count(*) from library where id=?", fid)[0] == 0 and A.q1("select count(*) from audit where action='deleted for good'")[0] == 1,
      "deleting for good works only on an archived file, contract or status page, never on customers or payments, and is logged")
z = boss.get("/export"); check(z.status_code == 200 and z.data[:2] == b"PK" and b"correct-horse" not in z.data, "export works, without passwords")
boss.post(f"/people/{anna_id}", action="end", end=A.today())
check("Sign in" in anna.get("/customers").get_data(as_text=True), "access is closed when a seller leaves")
with A.app.app_context(): n = A.q1("select count(*) from audit")[0]
check(n > 15, f"sensitive actions are logged ({n} entries)")
print(f"\nALL {ok} CHECKS PASSED")
