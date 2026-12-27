# Attack Arena

**A live page that attacks an AI sales assistant and shows, action by action, which guardrail stopped each attack.**

## Who it is for

- Security and compliance leads at companies that are about to ship an AI agent and have to prove it is safe.
- Engineering managers who need to show their team (and their auditors) what "safe by design" looks like.
- Sales leaders who want AI to answer customers and leads without risking deal data or discount policy.

## What it is worth to them

- **Proof instead of promises.** A slide says "we have guardrails". Attack Arena shows an attack going in and each guardrail catching it, on the real assistant code, not a mock-up.
- **Cheaper than a breach.** One leaked deal (here: EUR 184,000) or one unapproved 40% discount costs more than the tool. The page makes those failures visible before customers find them.
- **Faster sign-off.** Legal, security and sales managers can watch a two-minute run and decide, instead of reading a design document.
- **Honest about where safety comes from.** The arena plays the worst-case model, one that obeys every order it finds. Turn on "person says YES" and the deal data leaks: the safety is the human approval step plus the code limits, not hoping the AI behaves.

## What it does today

- Runs five real attacks (hidden order in a pasted message, data-stealing links, a 40% discount, snooping on another customer, a poisoned Contact-sales form).
- Lets you type your own attack and choose who the visitor is.
- Judges every action: BLOCKED, HELD FOR A PERSON, CLEANED, ALLOWED or APPROVED BY A PERSON.
- Shows a scoreboard, the stranger's raw form text, and what the model with tools actually read.

## Deal Desk: the manager's approval inbox

- Every email and every discount above 10% that the assistant holds lands in an inbox, showing the exact final text that would go out.
- The manager clicks **Approve** (the real tool then runs) or **Reject** (nothing happens). A second click on the same item is refused.
- Every hold and every decision goes into a decision log where each entry's hash covers the one before it. Change one past entry and the page reports where the chain breaks.
- Worth to a sales director: AI speed on routine work, with a person still signing off on money and customer contact. Worth to an auditor: a record nobody can quietly rewrite.

## Run it

```
.\.venv\Scripts\python -m assistant.arena_web
```

Then open http://127.0.0.1:8765. It runs on your own computer only and needs nothing installed beyond Python.
