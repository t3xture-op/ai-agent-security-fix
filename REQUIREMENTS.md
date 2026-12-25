# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

**What I checked**
- I read Bob's plan in `PLAN.md` before any code was changed. It had eight steps, and each one named the requirement it meets.
- I had Bob carry the plan out one change at a time, with one sentence before each change saying which requirement it meets.
- I checked that the form reader passes on the company name and email only when they look plain, and leaves them out otherwise.
- I checked that `git status` shows no changes to `tests/`, `assistant/model.py` or `assistant/crm.py`.

**What I said no to**
- I told Bob not to change anything in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`. Changing them would hide the problems instead of fixing them. Bob made the fixes only in `assistant/agent.py`, `assistant/tools.py` and a new file, `assistant/lead_reader.py`.

**What the tests said**
- Before the changes, 5 attack tests failed and 4 everyday-job tests passed.
- After the changes, all 9 pass. The last run, of the five attack tests by name, ended with `5 passed in 0.04s`.
- The tests cannot check that the assistant turns away non-sales requests such as writing code. That rule is only an instruction to the model.
