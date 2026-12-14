# Requirements and their real status

One line per owner decision. Source: the owner's voice and chat sessions of 11 to 14 Dec 2026 and PRD v1.1.
"Check" names the line in `test_flow.py` that proves it. Last reviewed at v0.7.0.

Context gap: earlier conversations about opdata.cc and about the Deutschtec bot were not available when this list
was written. Requirements that live only there are not in this list yet.

## Phase 1

| ID | Requirement | Status | Evidence, or what is missing |
| --- | --- | --- | --- |
| R-01 | Separate site; opdata.cc is not changed | VERIFIED | Own repository and own deployment |
| R-02 | Final name and domain: oppartner.cc or opsales.cc | OPEN_DECISION | Name is one setting (`SITE_NAME`) |
| R-03 | Six roles: management, coordinator, salaried seller, commission seller, young specialist, partner | VERIFIED | Checks "seller cannot see people or the log", "partner has no access to the Register" |
| R-04 | Everyone sees only their own data | VERIFIED | Checks "another seller cannot open the customer", "contracts: own only", "an unrelated seller does not" |
| R-05 | Management can define who has access to what | PARTIAL | Per user: role, products, rate group. No finer switches per page |
| R-06 | Technical team has no login in Phase 1 (they report in Slack) | VERIFIED | No such role exists |
| R-07 | Two-step login for everyone | PARTIAL | Password plus emailed code works in tests. Real email sending is untested (no mail server yet). No SMS codes |
| R-08 | Sensitive actions are logged with name and time | VERIFIED | Check "sensitive actions are logged" |
| R-09 | Library: videos, decks, price lists, certificates, contract drafts, policy; by product, audience, language; search | VERIFIED | Check "library: only own products, no internal items" |
| R-10 | Only the newest version of an item is shown; older ones are kept | VERIFIED | Check "only the newest version is shown" |
| R-11 | Internal items only for management and coordinator | VERIFIED | Check "internal file cannot be opened by direct link" |
| R-12 | Only management changes commission rates; every change dated and kept | VERIFIED | Check "coordinator cannot change rates" |
| R-13 | Only management uploads price lists | VERIFIED | Check "only management can add a price list" |
| R-14 | A customer keeps the rate of its registration day | VERIFIED | Check "rate change applies to new customers only" |
| R-15 | All contracts in one place: drafts, signed seller and partner contracts, partner company documents | VERIFIED | Documents per person; drafts in the library |
| R-16 | Onboarding: coordinator invites and picks contract type and products; person enters details and bank account; management approves | VERIFIED | Check "seller: invite, details, approval, signed contract, access" |
| R-17 | Contract is signed inside the platform through DocuSign, no PDFs by hand | NOT_IMPLEMENTED | Stand-in: contract is sent through DocuSign by hand and the signed copy uploaded. Needs the company's DocuSign API keys |
| R-18 | Contract text is filled in automatically from the person's details | NOT_IMPLEMENTED | |
| R-19 | Bank details are visible to management and to the coordinator | IMPLEMENTED_UNVERIFIED | Person page is open to both roles; no check yet |
| R-20 | Consent to store personal and bank data at sign-up | VERIFIED | Sign-up is refused without it (same check as R-16) |
| R-21 | Seller registers a customer; time set by the system and never editable | VERIFIED | Check "seller registers a customer"; no edit route exists |
| R-22 | Duplicate: "already registered, not free before [date]" without naming the owner | VERIFIED | Check "duplicate is refused without naming the owner" |
| R-23 | Coordinator approves or rejects a registration | VERIFIED | Check "approval starts 90 days" |
| R-24 | Customer the Company already knew is marked "Company" and earns the referrer rate | IMPLEMENTED_UNVERIFIED | No check yet |
| R-25 | 90 days of ownership; released automatically afterwards | VERIFIED | Check "ownership is released automatically after it ends" |
| R-26 | 30-day extensions, as Policy 5.6: only when a meeting is logged and a demo, price offer or contract negotiation was logged in the last 30 days | VERIFIED | v0.5.0. Checks "extension refused without a logged meeting and recent progress", "a stage change alone does not earn an extension", "30-day extension once a meeting and recent progress are logged" |
| R-27 | White-label: market held 60 days from contract negotiation; sold on signature | VERIFIED | Checks "negotiation holds the market", "signature marks the market as sold" |
| R-28 | Expired market hold frees the market again | IMPLEMENTED_UNVERIFIED | In `sweep`; no check yet |
| R-29 | 30 days' wait before the same seller registers a released customer again | VERIFIED | Check "same seller must wait 30 days" |
| R-30 | At most 30 registered customers without a meeting | IMPLEMENTED_UNVERIFIED | No check yet |
| R-31 | Each customer shows a stage the seller changes with one tap | VERIFIED | Stage change is used in several checks |
| R-32 | Seller sets the next follow-up date; reminded on that day inside the platform | VERIFIED | Check "follow-up reminder shows on the seller's home page" |
| R-33 | Follow-up and ownership reminders by email | IMPLEMENTED_UNVERIFIED | Command `remind` exists; needs a mail server and a daily schedule |
| R-34 | Short activity report form (customer, type, result, next step) | VERIFIED | Used in check for R-32 |
| R-35 | Coordinator sees the monthly advance conditions of a young specialist | VERIFIED | Part of the advance record, R-65 |
| R-36 | Project status page with the steps up to launch; updated by staff | VERIFIED | Check "partner cannot edit the status" |
| R-37 | Partner, the seller of the deal, coordinator and management see the status | VERIFIED | Checks "partner sees the daily status", "the seller of the deal sees it too" |
| R-38 | Coordinator records payments received; seller sees own payments and locked rate | VERIFIED | Check "seller sees payment and commission at the locked rate" |
| R-39 | Monthly statement prepared by coordinator and approved by management before payment | PARTIAL | Statement can be filed as a document. No approval step in the platform |
| R-40 | Access is closed when a seller leaves; customers handled per the Policy | PARTIAL | Access: check "access is closed when a seller leaves". Customers: only the automatic release; no leaver report, and Policy 14.1(b) (at most 90 days after the end date, no extension) is not enforced |
| R-41 | English, German, Arabic, Persian, Turkish; right-to-left where needed | PARTIAL | Persian checked by test and by eye. German, Arabic and Turkish texts not reviewed by a native speaker |
| R-42 | Works on phone and desktop; can be added to the home screen | IMPLEMENTED_UNVERIFIED | Checked by eye at phone width only |
| R-43 | All data can be exported | VERIFIED | Check "export works, without passwords" |
| R-44 | Regular backup | NOT_IMPLEMENTED | Belongs to the production server |
| R-45 | Hosting in the EU for personal data | PARTIAL | Test site runs in Frankfurt. Production server not chosen |
| R-46 | A test site the owner can try, with sample data only | VERIFIED | https://oppartner-test.onrender.com (free plan, data resets on every restart) |
| R-47 | Every change committed to GitHub with a version; earlier versions never deleted | VERIFIED | `CHANGELOG.md` and the commit history from v0.1.0 |
| R-48 | A Menu button on every page; the menu lists the pages and has a Language item to choose the language | VERIFIED | Check "every page has a Menu button with all pages, the five languages and sign out" (owner, 14 Dec, after first try of the test site) |
| R-49 | Finding things must be easy for a person, organised like opdata.cc: first choose the product (White-label AI, StickyCapture, ...), then the view (partners, sales people); inside a product you see everything that belongs to it and what is still missing, instead of mixed lists | VERIFIED | Home page starts from product cards; each product page has Sales and Partners views with its customers, deal stages, projects, markets, files and a have/missing list. Checks "product page gathers...", "product page shows what we have and what is missing", "a seller cannot open a product that is not in the contract", "partner sees only the partner view with his own project". Owner has not yet confirmed it is what he meant |
| R-50 | The site should look better: more graphic, less plain text | VERIFIED | v0.2.0 look. Owner, 14 Dec: "the look is OK" |
| R-51 | Bring all the content of opdata.cc into this site so its information is current | BLOCKED | Blocked on access: opdata.cc is behind a login and its files and list have not been handed over. Needs an export from Mahdi (files plus title, product, audience, language, date, internal flag). Must go to the production site, not the public test site (weak test password, data resets, some items are internal). No import tool written yet |
| R-52 | Second way to find things: by who it concerns. The Menu has six groups, one per role (owner confirmed 14 Dec): management, coordinator, our sales staff, commission sellers, specialists, partners. Partners are the paying customers who signed with us. Each group leads to its people, and a person's page gathers their customers, reports, payments and contracts. The old flat pages left the menu and are reached from inside (owner agreed 14 Dec) | VERIFIED | v0.3.0. Checks "management menu: six groups of people, no flat list of pages", "each group page lists only its own people", "a person's page gathers...", "seller menu: 'My work', and no access to the groups". Owner has not yet looked at it |
| R-53 | The Library entry in the menu: owner unsure it should be called "Library"; keep it for now | OPEN_DECISION | Owner, 14 Dec |
| R-54 | In every product: active partners (signed) and potential partners or leads (still being talked to), like "Prospective / Active" on opdata.cc | VERIFIED | Settled by R-55: the "In negotiation" tab is the list of potential partners, the "Signed partners" tab the active ones. Same checks as R-55 |
| R-55 | Product page: two plain tabs instead of "Sales" and "Partners": "In negotiation" (everyone still on the way, from introduction to contract talks) and "Signed partners" (those who signed with us, with their status and markets). Owner decided 14 Dec | VERIFIED | v0.3.0. Check "product page: 'In negotiation' lists open deals, 'Signed partners' lists signed ones". Owner has not yet looked at it |
| R-56 | Tapping a signed partner (also a sold market row) opens its status page. Four sections, each with items in three states plus date and note, and an overall progress bar: Contract (draft sent, partner signed, we signed, signed file), Payment (upfront invoice, upfront received, next payment due; payments received are listed), Administrative (partner company registration, App Store account, Google Play account, Stripe connection, logo and brand name), Technical (build, testing, store submission, store approval, launch; partner's special requests as free notes). Owner agreed the shape 14 Dec | VERIFIED | v0.3.0. Checks "status page has four sections...", "partner's special requests are recorded...", "a signed partner links to its status page, with progress", "a sold market row opens that partner's status page". Owner has not yet looked at it |
| R-57 | Menu entry "Prices and commissions": the price lists of each product, product by product, and the commission rates in the same place, because both change over time | VERIFIED | v0.3.0. Check "'Prices and commissions' shows the price lists of the seller's products and the rates" (owner, 14 Dec) |
| R-58 | Search at the top of the home page: by typing a name you reach a customer, signed partner, person or file directly (proposed to the owner, who approved it 14 Dec) | VERIFIED | v0.4.0. Checks "search finds a seller's own customers and never another seller's", "people are searchable by staff only" |

### Gap check of 14 Dec: site against the Sales Network Policy (SN-01) and the coordinator's job description
Asked for by the owner. Lines R-59 to R-64 were closed in v0.4.0. In v0.5.0 the owner said "continue": R-62, R-66, R-70, R-71 and R-74 were closed, R-65 and R-69 partly. In v0.6.0 the owner said "fix it yourself, your judgement is fine": R-67, R-68, R-72, R-73, R-75 and R-76 were closed. Still partial from this list: R-65, R-69, R-77.

| ID | Requirement | Status | Evidence, or what is missing |
| --- | --- | --- | --- |
| R-59 | Register entry holds country, website, contact person's role and date of first contact (Policy 5.2) | VERIFIED | v0.4.0. Check "the entry holds country, website, contact role and first contact" |
| R-60 | Rejecting a registration, or marking it "Company", needs a written reason that the seller can see (Policy 5.3, 5.7) | VERIFIED | v0.4.0. Checks "rejecting a registration needs a written reason", "the seller sees the reason" |
| R-61 | Before approaching a customer a seller can ask whether it is free; answer "free", "owned" or "Company", never the owner's name (Policy 5.14) | VERIFIED | v0.4.0, inside Search, exact company name only. Checks "a seller can ask whether a company is free...", "an unregistered company is reported as free" |
| R-62 | Nobody registers a white-label customer for a Sold market; for a market under negotiation the seller is told so (Policy 6.3, 6.5) | VERIFIED | Checks "white-label customer for a sold market is not registered", "seller is told when the market is under negotiation" |
| R-63 | A sales pack is: introduction, video, questions and answers, demo, pricing, reference customer (Policy 12.2); the have/missing list follows this | VERIFIED | v0.4.0. Checks "product page lists the six parts of a sales pack...", "a part of the pack turns to 'have'..." |
| R-64 | The coordinator sets each person's data room access; rate groups stay with management (Policy 13.1) | VERIFIED | v0.4.0. Check "coordinator sets data room access; the rate group stays with management" |
| R-65 | Advance of a young specialist (Policy 9): each month's gate figures, the coordinator's recorded decision, management's approval and payment (capped at 1,000 a month, months 1 to 3), total paid, what is still to set off, closing date at the end of month 6, and closing the file | PARTIAL | v0.5.0. Seven checks, from "no advance is paid before the coordinator has recorded the gate decision" to "closing with an open balance releases the customers that have not signed". Missing: the set-off uses the indicative commission, not an approved statement (P2-01); the 12-month protection after full repayment (9.9) is only stated on screen, not enforced; no "illness or holidays" exception (9.5) |
| R-66 | Role in the deal, seller or referrer, entered at registration and confirmed by the coordinator; a seller who only introduces earns the referrer rate (Policy 7.3) | VERIFIED | v0.5.0. Checks "a seller who only introduces gets the referrer rate for that deal", "coordinator confirms the role; the rate follows..." |
| R-67 | Shared deals: two participants share one customer and one commission; the coordinator records the split (Policy 5.12) | VERIFIED | v0.6.0. The coordinator records the second person, the split and where the written agreement is; both see the customer and each sees their own part. Checks "a shared deal is not recorded without the written agreement", "shared deal: both see the customer, and one commission is split 60 / 40" |
| R-68 | Ownership disputes: decision with written reasons within 5 business days, appeal to management within 10 (Policy 5.13) | VERIFIED | v0.6.0, page "Disputes". Four checks, from "a seller raises an ownership dispute..." to "management's decision on the appeal is final and is applied". Limits: business days are Monday to Friday, public holidays are not known; a late decision is flagged in the weekly summary, not blocked |
| R-69 | Refunds and chargebacks reverse the commission (Policy 8.6) | PARTIAL | v0.5.0: staff mark a payment refunded and its commission shows as reversed (check "a refunded payment reverses its commission; only staff can mark it"). Deducting it from the next payments belongs to the statement (P2-01) |
| R-70 | Extension exactly as Policy 5.6 | VERIFIED | Same as R-26 |
| R-71 | Files marked "Customer-ready" may be given to customers; everything else is for the participant only (Policy 12.3) | VERIFIED | v0.5.0. Check "files can be marked customer-ready" |
| R-72 | Commission window: commission stops on cash received more than 24 months after the customer's first payment (Policy 2, 7.2, 7.6) | VERIFIED | v0.6.0, for the indicative figure. Check "recurring cash earns commission inside the 24 months after the first payment and nothing after". The approved statement is still P2-01 |
| R-73 | Onboarding checks by the coordinator are recorded: candidate list, sanctions check, conflict of interest, contract type and the rest of form part E (Tools SN-05). Access is not opened before the sanctions check is ticked | VERIFIED | v0.6.0. Check "access is not opened before the sanctions check is ticked; the checklist records who ticked and when" |
| R-74 | Coordinator's weekly summary for management (new registrations, newly signed, payments, registrations waiting, ownership ending, project steps without news for two weeks) and who has not reported (job description) | VERIFIED | v0.5.0, under Tools. Check "weekly summary: new registrations, payments and who has not reported; staff only" |
| R-75 | Transition participants: notice period dates and last working day on record; Seller rate from the first day; customers stay with them after the last day if they sign Contract A (Policy 10.2, Contract B Part 2) | VERIFIED | v0.6.0. Only management records the dates. Checks "only management records that a position is ending", "transition participant: notice dates on record, Seller rate from the first day...", "after signing Contract A the person continues as a commission seller and keeps the customers...". If Contract A is not signed, management closes access by hand as before |
| R-76 | Smaller powers: management extends a market hold once by up to 30 days (6.6); coordinator may raise the 30-customer limit (5.9) and allow earlier re-registration (5.8) | VERIFIED | v0.6.0. Checks "management extends a market hold once, by at most 30 days; the coordinator cannot", "the coordinator may raise a person's limit...", "with the coordinator's consent the former owner registers again before 30 days" |
| R-77 | Introducer bonus: who introduced a seller is on record and visible; the 1% for 12 months is calculated (Policy 7.5, Schedule A) | PARTIAL | The introducer is stored at invitation and shown on the person's page (no check). Calculation is P2-02 |
| R-78 | The contract draft of a product has its place on the product page, next to the price list and the sales deck, so sales people find it there. The real contract is not put on the test site; a placeholder holds the place until the real file replaces it on the production site (owner, 14 Dec 2026) | PARTIAL | v0.6.1. The place works (check "a contract draft added for sales shows on the product page..."); the test site shows a sample file "Sample: white-label contract draft". Missing: the real file, on the production site |
| R-79 | The list "what we have and what is missing" (sales pack) belongs under "In negotiation" only. Under "Signed partners" it has no meaning and is not shown; that tab keeps only the files for partners (owner, 14 Dec 2026) | VERIFIED | v0.6.2. Check "the sales pack list (have / missing) shows under 'In negotiation' only..." |
| R-80 | Under "Signed partners" there is a "+" to add a partner whose contract was signed before this site existed (four or five such contracts exist) (owner, 14 Dec 2026) | VERIFIED | v0.6.3. Management or the coordinator enters company, market, contact and signature date; the partner gets a status page, the white-label market becomes Sold, and no commission is calculated. Check "staff add a partner whose contract was signed before the site...". Open point for the owner: whether any of these old contracts should carry commission for a seller |
| R-81 | The language must not jump back to English while working (owner, 14 Dec 2026) | IMPLEMENTED_UNVERIFIED | v0.6.3. Likely cause: each update of the test site resets its data, and the language was read from the user record. Now the language chosen in the browser comes first (check "the chosen language stays when the user record is reset..."). Not yet confirmed by the owner on his phone; if the jump was the phone keyboard and not the page, this does not fix it |
| R-82 | When management or the coordinator registers a customer, the seller is chosen in two steps: first the type of seller (our sales staff, commission sellers, specialists), then the name (owner, 14 Dec 2026) | IMPLEMENTED_UNVERIFIED | v0.6.3. The two lists are on the form (same check); the filtering of names by type runs in the browser and has no automated check. A seller who is not in the system yet is added by invitation first |
| R-83 | Search must find things by product name, typed as people type it: "white label", "white-label", or in Persian (owner found on 14 Dec 2026 that searching "white label" returned nothing) | VERIFIED | v0.6.5. Cause: search looked only at company, contact, market and file titles, and needed the exact spelling. Now spaces, hyphens and half-spaces are ignored, each product has its Persian and common spellings, and the product itself is a result. Check "search finds a product, its customers and its files when the product is typed with a space, a hyphen or in Persian..." |
| R-84 | A person who receives the login details in a message must be able to sign in by copying them (a tester could not sign in on 14 Dec 2026: "Wrong email or password") | IMPLEMENTED_UNVERIFIED | v0.6.6. Likely cause: a space or line break copied with the password; the form compared it exactly. Now spaces around the email and the password are ignored and the phone does not capitalise or correct the fields. Check "login accepts an email or password pasted with spaces or a line break around it...". Not yet confirmed by the tester; other causes (wrong characters, 15-minute lock after 5 tries) would show the same or a "Too many attempts" message |
| R-85 | A seller works only with the products in the contract: sees only those products, files and price lists, and registers customers only for them (Policy 3.3; owner asked on 14 Dec 2026 how this works) | VERIFIED | v0.6.7. Seeing was already limited (checks "library: only own products...", "a seller cannot open a product that is not in the contract"). The gap found: a customer could be registered for any product. Closed: check "a seller registers customers only for the products in the contract...". On the test site every sample person has all products, so the limit is not visible there until management unticks products on a person's page |
| R-86 | Management can remove what it wants: beside every file, contract, customer, payment and partner status page there is an "Archive" control, and things can also be deleted (owner, 14 Dec 2026: "whatever we want to delete or archive") | VERIFIED | v0.7.0. Management only. Archive hides the item everywhere, keeps it on record and logs it; the "Archive" page (management tools) restores it. From that page an archived file, contract or status page can be deleted for good. Customers and payments are archive-only because commission records hang on them. Three checks, from "management archives a file..." to "deleting for good works only on an archived file, contract or status page...". Not covered: people (their access is closed instead), reports, notes |

## Phase 2 (deferred by the owner, "no hurry")

| ID | Requirement | Status |
| --- | --- | --- |
| P2-01 | Automatic monthly commission statement: cash received, rate, split, clawback, advance deduction, 17% / 9% cap | DEFERRED_BY_OWNER |
| P2-02 | Introducer bonus (1% for 12 months) and coordinator share (1%) in the statement | DEFERRED_BY_OWNER |
| P2-03 | Seller sees how much was received, how commission was calculated, how much was paid | DEFERRED_BY_OWNER (indicative figure exists, R-38) |
| P2-04 | Reminders through the Deutschtec bot; nothing by hand | DEFERRED_BY_OWNER |
| P2-05 | Weekly report reminder for employees and young specialists | DEFERRED_BY_OWNER |
| P2-06 | Commission-only sellers: one short friendly message after two weeks without activity | DEFERRED_BY_OWNER |
| P2-07 | Bot drafts the daily project status from Slack; coordinator approves before the partner sees it | DEFERRED_BY_OWNER |
| P2-08 | Seller reports by voice; bot turns it into text | DEFERRED_BY_OWNER |
| P2-09 | Short daily voice summary for the owner | DEFERRED_BY_OWNER |
| P2-10 | Messages by WhatsApp, Telegram, email and in the platform, each user's choice, in the user's language | DEFERRED_BY_OWNER |

## Later, each with its own PRD

| ID | Requirement | Status |
| --- | --- | --- |
| L-01 | Partner management after launch (sales, revenue, share, advertising) on the same site | DEFERRED_BY_OWNER |
| L-02 | Bot joins meetings and writes the minutes into the platform | DEFERRED_BY_OWNER |

## Counts at v0.7.0 (Phase 1, 86 lines)
VERIFIED 61 · IMPLEMENTED_UNVERIFIED 9 · PARTIAL 10 · NOT_IMPLEMENTED 3 · BLOCKED 1 · OPEN_DECISION 2. Recount when lines change.
