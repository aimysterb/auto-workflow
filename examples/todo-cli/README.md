# todo

A tiny command-line task list, used as the toy project for the workflow driver.

- Python 3.12, standard library only. No third-party packages.
- Code lives in the `todo/` package and is run as `python3 -m todo <command>`.
- Tests live in `tests/` and use `unittest`.
- Tasks are stored as JSON in the file named by the `TODO_FILE` environment variable, or `./todo.json` when it is not set.
- A task has an integer `id` (starting at 1 and never reused), a `title`, and a `done` flag.
