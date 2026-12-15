# Versions

Every change is saved here as a new version. Older versions are never deleted and can be restored at any time.

## v0.9.2 (15 Dec 2026)
- `docs/`: PRD v2.0, user flows and wireframes for the technical team, all describing v0.9.1. No change to the site.

## v0.9.1 (14 Dec 2026)
- Added "Bokamo Phone" to the products, as information only like Bokamo Social Media (R-88). 107 checks pass.

## v0.9.0 (14 Dec 2026)
- Product names as the owner set them (R-88): White-label Legal AI (was Counselina), OP Inference (new),
  Bokamo Social Media (was Original Pictures). StickyCapture is removed: it was OP Capture SDK. Stored data moves
  to the new names on start-up. Search still finds "Counselina". 107 checks pass.

## v0.8.2 (14 Dec 2026)
- A library item can be a link to a video instead of a file (https only). OP Data has a sixth group, "Video link",
  and always shows all six groups (R-87). 106 checks pass.

## v0.8.1 (14 Dec 2026)
- The new tab is called "OP Data". Its format groups are PDF, PowerPoint, Video, Word and Excel, Other files
  (owner's wording, R-87). 105 checks pass.

## v0.8.0 (14 Dec 2026)
- Product page: new "Documents" tab with every file of the product, filtered by audience and by format, in the
  language of the site first (R-87). Files and the have / missing list moved there from the other two tabs.
  Partners now have two tabs: "Signed partners" and "Documents".
- Sample files on the test site are real one-line PDFs or text files, so the format filter can be seen. 104 checks pass.

## v0.7.0 (14 Dec 2026)
- Archive and delete, for management only (R-86): an "Archive" control beside every file, contract, customer, payment
  and status page; an Archive page to restore; files, contracts and status pages can then be deleted for good.
  Every such action is in the log. 101 checks pass.

## v0.6.7 (14 Dec 2026)
- A customer can be registered only for a product that is in the seller's contract; the form lists only those
  products (R-85, Policy 3.3). 98 checks pass.

## v0.6.6 (14 Dec 2026)
- Login: spaces or a line break copied around the email or password no longer cause "Wrong email or password";
  phones no longer capitalise or auto-correct the two fields (R-84). 97 checks pass.

## v0.6.5 (14 Dec 2026)
- Search fix (R-83): a product name now finds the product, its customers, partners and files, whether typed with a
  space, a hyphen or in Persian. Before, "white label" found nothing. 96 checks pass.

## v0.6.4 (14 Dec 2026)
- `HANDOFF.md`: note for the technical owner on what this is, what production still needs, and how to bring it up.
  No change to the site itself.

## v0.6.3 (14 Dec 2026)
- "Signed partners" has a "+ Add a signed partner" for contracts signed before the site existed: it creates the
  partner's status page and marks the white-label market as sold; no commission is calculated (R-80).
- The language chosen in the browser now comes first, so it no longer falls back to English when the test site
  resets its data (R-81).
- Registering a customer as staff: choose the type of seller first, then the name (R-82). 95 checks pass.

## v0.6.2 (14 Dec 2026)
- Product page: the sales pack list (have / missing) shows under "In negotiation" only. "Signed partners" keeps
  only the files for partners (R-79, owner feedback). 93 checks pass.

## v0.6.1 (14 Dec 2026)
- The white-label page on the test site now has a placeholder "Sample: white-label contract draft" (R-78).
  The real contract stays off the test site and replaces the placeholder on the production site. 92 checks pass.

## v0.6.0 (14 Dec 2026)
The six gaps left open by the check against the Policy:
- Shared deals: the coordinator records the second person and the split; each sees their own part of the commission (R-67).
- Disputes page: a seller raises a dispute, the coordinator decides in writing within 5 working days,
  either side appeals to management within 10, and the decision moves the customer (R-68).
- Commission window: no commission on cash received more than 24 months after the first payment (R-72).
- Onboarding checklist of the coordinator; access is not opened before the sanctions check is ticked (R-73).
- Transition participants: notice dates and last day, Seller rate from the first day, and a step to continue
  under Contract A without losing customers (R-75).
- Smaller powers: management extends a market hold once; the coordinator raises a person's limit and allows
  earlier re-registration (R-76).
- The export now also holds advances and disputes. Sample data on the test site shows a shared deal,
  an open dispute, an employee in transition and a part-ticked checklist.
91 checks pass.

## v0.5.0 (14 Dec 2026)
Gaps from the check against the Policy, second batch:
- Advance record for young specialists (R-65): gate figures per month, the coordinator's decision, management's
  approval and payment (capped at 1,000), totals, closing date, closing the file. The specialist sees it under "My work".
- Weekly summary for management, with a list of who has not reported (R-74).
- Role in the deal: seller or referrer, with the matching rate (R-66).
- Extensions follow Policy 5.6 exactly: a logged meeting plus recent logged progress (R-26, R-70).
- Refunded payments reverse their commission (R-69, first part).
- Files can be marked "Customer-ready" (R-71). Sellers are told when a market is under negotiation (R-62).
- A person's page shows who introduced them (R-77).

## v0.4.0 (14 Dec 2026)
- Search on the home page (R-58): customers, signed partners, people (staff only) and files. For sellers it also
  answers "is this company free?" with free, owned or Company, never with a name (R-61).
- Gap check against the Policy and the coordinator's job description; results are in REQUIREMENTS.md (R-59 to R-77).
  Closed in this version: registration holds country, website, contact role and first contact (R-59); rejecting or
  marking "Company" needs a written reason (R-60); no registration for a sold white-label market (R-62); the
  have/missing list follows the six parts of a sales pack in the Policy (R-63); the coordinator sets data room
  access (R-64).

## v0.3.0 (14 Dec 2026)
- Menu by people (R-52): six groups, one per role. Each group lists its people; a person's page gathers their
  customers, reports, payments and contracts. The flat pages (Customers, Reports, Projects, Payments, Markets,
  Contracts, People, Log) left the menu and are reached from inside, or from "Tools" on the management and
  coordinator pages. Sellers get "My work".
- Product pages (R-54, R-55): two plain tabs, "In negotiation" and "Signed partners".
- Partner status page (R-56): four sections (Contract, Payment, Administrative, Technical), each with its own
  items and count, an overall progress bar, payments received, and the partner's special requests.
  A signed partner and a sold market row open this page.
- "Prices and commissions" (R-57): price lists product by product, with the commission rates.
- Projects made before this version keep their old steps, sorted into the four sections.

## v0.2.0 (14 Dec 2026)
- Product-first navigation (R-49): the home page starts with one card per product. A product page gathers
  everything for that product in two views, Sales and Partners: customers and their deal stages, projects with
  progress, white-label markets, files, and a list of what the pack has and what is missing.
- Customers page can be filtered by product. Projects now carry their product.
- New look (R-50): coloured product icons, stage boxes, progress bars, softer cards.
- Test site: sample library files added so the have/missing list shows both cases.

## v0.1.3 (14 Dec 2026)
- New Menu button at the top of every page. It lists all pages, the language choice and sign out (R-48).
  On phones the row of page buttons is replaced by this menu; wide screens keep the row as well.

## v0.1.2 (14 Dec 2026)
- Added the project's memory: `CLAUDE.md` (rules every session reads first) and `REQUIREMENTS.md`
  (every owner decision with its real status and evidence). No change to the site itself.

## v0.1.1 (14 Dec 2026)
- Going back to an old page and pressing the button again no longer shows "Bad Request". The page reloads with a short note.
- Test site only: the login code is filled in automatically on the code page.

## v0.1.0 (14 Dec 2026)
First version: Phase 1 of the OP Partner platform as described in PRD v1.1.
Six roles, two-step login, library, rates with history, contracts, seller onboarding, customer Register,
activity reports, project status pages, payments, five languages, test site with sample data.
