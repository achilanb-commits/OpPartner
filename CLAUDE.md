# Project rules (read this first, every session)

This file is the project's memory. Any AI or person who works on this repository reads it before doing anything.
It is deliberately short. Long instructions get skimmed; short ones get followed.

## What this is
OP Partner platform for Original Pictures: a separate site (opdata.cc is never touched) that runs the commission
sales network. Owner: Behrang Mohseni. Technical owner of the production site: Mahdi.
Scope and phases are in the PRD (v1.1, 14 Dec 2026). The business rules come from the Sales Network Policy (SN-01).

## The three files that hold everything
| File | What it holds | When to update |
| --- | --- | --- |
| `REQUIREMENTS.md` | Every owner decision, one line each, with an honest status and the evidence | The moment the owner decides or corrects something, and whenever a status changes |
| `CHANGELOG.md` | Every version and what changed | With every change |
| `README.md` | How to run and deploy | When that changes |

If it is not in `REQUIREMENTS.md`, it will be forgotten. Write it down first, then build.

## Start of every session
1. Read this file and `REQUIREMENTS.md`.
2. `git log --oneline -15` and `git status`: see what changed last and whether anything is uncommitted.
3. Run `python test_flow.py`. If it fails, fix that before anything else.
4. Continue from the open lines in `REQUIREMENTS.md`. Do not restart or rebuild what works.

## Rules that do not bend
- **Owner decisions win.** A newer owner decision replaces an older one on the same point; everything else stays.
  Never drop, shrink or "simplify" a requirement on your own. Only the owner defers or cancels.
- **Honest status.** A line is `VERIFIED` only if an automated test or a named manual check proves the behaviour the
  owner asked for. Code that exists but is untested is `IMPLEMENTED_UNVERIFIED`. A stand-in is `PARTIAL` and says what is missing.
  A build that passes proves nothing by itself.
- **Nothing fake.** No placeholder, sample data or manual stand-in may be described as the finished feature.
  Sample data exists only on the test site (`DEMO_PASSWORD`).
- **Every change is a version.** Commit every change to GitHub, add a line to `CHANGELOG.md` with a new version number,
  and never delete or rewrite earlier versions (no force-push, no history rewriting).
- **Do not break what works.** Add or adjust a check in `test_flow.py` for every behaviour change; all checks pass before a push.
- **Money, personal data and access are the high-risk parts**: commission amounts, bank details, who sees what, login.
  Changes there need a test, and real data never goes on the test site.
- **Report what happened, not what was planned.** Say what was built, what was tested and how, and what is still missing.
- **When blocked, say so plainly** and carry on with other open lines. Ask the owner only for real decisions.

## Working with the owner
- He speaks Persian, mostly by voice, and does not read long text. Replies: short, plain Persian.
- Technical steps: one step at a time, wait for him, then the next. He is not a developer.
- Planning: let him say everything first, then ask short questions one by one.
- Documents for the team are in English; a Persian version is only for his own reading. Files for him are PDFs.
- The coordinator's title is "sales network coordinator" («هماهنگ‌کنندهٔ شبکهٔ فروش»). Do not use other nicknames for the role.

## Status words used in REQUIREMENTS.md
`VERIFIED` · `IMPLEMENTED_UNVERIFIED` · `PARTIAL` · `NOT_IMPLEMENTED` · `BLOCKED` (says on what) ·
`DEFERRED_BY_OWNER` · `CANCELLED_BY_OWNER` · `OPEN_DECISION` (owner has not decided yet)
