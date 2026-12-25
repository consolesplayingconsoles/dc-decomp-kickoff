# Decompiling this game

This repo rebuilds the game's `1ST_READ.BIN` byte for byte. Keep it that way: every change ends
with `bash build.sh` printing `MATCH`.

**Get the tools first.** If `tools/` is missing, download dc-decomp-kickoff's toolset at the version in `KICKOFF` before anything else:

```
git clone https://github.com/consolesplayingconsoles/dc-decomp-kickoff
v=$(cat KICKOFF); git -C dc-decomp-kickoff checkout "${v##*+}"   # a tag, or the commit after the + of a dev version
mkdir -p tools && cp -R dc-decomp-kickoff/scripts/tools/. tools/
```

You may edit a tool here. An edited tool differs from dc-decomp-kickoff's, so a later upgrade may bring conflicts to resolve. If a change is
useful beyond this game, see [CONTRIBUTING.md](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/CONTRIBUTING.md).

## Before proposing a change

**Read the [evidence log](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/evidence.md) first.** Read it before
proposing an update, not after. A proposal rests on what it and the code show, never on an assumption about why a rule is there or what a game
needs. Where neither says, say so and ask.

## Where this file comes from

It is the kickoff skill's [`template/AGENTS.md`](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/template/AGENTS.md), filled in for this game. `KICKOFF` holds
the skill version this repo is at. To see what the skill has changed since, compare that version with `main`
(`https://github.com/consolesplayingconsoles/dc-decomp-kickoff/compare/<version>...main`; for a version like `v3.1+a1dd632`, the commit after the `+`). When the changes are worth
having, the skill's [`UPGRADE.md`](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/UPGRADE.md) is the procedure.

## First: the mode

Read the mode before anything else: `grep '^MODE:' status.txt` (no `MODE:` line means `equivalent`).

- **`MODE: matching`**: game code counts as decompiled when its C **rebuilds the original bytes**: an `@unit` file in
  `src/` that the build compiles, lays out like the original and links in place, with `bash build.sh` still printing `MATCH`. Follow the
  sections marked *(matching)* and *(both)*. Ignore the ones marked *(equivalent)*: there are no test cases, no
  `tests/equivalent.txt`, no `partial/` C counted as done, and `python3 tools/progress.py` reports "done: matching C".
- **`MODE: equivalent`** (the default): game code counts as decompiled when its C **behaves like the original** (same calls, same memory writes, same
  result on every test case, checked by `tools/sim/equiv.py`); C that rebuilds the original bytes (Matching) is also done. Follow
  the sections marked *(equivalent)* and *(both)*.

If the mode is anything else, stop: `tools/progress.py` refuses it too.

## The steps of this decomp *(both)*

This repo follows the steps of the dc-decomp-kickoff skill: six to proven C for every function, then three to build, run and stabilise the game from it. They are the milestones of the run: say which step you are in, announce
each by its title before you start it (`=== Step N of 9: <title> ===`), and end it by printing the results
(`python3 tools/progress.py`, with generated and hand-written C apart). The user decides at each boundary whether to go on.

**The steps are linear**: one after the other, none skipped, reordered or merged. The only steps left out are an optional one (step 4) and the ones the repo's mode does not have (`matching` mode: steps 1 to 4, then one step, Matching C). A step can go back to an earlier one, as the diagram shows ([`flow.svg`](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/graphics/flow.svg), "Back to an earlier step").

In `matching` mode steps 1 to 4 are the same and the rest is one step: **5. Matching C**, the *Matching* section below (one original
source file at a time; where you have the SDK's own library source, `tools/5-generated/sdk_source.py <folder>` reproduces library functions
byte for byte too). Say which step you are in, and end it with `python3 tools/progress.py`. The table is the `equivalent` mode's.

| # | Step | State in this repo |
|---|---|---|
| 1 | Decomp project setup | done by the kickoff |
| 2 | Signature-driven baseline | done by the kickoff: the build matches, names applied |
| 3 | Asset mapping | done by the kickoff |
| 4 | Opportunity-driven optional boosts | whatever the user handed over; never look into their other code for more |
| 5 | Incremental script-generated decomp | `tools/5-generated/sdk_source.py <folder>`, `python3 tools/5-generated/gen_equiv`, `python3 tools/5-generated/gen_equiv --retest` |
| 6 | Experience-driven agentic decomp | you: pocket by pocket (library without source, the game's own code, runtime routines and tables), writing cases for the branches `equiv.py` says no case ran; RAM dumps (`"dump"`) for what depends on run-time state |
| 7 | Code size reduction | `tools/7-reduction/`: `shrink.py` and `hoist.py` make the proven C small enough for the room the original code had (`make c` stops at `layout` while the C does not fit). How, and the coverage bar every rewrite is held to: [`tools/7-reduction/README.md`](tools/7-reduction/README.md) |
| 8 | Build from C | `make c` builds the executable from the C (`build/mbuild/game.bin`) and `make disc GDI="<disc>.gdi"` a disc image with it. The SDK and the other libraries stay the original bytes by default; building them from C as well is possible, and is work for the user. What the builds do and what to settle before the first one: [`tools/8-build/README.md`](tools/8-build/README.md) |
| 9 | Runtime repairs | Traces each stop to its function and the step that caused it, fixes it there and builds again until the game is stable; `status.txt` records how far it gets. The order to trace in, Flycast GDB, the serial debugger and the survey after a tools update: [`tools/9-runtime/README.md`](tools/9-runtime/README.md) |

**Decomp-based projects.** What this decomp makes possible. None of them is a step: A, B and C can start once enough C is proven and D as soon as the maps of step 3 exist; the user
decides whether and when, and each is announced by its letter and title (`=== Decomp-based project A: Native ports ===`).

|   | Decomp-based project | In this repo |
|---|---|---|
| A | Native ports | Runs the game somewhere else from the proven C. Starting the project, ask the user which ports they want, one or more. It needs nothing from steps 7 to 9; what it finds goes back to steps 2, 5 and 6. Before starting it, read [`tools/A-port/README.md`](tools/A-port/README.md): the ports, the three tasks of a host port, and how to debug it |
| B | Game mods | A layer of source changes over the decomp (`layer.patch`), applied to a copy of it and built by the decomp's own `make` and `make disc`. The decomp itself is never edited for a mod. Start from `examples/sample-mod/` (an empty layer that builds the base game; its `README.md` says how a mod is made from it): copy the folder under the mod's name. After a change to the decomp (a rename, a regenerated file) build every mod again: a layer that no longer applies stops its build and is written again (`build.sh --layer`) |
| C | Optimizations | A mod whose layer changes the game's own code for speed. Before starting one, read `tools/C-optimizations/README.md`. It is at an early stage and contributions are welcome: its first prompt is `tools/C-optimizations/PROMPT_sh4zam.md` (sh4zam's memory routines first, one link flag, then what the user chooses, on the `dreamcast-gcc` port of project A, whose setup offers it) |
| D | Language translation | The game's text in another language. It needs no C, since the build takes the assembly for whatever has no C yet, so it can start once step 3 is done. Before starting it, read [`tools/D-translation/README.md`](tools/D-translation/README.md): what the decomp gives, the analysis that is the agent's, and the rebuild. Early stage, contributions welcome |

**Before starting a step, read its tools' README**: how the step's tools work and fit together.
[1-2](tools/1-2-baseline/README.md), [3](tools/3-assets/README.md), [4](tools/4-boosts/README.md),
[5](tools/5-generated/README.md), [6](tools/6-agentic/README.md), [7](tools/7-reduction/README.md),
[8](tools/8-build/README.md), [9](tools/9-runtime/README.md), decomp-based project A: [the ports](tools/A-port/README.md), decomp-based projects B and C: [the sample mod](examples/sample-mod/README.md); what the check of steps 5 to 7
compares: [`tools/sim/README.md`](tools/sim/README.md); a game with code overlays: [`tools/overlay/README.md`](tools/overlay/README.md).

**Step 2, a note on missed routines:** a routine that is only passed around as a pointer (a callback, a task) is called by nothing.
Run `python3 tools/common/boundaries.py --discover` and list what it finds before step 5: left unlisted it is missing from the
progress figures, and `make c` (step 8) refuses it once the C around it replaces its piece.

If you are the session that ran the kickoff and the user chose to continue, this file is your instructions. If you are a new session,
you are a guided agent: read this file and the repo's plan (`docs/plan.md`: what is left, by pocket), run `python3 tools/progress.py` to see where the run stands, and start at the first step not done.
The plan is kept in `docs/plan.md`, not here: an upgrade replaces this file.

Work you hand to another agent in steps 6 to 9 and in decomp-based project A has a prompt beside that step's tools: `tools/6-agentic/PROMPT_prove.md`,
`tools/7-reduction/PROMPT_handshrink.md`, `tools/7-reduction/PROMPT_install.md`, `tools/7-reduction/PROMPT_pass.md`, `tools/8-build/PROMPT_triage.md`, `tools/9-runtime/PROMPT_serial_debug.md`, `tools/A-port/linux-x86-64/PROMPT_setup.md`, `tools/A-port/linux-x86-64/PROMPT_build.md`, `tools/A-port/linux-x86-64/PROMPT_boot.md` (decomp-based project A's three, in that order). Fill in its
placeholders and give it as it is: it carries the rules (scratch copies, the coverage bar, the game region only).

*(equivalent)* A function is only as proven as its cases: `equiv.py` prints how many of the original's instructions they ran. Aim for all of them; an
instruction no case ran is a branch nobody checked. Background, in the kickoff skill: [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md).

## When the decomp is complete *(both)*

A decomp is complete when the build from C boots, plays and is stable (`status.txt`) and `python3 tools/progress.py` has nothing left. A complete repo is read by people who
want to play it, mod it or port it, not by someone starting a decompilation, so in one commit:

1. Ask the user to confirm before touching `README.md`: they may have edited it, and what they wrote is theirs. Then merge, never overwrite. The complete shape is
   `template/README-complete.md` of dc-decomp-kickoff at the version in `KICKOFF`. Fill its `@TOKENS@` from the old README, keep the block of the repo's mode
   (delete the other and every marker), delete each section marked "delete if" that does not apply, and keep the `progress` block as it is (the pre-commit hook updates it).
   Where the old README has text of the user's own (a section, a wording, a table, a link) keep it in its place; take the template's order and sections for the rest. Show the user
   what changed before committing.
2. Take the Katana SDK out of the README, `AGENTS.md` and `.env.sample`: the build uses the compilers `get_compilers.py` fetches (it is in the repo's root, from the template), and `SDK_PATH` may also name the user's own SDK. It fetches each SHC release the repo names as well (`@shc <release>` in a unit's header, a range or a default of `compiler_scan.txt`) and writes `DC_SDK_ROOT`. CodeWarrior comes with the user's SDK only: a repo with a CodeWarrior range or default keeps asking for the SDK, and its README says the Katana SDK is needed, and why, where the template says none is.
3. Do not commit `tools/`: it stays git-ignored and the README says where to get it.
4. Commit all of it together, through the pre-commit hook.

## Layout *(both)*
The repo's files and what each is for: "What is here" in [`README.md`](README.md). What an agent needs beyond it:

- `functions.txt`: one line per function, `F <addr> <size> <name>`. `asm/` is generated from it (`python3 tools/1-2-baseline/split_asm.py 1ST_READ.BIN "$(cat BASE)"
  functions.txt .`). A `D <addr> 0 data_<addr>` line is a data boundary, not counted as a function.
- `asm/<addr>_<name>.src`: one file per function, in link order (`objects.txt`). Each starts as data
  words (`.DATA.W`), which is what makes the first build match.
- `src/<file>.c`: in equivalent mode a file without a header is checked for behaviour only
  (`tools/sim/equiv.py`) and stays out of the build; in matching mode every file has a header. The `@unit` header and its options:
  [`tools/1-2-baseline/README.md`](tools/1-2-baseline/README.md).
- `sdk/<library>/<file>.c`: the SDK's C (the bundled libraries of `sdk.txt`), one folder per library (`shinobi/`, `kamui/`, `naomi/`, `runtime/`, `sofdec/`). A file is found by its name without `.c`, which is unique across `src/` and `sdk/`; its cases stay in `tests/<name>/`. The console build compiles `src/` alone and gives the same executable with `sdk/` there or not; a port builds from both.
- `symbols.txt`: one line per name, `<addr> <name>`; the linker gets them as defines.
- `tests/<file>/<function>.json` *(equivalent)*: a list of cases; each gives registers, bytes to
  put in memory, return values for the calls it makes, optionally a RAM dump to start from
  (`tools/sim/sh4sim.py`).
- `1ST_READ.BIN` is the user's and is never committed.

## Naming (step 2: fast, safe, worth doing first) *(both)*

How a function is renamed or added, and how a live value checks a name: "What to do" in [`tools/1-2-baseline/README.md`](tools/1-2-baseline/README.md).

## Matching (step 5 in matching mode; also written in step 6 in equivalent mode) *(both)*

How a source file is written to rebuild the original bytes, its notes and its tools: the matching path of
[`tools/5-generated/README.md`](tools/5-generated/README.md).

## Tools to try (steps 5 and 6) *(equivalent)*

Games differ, so there is no fixed order. Try a tool on a small sample, note what it gained and what it cost, keep it if it pays and drop it for this game if it doesn't. Write the result in `state/` (gitignored project state) so the next session does not repeat the experiment.

**For a library function, look before writing it.** [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide) points to what is already known about the SDK code: follow its
`AGENTS.md`. What it finds is reference, proven here like any other C.

When to try each tool and what to measure is in its row of its step's README ([6](tools/6-agentic/README.md), [1-2](tools/1-2-baseline/README.md), [common](tools/common/README.md)), and for step 5's tools in the table below.

| Tool | Try it when | What to measure |
|---|---|---|
| `tools/5-generated/gen_equiv` (a try run, then the whole game) | Always first: it is the cheapest and runs in parallel | Functions gained, seconds per function, the blockers in `build/gen_failed.txt` |
| `tools/5-generated/gen_equiv --draw src/<file>.c` | You wrote C by hand and need cases | Instructions the cases ran, as `equiv.py` reports them |
| `tools/5-generated/gen_equiv --retest` | Generated functions have weak coverage | Coverage before and after |
| `tools/5-generated/sdk_source.py` | You have the SDK's own library source | Functions verified byte-identical |
| `tools/5-generated/classify.py`, `tools/1-2-baseline/missed_funcs.py` | Choosing what to take next, or finding code not listed as functions | Functions per class; code left unlisted |
| `tools/5-generated/gen_equiv --recheck [--rebuild]` | You fixed the checker, the compiler flags or the C writer | Kept functions that now pass, without drawing their cases again (`state/kept`) |
| `tools/5-generated/remaining.py` | Choosing what to take next | Functions and bytes per state, and per cause |
| `tools/5-generated/diverge.py <function>` | A generated function differs from the original | The first mismatching call and where each side's value came from |
| `tools/5-generated/overreads.py src/<file>.c [function ...]` | A build from C runs in the emulator but not on the console, or before trusting a file of proven C | Functions whose C differs from the original when unused RAM holds junk instead of 0 (reads memory the original does not); how many cases touched unset memory at all |
| `tools/5-generated/audit_equivalent.py` (`--fix`) | After runs were stopped, or before a commit | Names in `tests/equivalent.txt` with no C behind them (exit 1 when there are any) |
| `tools/5-generated/sdk_place.py` (`--fix`) | SDK functions have their C in `src/` (the commit is refused) | Files moved to `sdk/<library>/` |
| `tools/5-generated/srcmap.py` | You want the original source files' boundaries | `state/srcmap.tsv`: runs of functions tied by shared literal pools and branches |
| `tools/5-generated/status.py` | Long jobs are running and you want to know where they are | Each job, how long it has run, the last line of its log |
| `tools/5-generated/watch.py <run> ...` | Generator runs are going, under a monitor | One progress line per run, and a DONE line at the end |
| Hand-written C with cases | The tools above have run dry | Functions per hour, in the order of the C loop (the step 6 README) |

## After every generation or regeneration (steps 5 to 8) *(equivalent)*

Run all three, and deal with what they list before going on: a routine the C reaches and `functions.txt` does not list stops the
build from C much later, and an entry that is no function is built as code.

```
python3 tools/common/boundaries.py --discover
python3 tools/5-generated/rawcalls.py
python3 tools/5-generated/remaining.py
```

`remaining.py` ends with "Likely not functions" when it finds any: entries that are in no row of the report. Read each one
(`tools/sim/shdis.py --func <name>`); a table or other data loses its `F` line or becomes a `D` line.

## The C loop: Equivalent first (step 6) *(equivalent)*

The loop, the three checks before any C, writing the C and the cases, many workers at once with their brief, and live data: "What to do" in the
equivalence path of [`tools/6-agentic/README.md`](tools/6-agentic/README.md).

## Building from C (step 8) *(equivalent)*

What `layout.txt` must keep out of the build and the dropped arguments to fix before the first build: "What to do" in the
equivalence path of [`tools/8-build/README.md`](tools/8-build/README.md).

## Runtime repairs (step 9) *(equivalent)*

The disc from C stops, hangs or restarts: after a tools update, in Flycast, on the console with the coder's cable and without it.
"What to do" in the equivalence path of [`tools/9-runtime/README.md`](tools/9-runtime/README.md).

## Debugging the native port (decomp-based project A) *(equivalent)*

"Debugging the port" in [`tools/A-port/README.md`](tools/A-port/README.md).

## Changing the game *(equivalent)*
The boot block is not free space. The entry stub copies the start of the executable elsewhere and
runs it there (seen on a game linked at `0x0C010000`: `0x0C010100-0x0C014000` to `0x0C004000`),
and the filler after the boot code, which looks unused and has no pointer into it, can be reused
once gameplay starts: code placed there can give a black screen. Space that has worked for new
code: an unused function the game's own code already calls.
