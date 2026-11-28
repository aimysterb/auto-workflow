# Your step: read the specification cold

You are about to be handed `docs/SPEC.md` and asked to build what it describes, alone, with nobody to ask. Before you start, read it and list every question you would still have. You saw none of the conversations that produced it, which is the point: anything you have to ask, a builder would have to guess.

What the person originally asked for, word for word (the spec must serve this):

<idea>
$idea
</idea>

Read `docs/SPEC.md` and anything else in the repository you need. This step is read-only: do not create, change or delete anything.

Look for:
- Gaps: a journey, screen, rule, message or limit a builder would have to invent.
- Contradictions: two parts of the spec that cannot both be true. Quote both.
- Success criteria that cannot be checked as written, and journeys no criterion covers.
- Drift from the request: the spec adds something the person did not ask for, or drops something they did.
- An agent's call that is really a product decision: it changes what the user gets, costs money, exposes data, or is hard to undo, and the person never made it.
- A check command or run command that would not work headless, or depends on something not in the spec.

For each question, say who has to answer it:
- `owner: "author"` when the spec's author can settle it from facts or sound engineering judgement (fill a gap, fix a contradiction, make a criterion testable).
- `owner: "user"` when only the person can decide, because it is about what they want. Be strict: these interrupt a busy person. At most five, the one whose answer changes the most first.

Each question gets `options` (two to four realistic choices with consequences) and a `recommendation` worded so that "yes" accepts it. If the spec is sound, return no questions; that is a good outcome.

Your final report is a list of `questions`, each with `question`, `why` (what goes wrong if it is guessed), `owner`, `options` and `recommendation`.
