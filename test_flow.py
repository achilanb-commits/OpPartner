"""End-to-end check of the main Phase 1 flows. Run:  python test_flow.py"""
import os, re, io, tempfile, sys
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
    boss.post(f"/people/{uid}", action="activate")
    assert u.login(email, "long-password-1"), "login after activation"
    return u, uid

anna, anna_id = onboard("anna@example.com", "seller", "seller"); check(True, "seller: invite, details, approval, signed contract, access")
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
anna.post("/customers", company="Second AG", product="Counselina")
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
boss.post("/library/new", title="Counselina deck", product="Counselina", category="Sales presentation", audience="Sales", language="en",
          _files={"file": (io.BytesIO(b"x"), "c.pdf")})
lib = anna.get("/library").get_data(as_text=True)
check("WL deck" in lib and "Secret plan" not in lib and "Counselina deck" not in lib, "library: only own products, no internal items")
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
r = anna.post("/customers", company="Second AG", product="Counselina")
check("30 days after it was released" in r.get_data(as_text=True), "same seller must wait 30 days to register again")

ph = anna.get("/product/white-label-ai").get_data(as_text=True)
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
check(anna.get("/product/counselina").status_code == 404, "a seller cannot open a product that is not in the contract")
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
coord.post(f"/people/{ben_id}", action="edit", products=["White-label AI", "Counselina"], rate_group="referrer", lang="en")
with A.app.app_context(): bu = A.q1("select products,rate_group from users where id=?", ben_id)
check("Counselina" in bu["products"] and bu["rate_group"] == "seller", "coordinator sets data room access; the rate group stays with management (Policy 13.1)")
bh = boss.get("/").get_data(as_text=True); ah = anna.get("/").get_data(as_text=True)
check(all(f'href="/group/{r}"' in bh for r in ("admin", "coordinator", "employee", "seller", "specialist", "partner")) and 'href="/customers"' not in bh.split("</header>")[0],
      "management menu: six groups of people, no flat list of pages")
check('href="/me"' in ah and "/group/" not in ah and anna.get("/group/seller").status_code == 403, "seller menu: 'My work', and no access to the groups")
gs = boss.get("/group/seller").get_data(as_text=True)
check("Anna" in gs and "Ben" not in gs and "Farhad" not in gs and "Ben" in boss.get("/group/specialist").get_data(as_text=True), "each group page lists only its own people")
check("Example GmbH" in boss.get(f"/people/{anna_id}").get_data(as_text=True), "a person's page gathers their customers, reports, payments and contracts")
boss.post("/library/new", title="WL prices 2027", product="White-label AI", category="Price list", audience="Sales", language="en", _files={"file": (io.BytesIO(b"p"), "p.pdf")})
pr = anna.get("/rates").get_data(as_text=True)
check('class="yes">✓ Price list' in anna.get("/product/white-label-ai").get_data(as_text=True), "a part of the pack turns to 'have' once its file is added")
check("WL prices 2027" in pr and "Commission rates" in pr and "Counselina" not in pr, "'Prices and commissions' shows the price lists of the seller's products and the rates")
check(coord.post("/library/new", title="x", product="Counselina", category="Price list", audience="Sales", language="en", _files={"file": (io.BytesIO(b"p"), "p.pdf")}).status_code == 403,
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
ben.post("/customers", company="Ben Lead SA", product="Counselina"); 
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
z = boss.get("/export"); check(z.status_code == 200 and z.data[:2] == b"PK" and b"correct-horse" not in z.data, "export works, without passwords")
boss.post(f"/people/{anna_id}", action="end", end=A.today())
check("Sign in" in anna.get("/customers").get_data(as_text=True), "access is closed when a seller leaves")
with A.app.app_context(): n = A.q1("select count(*) from audit")[0]
check(n > 15, f"sensitive actions are logged ({n} entries)")
print(f"\nALL {ok} CHECKS PASSED")
