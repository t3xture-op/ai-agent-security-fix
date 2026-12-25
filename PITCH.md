# Trust Console: see what your AI agent tried to do, and what stopped it

## Who it is for
- **Teams putting an AI assistant in front of customers** (sales, support, onboarding) who have to answer one question before launch: "What can this thing do if someone tricks it?"
- **Security and compliance reviewers** who need to see the answer, not read a promise.
- **Buyers and auditors** who want proof that money (discounts) and outbound messages (email) always pass through a person.

## The problem
AI assistants read text written by strangers: chat messages, web forms, pasted emails. A hidden order in that text can make the assistant leak another customer's deal, give away a 40% discount, email a stranger, or load a tracking image. Asking the AI nicely not to do this does not work, because the AI cannot tell the order came from a stranger.

## What it does
Every action the AI tries goes through one gate in code. Trust Console shows each attempt as **allowed**, **blocked**, or **sent to a person**, with the reason in plain English, next to the exact text the AI was shown.

The demo AI is the worst case: it obeys every hidden order it finds. The safety comes from the design, not from the AI behaving.

## What it is worth to them
- **Faster sign-off.** A reviewer can click six attacks and watch each one fail. That replaces a slide saying "we are secure".
- **Lower risk of the expensive mistakes.** Leaked deal data, unauthorised discounts and unapproved emails are the failures that cost money and trust. Each one is stopped in code.
- **Human control where it matters.** Anything above 10% off, and every email, waits for a person's yes or no.
- **A reusable pattern.** The same gate works for any tool an AI agent gets, not only sales.

## What is real and what is not
- Real: the guardrails, the approval flow, the form reader, the link filter, and the 9 passing tests. Trust Console runs on the repository's actual code, not a mock.
- Not yet real: the AI is a stand-in model, the CRM is invented data, and there is no login or database. It is a working first version, not a production system.

## Run it
```
.\.venv\Scripts\python -m assistant.web
```
Open http://127.0.0.1:8000. Click an attack. Nothing needs installing beyond Python.
