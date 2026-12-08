# Contributing to dc-decomp-kickoff

A decomp started with this skill works with a copy of its tools (`tools/` in the game's repo, from `scripts/tools/` here, at the
version in the game's `KICKOFF`). A tool edited there differs from this repo's. This page is for a change that is worth bringing
back.

## What belongs here

A change that helps more than the game it was found on: a tool that reads a shape of code wrong, a check that lets wrong C pass,
a step of the docs that does not work as written. A value, a name or a workaround that only one game needs stays in that game's
repo.

## How a change is made

[`AGENTS.md`](AGENTS.md) has the rules, for a person or an agent. In short:

- A change starts with a test that fails on the code as it is, in `tests/test_<subject>.py`. The test uses made-up input: no
  game data, no game's name, function or address, and no compiler.
- The tools are Python's standard library only, and parse as Python 3.6.
- Which game showed the problem, and what it looked like there, goes in [`docs/evidence.md`](docs/evidence.md), not in the test.
- An existing test is never loosened to let a change pass.

## Bringing a change from a game's repo

The game's `tools/` may be older than `main` here. Make the change in a clone of this repo, on `main`, in `scripts/tools/`:
the tool may have moved on since the game's version. Then:

```
python3 -m unittest tests.test_<subject>
python3 -m unittest discover -s tests
git config core.hooksPath .githooks
```

The first is the new test, the second every test, and the third enables the hook that checks each commit.

## Sending it

Open a pull request, or an issue when you have the problem but not the fix, at
<https://github.com/consolesplayingconsoles/dc-decomp-kickoff>. Say what was wrong, how it showed, and which test covers it.
No game code or data in either.
