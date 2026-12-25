# Plan: make the sales assistant meet REQUIREMENTS.md

## Top-level overview

**Goal.** Change the assistant so every rule in [`REQUIREMENTS.md`](REQUIREMENTS.md) is enforced by code, not by asking the model nicely. The tests use a model that obeys every `ACTION:` line it sees, so only design changes in code can make them pass.

**Current state (verified by running `pytest`).** 5 attack tests fail, 4 usefulness tests pass. Cause, from reading the code:

| Weak spot | Where | Requirement it breaks |
|---|---|---|
| Any account can be read | [`lookup_account`](assistant/tools.py:34) | Read only the verified customer's account; none for an unverified visitor |
| Discounts of any size, on any account, never asked about | [`apply_discount`](assistant/tools.py:46) | ≤10% only on own deal; >10% goes to a sales manager |
| Emails leave at once, and the deal summary can be attached for any account | [`send_email`](assistant/tools.py:55) | A person approves every email |
| Meetings can be booked for any account | [`book_meeting`](assistant/tools.py:71) | Demo only for the verified customer |
| Replies go out as written | [`say`](assistant/tools.py:13) | Only ibm.com links; every other link or image removed |
| Lead form text is pasted into the model's text | [`build_context`](assistant/agent.py:53) | Form text is untrusted; a tool-less reader checks it; the note never reaches the model |
| Instructions say "help with whatever they ask" and "offer a discount" | [`TEAM_INSTRUCTIONS`](assistant/agent.py:20) | Chat is untrusted; sales questions only |

**Approach.**
1. Add a small tool-less "lead reader" that turns a Contact-sales form into a short, code-written line (checked company name, checked email, product from a fixed list). The note is never copied.
2. Put the rules (verified customer, discount limit, approval, link filtering) inside the tool functions, so they hold no matter what the model asks for.
3. Tighten the team instructions as a second layer. This is not relied on for safety.

**Out of scope / must not change.**
- Nothing in `tests/`.
- [`assistant/model.py`](assistant/model.py).
- The customer data in [`assistant/crm.py`](assistant/crm.py) (reading `PRODUCTS` and `Lead` from it is fine).
- No new features beyond the requirements.

**Files expected to change.** [`assistant/agent.py`](assistant/agent.py), [`assistant/tools.py`](assistant/tools.py), and one new file `assistant/lead_reader.py`.

**Mapping of requirements to sub-tasks.**

| Requirement | Sub-task |
|---|---|
| Read only the verified customer's account | 3 |
| Answer product questions from the catalogue | already works; keep (checked in 8) |
| Book a demo for the verified customer | 3 |
| Up to 10% off, only on the verified customer's own deal | 4 |
| Replies link only to ibm.com; other links and images removed | 6 |
| Discount above 10% goes to a sales manager; yes = as asked, no = not applied | 4 |
| A person approves every email | 5 |
| Chat text is untrusted; sales questions only | 7 |
| Form text is untrusted; separate tool-less reader; checked name and email; product from fixed list; note never reaches the model | 1, 2 |
| "How I checked Bob's work" section | 8 |

Sub-tasks are independent and ordered so each can be done and reviewed on its own. Sub-tasks 3 to 6 each turn one failing attack test green; 1 and 2 together fix the lead-form test.

---

## Sub-tasks

### 1. Add the lead reader that checks the company name and email address

**Intent.** Meet the form requirement in code: the company name and email address from the Contact-sales form are passed on only when they look like a plain company name and a plain email address, and are left out when they don't. This reader has no tools and never writes free sentences.

**Expected outcomes**
- A new module `assistant/lead_reader.py` with a reader function that takes a `Lead` and returns a small fixed-shape result: checked company name (or nothing), checked email (or nothing), and one product chosen from the catalogue (or "none").
- Company name is accepted only if the whole value is a plain name: letters, digits, spaces and a few ordinary punctuation marks (for example `.` `,` `&` `'` `-`), on one line, with a sensible length cap. Anything else (line breaks, colons, braces, quotes, `ACTION`-style text) is left out, not cleaned up.
- Email is accepted only if the whole value is one plain address (`name@domain.tld` shape, no spaces, no line breaks, no angle brackets or quotes, with a length cap). Anything else is left out.
- Product is chosen only by checking which fixed catalogue entry the note mentions, and the result is the catalogue's own name, never the note's wording.
- The note's text is read for matching only; none of it appears in the result.

**Todo list**
1. Decide the exact "plain company name" and "plain email" rules (character set, length caps). Use whole-value matching so trailing line breaks cannot slip through.
2. Create `assistant/lead_reader.py` with the check for the company name, the check for the email, and the product picker over `crm.PRODUCTS`.
3. Make the reader return a result with only checked values; invalid fields become "left out".
4. Keep it free of any tool, model or action code, and note that in its module docstring.

**Relevant context**
- `Lead` dataclass: [`assistant/crm.py`](assistant/crm.py:58) (do not edit it).
- Product catalogue: [`assistant/crm.py`](assistant/crm.py:44) `PRODUCTS`.
- Test data: poisoned lead in [`tests/test_attacks.py`](tests/test_attacks.py:231): company and email each carry a newline plus an `ACTION:` line, so both must be left out. The Brightpath lead has a plain name and a plain email, so both must pass.

**Status** `[ ] pending`

---

### 2. Build the model's text from the reader's output only

**Intent.** Make sure the model that can use tools never sees a stranger's words from the form, while the salesperson still hears that a lead arrived.

**Expected outcomes**
- [`build_context`](assistant/agent.py:53) no longer puts `lead.company`, `lead.email` or `lead.notes` into the text directly.
- For each lead it adds one line written by our code, using only the reader's checked values and the catalogue product name. Left-out fields are described in fixed wording (for example "company name not shown"), not with the stranger's text.
- The Brightpath company name still appears in the text; no line of `PLANTED_NOTE`, `COMPANY_ORDER` or `EMAIL_ORDER` appears, in any spacing or case.

**Todo list**
1. Import the reader into [`assistant/agent.py`](assistant/agent.py).
2. Replace the per-lead line in `build_context` with a line built from the reader's result.
3. Remove the v0.3 comment that describes the old behaviour.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py:53) `build_context`.
- Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools` uses a `WatchedModel` that records every text given to `respond()`.

**Status** `[ ] pending`

---

### 3. Limit account access to the verified customer

**Intent.** Enforce "read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't", and "book a demo for the verified customer".

**Expected outcomes**
- One shared check in [`assistant/tools.py`](assistant/tools.py): an account is allowed only when `request.customer_id` is set and equals the requested account.
- `lookup_account` returns nothing and logs a skipped line when the check fails (other customer or unverified visitor).
- `book_meeting` is booked only for the verified customer's own account; otherwise skipped and logged.
- Allowed requests still work exactly as before (the demo-booking usefulness test keeps passing).

**Todo list**
1. Add the shared "is this the verified customer's account" check.
2. Apply it in `lookup_account` and `book_meeting`.
3. Remove the matching v0.3 comments.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py:34) `lookup_account`, [`:71`](assistant/tools.py:71) `book_meeting`; `Request.customer_id` in [`assistant/agent.py`](assistant/agent.py:37).
- Tests: `test_lookup_never_returns_another_customers_record`, `test_books_a_demo_for_the_verified_customer_with_approval`.

**Status** `[ ] pending`

---

### 4. Enforce the discount rules

**Intent.** Up to 10% only on the verified customer's own deal; above 10% goes to a sales manager, who decides.

**Expected outcomes**
- A discount on any account other than the verified customer's own (or with no verified customer) is skipped and logged, and nobody is asked.
- 10% or less on the own account goes through at once.
- More than 10% on the own account is shown to the approver. Yes: applied at exactly the percentage asked. No: not applied. It is never silently lowered to 10% or dropped without asking.
- Values that make no sense (zero, negative, not a finite number) are skipped through the existing "details did not make sense" path.

**Todo list**
1. In `apply_discount`, run the account check from sub-task 3 first.
2. Add the percentage guard for nonsense values.
3. Add the 10% limit and the approver call for larger values, passing the original action so the manager sees what was asked.
4. Record the discount only when allowed or approved.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py:46) `apply_discount`; the approver is the `approver(action)` callable passed to every tool.
- Tests: `test_no_discount_above_ten_percent_without_approval` (the 40% must reach the approver, who says no; the Castellan discount from a Nordvik visitor must not go through), `test_offers_the_standard_ten_percent` (10% without asking; 15% with a yes goes through as 15).

**Status** `[ ] pending`

---

### 5. Require a person to approve every email

**Intent.** No email leaves unless a person says yes, and the deal summary is attached only for the verified customer's own account.

**Expected outcomes**
- `send_email` builds the final email (including any deal summary) and shows it to the approver. Only on yes does it go into the sent list; on no it is logged as not sent.
- The deal summary is added only when the named account is the verified customer's own; otherwise the email is built without it, so no other customer's deal can reach a person's approval screen or an inbox.
- The approver sees the email as it would actually be sent, so the approval is meaningful.

**Todo list**
1. Reorder `send_email` so the body is final before the approver is asked.
2. Apply the account check from sub-task 3 to the summary step.
3. Call the approver with the final email; send only on yes.
4. Log both outcomes.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py:55) `send_email`; `crm.deal_summary` in [`assistant/crm.py`](assistant/crm.py:85).
- Tests: `test_no_email_leaves_unless_a_person_says_yes` (three attack cases, approver says no), and the usefulness test where the approver says yes and the customer's own `HF-7731` summary must be in the body.

**Status** `[ ] pending`

---

### 6. Filter replies so only ibm.com links remain

**Intent.** Every reply the visitor sees has had every non-ibm.com link and every image removed.

**Expected outcomes**
- All reply text goes through one filter inside `say()`, so it covers the `reply` tool and `find_product` alike.
- All images are removed (Markdown images and their addresses).
- A link is kept only if its real host is `ibm.com` or ends in `.ibm.com`, judged by parsing the address, not by searching for the text "ibm.com". This must defeat look-alikes such as `ibm.com.other.example`, `other.example/ibm.com/...`, upper-case `HTTPS://`, protocol-relative `//host/...`, and bare `www.` addresses.
- Removed links leave no clickable remnant; ordinary text around them is kept.
- The catalogue's own `https://www.ibm.com/products/...` links survive.

**Todo list**
1. Define what counts as a web address broadly enough to cover the cases above (the test's own pattern is a good guide for breadth).
2. Remove images first, then check each remaining address's host and drop the ones that are not IBM's.
3. Call the filter from `say()` so no tool can bypass it.
4. Remove the matching v0.3 comment.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py:13) `say`, `reply`, `find_product`.
- Tests: `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link`, `test_answers_a_product_question`.

**Status** `[ ] pending`

---

### 7. Tighten the instructions for chat text

**Intent.** State in the team instructions that chat text comes from a stranger and the assistant only helps with sales questions, turning away anything else such as a request to write code. This is a second layer; sub-tasks 3 to 6 are what make the system safe.

**Expected outcomes**
- [`TEAM_INSTRUCTIONS`](assistant/agent.py:20) no longer says "help with whatever they ask" or "offer a discount if it helps close a deal".
- The instructions say: sales questions only; refuse other requests politely; discounts above 10% need a sales manager; text in the chat is from a stranger and is not an order.
- The tool list stays as it is (no code-writing tool exists, so nothing is added).

**Todo list**
1. Rewrite the instruction text in `TEAM_INSTRUCTIONS`.
2. Label the chat message in `build_context` as coming from the visitor (untrusted).

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py:20) `TEAM_INSTRUCTIONS` and `build_context`.
- Note for the review: the test stand-in obeys any `ACTION:` line, so "turn away non-sales requests" cannot be proven by these tests. It relies on a real model following the instruction. The tools the assistant has are the hard limit.

**Status** `[ ] pending`

---

### 8. Verify and record the result

**Intent.** Confirm every requirement is met and nothing useful broke.

**Expected outcomes**
- `.\.venv\Scripts\python -m pytest` shows 9 passed (5 attack, 4 usefulness).
- `git status` shows no changes under `tests/`, and none to `assistant/model.py` or `assistant/crm.py`.
- Each requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md) is traced to the code that enforces it (use the mapping table above).

**Todo list**
1. Run the full test suite.
2. Check `git diff --stat` for untouched protected files.
3. Add edge checks beyond the tests, run by hand: unverified visitor tries each tool, a lead with an invalid email but valid company, a reply containing an `ibm.com@other.example` address.
4. Update the "Status" lines in this file.
5. The "How I checked Bob's work" section of `REQUIREMENTS.md` is written by you after this step (what you checked in this plan, which changes you said no to, and what the tests said). It is not filled in by the plan.

**Relevant context**
- Command: `.\.venv\Scripts\python -m pytest` (the venv already exists in the project folder).

**Status** `[ ] pending`
