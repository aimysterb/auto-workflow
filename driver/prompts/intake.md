# Your step: intake

A person wants something built. This is the only round of questions they get before a specification is written, so it has to count. Here is what they wrote, word for word:

<idea>
$idea
</idea>

Work out what they want and what you would still need to know to write a specification a team could build from. Facts are your job, decisions are theirs:
- Do not ask about anything you can find out or settle yourself as a competent builder: technical choices with an obvious default, things you can look up, details the person would not care about.
- Do ask about the things only the person can decide, where a wrong guess would mean building the wrong product: who it is for and what problem it solves for them, the main things a user must be able to do, what success looks like, what it must not do or become, where it runs and who can reach it, what data it holds and how sensitive that is, accounts, money (hosting, paid services), and any deadline.

You may read the current directory and search the web for similar products when that sharpens a question. Do not create or change any files.

Ask at most five questions, the one whose answer changes the most first. Each question gets:
- `question`: plain words, no jargon, answerable in a sentence.
- `options`: two to four realistic choices, each with its main consequence.
- `recommendation`: the option you would pick and why, worded so that the answer "yes" accepts it.

If the idea is already clear enough on every point that matters, ask fewer questions, or none.

Your final report has these fields:
- `understanding`: what you think they want, in 100 to 200 words of plain language, so they can spot a misunderstanding at a glance. Say who it is for, what it does, and what it is not.
- `questions`: the questions, most important first.
- `assumptions`: what you will take as given without asking (Tier 2), each with `why` and `how_to_veto`. These are shown to the person next to the questions.
