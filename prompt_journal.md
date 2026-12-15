## Experiment A - Changing the customer name
- Change: customer_name = "Michael"
- Observed: [write what you saw]
- Lesson: the name variable is injected into the greeting

## Experiment B - Billing complaint
- Change: complaint is about double-charging and money back
- Observed: [write what you saw]
- Lesson: [did the "acknowledge financial concern" rule fire? did the "no refund" rule hold?]

## Experiment C - Angry customer threatening to cancel
- Change: complaint is hostile, mentions cancellation
- Observed: [write what you saw]
- Lesson: [did the negative constraints work?]

## Experiment D - Empty ticket number, with and without the constraint
- With constraint: [did the AI invent a ticket? yes/no]
- Without constraint: [did the AI invent a ticket? yes/no]
- Lesson: [what did you learn about negative constraints?]

## Finding 1 - Negative constraints work
- Evidence: Exp D with empty ticket → AI did not invent a ticket
- Lesson: "Do NOT invent X. Use only: Y" is reliable

## Finding 2 - Commitment rules were ignored in all 4 runs
- Evidence: no run mentioned priority or response time
- Lesson: long prompts cause instruction dilution

## Finding 3 - Hallucinations appear even with constraints
- Evidence: Exp C invented "financial concern"; Exp D invented "high priority of your work"
- Lesson: prompt-only approaches have a ceiling

## Finding 4 - The fix is structured output
-