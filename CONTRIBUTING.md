# Contributing to dc-decomp-kickoff

A decomp started with this skill works with a copy of its tools (`tools/` in the game's repo, from `scripts/tools/` here, at the
version in the game's `KICKOFF`). A tool edited there differs from this repo's. This page is for a change that is worth bringing
back.

## What belongs here

A change that helps more than the game it was found on: a tool that reads a shape of code wrong, a check that lets wrong C pass,
a step of the docs that does not work as written. A value, a name or a workaround that only one game needs stays in that game's
repo.

## How a change is made

[`AGENTS.md`](AGENTS.md) has the rules in full, for a person or an agent. In short:

- A change starts with a test that fails on the code as it is.
- The tools are Python's standard library only, and parse as Python 3.6.
- An existing test is never loosened to let a change pass.

## Tests

The tests follow Python's own conventions and common testing practice, nothing of this repo's invention:

- `unittest` from the standard library. One module for a subject, `tests/test_<subject>.py`; a `TestCase` class for an area; a
  `test_*` method for each behaviour, named for that behaviour.
- Each test is small and checks one thing, with an assertion message that says what was wanted. The module's docstring says
  what is protected and why.
- Inputs are made up in the test: no game data, no game's name, function or address, and no compiler.
- A test stands alone: it does not depend on the order it runs in or on another test's output, and it leaves nothing behind
  (temporary folders are removed).
- A bug fix comes with the smallest input that shows the bug. New behaviour gets one method for each thing it must do.

## Tools

Everything in `scripts/tools/` is unit tested, and each tool lives in the folder of the step that runs it.

**Extend a tool before adding one.** Look first for the tool that already reads the same input or answers a near question
([`scripts/tools/README.md`](scripts/tools/README.md) and each folder's `README.md` list them all):

- A new option on an existing tool, when the work is the same job on the same input with a different choice: another output,
  another filter, a stricter mode.
- A function in an existing shared module (`common/`, or the module the other tools already import), when several tools need
  the same reading of the data. The same parsing is never written twice: two copies drift, and a fix reaches only one.
- A new tool, when it is a different job: another input, another question, another step. A tool that would need a mode
  switch to pick between two unrelated behaviours is two tools.

A new tool:

- Goes in the folder of the step that runs it (`1-2-baseline/` to `A-port/`); in `common/` when several steps run it; in
  `sim/` when it is part of the simulator or its checker.
- Has its tests, `tests/test_<tool>.py`, written first.
- Is listed in its folder's `README.md`, with what it does in a line, and is named in the step's docs where the step runs it.
- Takes a game's values as arguments or from the game's own files. No game's name, address or size is written in a tool.

## Evidence

Which game showed a problem, and what it looked like there, goes in the evidence, never in a test or in a tool.
[`docs/evidence.md`](docs/evidence.md) is the index and gives the entry formats; the entries themselves are in
`docs/evidence/`:

- **One file per game**, `docs/evidence/<game>.md`, named after the game alone (lowercase, hyphens).
- **One section per step inside it**, `## Step N: <title>`, in step order. The run that started the game is one entry under
  `## Steps 1 to 4: the kickoff run`. An entry goes in the step where the work happened; when it touches another step, that
  step's section gets one line pointing to it.
- **The SDK has its own file**, [`evidence/sdk.md` in dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md), with the same step sections: what the library code the games link
  showed, whichever game it was seen on. A finding about a library goes there, not in a game's file.
- **Not tied to one game**: a finding about the tools or the method that no single game owns goes in that section of
  `docs/evidence.md`.
- **Both indexes list every entry**, by its title, linked: the index by step and the game's (or the SDK's) own list in
  `docs/evidence.md`. A new entry is added to both.
- An entry has counts, causes, and what changed in the skill with its test. It has none of a game's own data: no function
  names, no addresses, no notes to reuse. Those belong in the game's decomp.
- Entries already there are not reordered, merged or reworded.

## Bringing a change from a game's repo

The game's `tools/` may be older than `main` here. Make the change in a clone of this repo, on `main`, in `scripts/tools/`:
the tool may have moved on since the game's version. Then:

```
python3 -m unittest tests.test_<subject>
python3 -m unittest discover -s tests
git config core.hooksPath .githooks
```

The first is the new test, the second every test, and the third enables the hook that checks each commit.

## Translations and optimizations

Language translations and optimizations are two of the decomp-based projects the skill names, and today both have the setup
and the build only: an optimization is made as a mod (`template/examples/sample-mod/`) and a translation by changing the
text in the assembly and the disc's files and rebuilding (`template/build.sh`, `template/disc.sh`), both by hand. The
specialist tools are still to be written: for text, finding and re-encoding it, fonts, text drawn into textures, strings that
no longer fit; for speed, measuring where a frame goes. If that is your field, what you know is worth more here than a
patch: say how you work and what a tool should do for you.

## Talking it over first

For an idea, a question or a tool you would like to see, before there is anything to send:

- open an issue at <https://github.com/consolesplayingconsoles/dc-decomp-kickoff/issues>, or
- join the thread about the skill on Dreamcast-Talk: <https://www.dreamcast-talk.com/forum/viewtopic.php?t=19537>.

## Sending it

Open a pull request, or an issue when you have the problem but not the fix, at
<https://github.com/consolesplayingconsoles/dc-decomp-kickoff>. Say what was wrong, how it showed, and which test covers it.
No game code or data in either.
