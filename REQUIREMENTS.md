# Requirements and their real status

One line per owner decision. Source: the owner's voice and chat sessions of 11 to 14 Dec 2026 and PRD v1.1.
"Check" names the line in `test_flow.py` that proves it. Last reviewed at v0.2.0.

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
| R-13 | Only management uploads price lists | IMPLEMENTED_UNVERIFIED | Rule is in `library_new`; no check yet |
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
| R-26 | 30-day extensions, only during contract negotiation | VERIFIED | Checks "extension refused before negotiation", "30-day extension during negotiation" |
| R-27 | White-label: market held 60 days from contract negotiation; sold on signature | VERIFIED | Checks "negotiation holds the market", "signature marks the market as sold" |
| R-28 | Expired market hold frees the market again | IMPLEMENTED_UNVERIFIED | In `sweep`; no check yet |
| R-29 | 30 days' wait before the same seller registers a released customer again | VERIFIED | Check "same seller must wait 30 days" |
| R-30 | At most 30 registered customers without a meeting | IMPLEMENTED_UNVERIFIED | No check yet |
| R-31 | Each customer shows a stage the seller changes with one tap | VERIFIED | Stage change is used in several checks |
| R-32 | Seller sets the next follow-up date; reminded on that day inside the platform | VERIFIED | Check "follow-up reminder shows on the seller's home page" |
| R-33 | Follow-up and ownership reminders by email | IMPLEMENTED_UNVERIFIED | Command `remind` exists; needs a mail server and a daily schedule |
| R-34 | Short activity report form (customer, type, result, next step) | VERIFIED | Used in check for R-32 |
| R-35 | Coordinator sees the monthly advance conditions of a young specialist | IMPLEMENTED_UNVERIFIED | Counts are shown; no check on the numbers yet |
| R-36 | Project status page with the steps up to launch; updated by staff | VERIFIED | Check "partner cannot edit the status" |
| R-37 | Partner, the seller of the deal, coordinator and management see the status | VERIFIED | Checks "partner sees the daily status", "the seller of the deal sees it too" |
| R-38 | Coordinator records payments received; seller sees own payments and locked rate | VERIFIED | Check "seller sees payment and commission at the locked rate" |
| R-39 | Monthly statement prepared by coordinator and approved by management before payment | PARTIAL | Statement can be filed as a document. No approval step in the platform |
| R-40 | Access is closed when a seller leaves; customers handled per the Policy | PARTIAL | Access: check "access is closed when a seller leaves". Customers: only the automatic release; no leaver report |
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
| R-52 | Second way to find things: by who it concerns. The Menu gets entries per group (six groups, one per role, owner confirmed 14 Dec: management, coordinator, salaried sales staff, commission sellers, specialists, partners. Partners are the paying customers who signed with us. "Specialists" is the proposed short name for young specialists with advance), each leading to everything for that group, instead of today's flat list of pages (Customers, Reports, Projects, Payments, Markets, Rates, Contracts, People, Log) | NOT_IMPLEMENTED | Owner, 14 Dec, while trying v0.2.0. Home is already organised by product (R-49); the menu is not organised by group. Collected for the next batch; owner is still listing points |
| R-53 | The Library entry in the menu: owner unsure it should be called "Library"; keep it for now | OPEN_DECISION | Owner, 14 Dec |
| R-54 | In every product, the Partners view shows two lists: active partners (companies that signed, with their market and status) and potential partners or leads (still being talked to or in negotiation), like "Prospective / Active" on opdata.cc | NOT_IMPLEMENTED | Owner, 14 Dec. Today the Partners view shows projects and the white-label market list only; leads appear only as customers in the Sales view |
| R-55 | Product page: replace the "Sales" and "Partners" tabs with two plain ones: "In negotiation" (everyone still on the way, from introduction to contract talks) and "Signed" (partners who signed a contract with us, with their projects and markets) | NOT_IMPLEMENTED | Owner decided 14 Dec ("one for partners we signed with, one for in negotiation"). Replaces the tab layout of v0.2.0; build together with R-54, which it settles |
| R-56 | Tapping a signed partner (for example a market row: Austria, Canada, Turkey) opens that partner's status page. The status is split into four sections, each with its own state: Contract (signed or not), Payment (upfront and later payments), Administrative (company registration, App Store and Google Play accounts, Stripe connection), Technical (what the partner specifically asked for, technical notes and state) | NOT_IMPLEMENTED | Owner, 14 Dec; he agreed to the shape: each section has items with three states (not started, in progress, done), a date and a one-line note, and an overall progress bar on top. Items: Contract (draft sent, partner signed, we signed, signed file), Payment (upfront invoice, upfront received with amount and date, next payment due), Administrative (partner company registration, App Store account, Google Play account, Stripe connection, logo and brand name received), Technical (partner's special requests as free notes, build, testing, store submission and approval, launch). Today: one flat list of ten steps per project, and market rows are not links |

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

## Counts at v0.2.0 (Phase 1, 56 lines)
VERIFIED 32 · IMPLEMENTED_UNVERIFIED 8 · PARTIAL 6 · NOT_IMPLEMENTED 7 · BLOCKED 1 · OPEN_DECISION 2. Recount when lines change.
