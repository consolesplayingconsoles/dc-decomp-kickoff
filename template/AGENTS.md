# Decompiling this game

This repo rebuilds the game's `1ST_READ.BIN` byte for byte. Keep it that way: every change ends
with `bash build.sh` printing `MATCH`.

**Get the tools first.** If `tools/` is missing, download dc-decomp-kickoff's toolset at the version in `KICKOFF` before anything else:

```
git clone --branch "$(cat KICKOFF)" --depth 1 https://github.com/consolesplayingconsoles/dc-decomp-kickoff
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
| 7 | Code size reduction | `tools/7-reduction/`: `shrink.py <name> ...` writes a function again and keeps the new C only when it compiles smaller and still passes its cases; `hoist.py [--loose] [--apply] <name> ...` holds a value the C reloads at every use in a local, as the original did. The target is the room the original code had: `make c` stops at `layout` while the C does not fit. A rewrite of a proven function (a shrink pass, a regeneration or C written by hand) is accepted only when `equiv.py` proves it on cases that cover at least 70-80% of the function's instructions (the `N of M instructions` of its line; aim far higher), and the instructions left uncovered are not a whole branch; below that the old C stays. `equiv.py` calls a function Equivalent whatever its coverage, and `shrink.py` does not enforce the bar: raise coverage with `tools/6-agentic/fuzzcases.py`, `casesearch.py` or hand-written case JSON. |
| 8 | Build from C | The SDK and the other libraries stay the original bytes by default; building them from C as well is possible, and is work for the user. `make c` (`tools/8-build/retcheck.py` first: every function's result register against its declaration; then `pointers.py`, `symbolize.py`, `movecheck.py` and `tools/8-build/mbuild.py`: the executable from the C on the movable split, `build/mbuild/game.bin`), `make disc GDI="<disc>.gdi"` (a disc image with it). `tools/8-build/cbuild.py` is the build in place, run by hand: prep, compile, prelim, unity, layout, link, fit (`build/cbuild/game.bin`); the regions come from `layout.txt` (`tools/common/layout.py`). The check: the image has the original size, and outside the game code only the pointer words to game functions differ |
| 9 | Runtime repairs | Traces each stop to its function and the step that caused it, fixes it there and builds again until the game is stable; Flycast GDB is the last resort when reading does not settle it, and a bug that only the console shows is read with the serial debugger (`tools/9-runtime/serial_debug.py`). After a tools update, `tools/9-runtime/survey.py` lists the generated functions today's generator would write otherwise (read-only). `status.txt` records how far it gets: `[x]` reached, `[ ]` tested and not reached, `[?]` not tested yet |

**Decomp-based projects.** What this decomp makes possible. None of them is a step: A, B and C can start once enough C is proven and D as soon as the maps of step 3 exist; the user
decides whether and when, and each is announced by its letter and title (`=== Decomp-based project A: Native ports ===`).

|   | Decomp-based project | In this repo |
|---|---|---|
| A | Native ports | Runs the game somewhere else from the proven C. The ports: `linux-x86-64` (an x86-64 Linux program; Crazy Taxi runs on it) and `dreamcast-gcc` (the game built again for the Dreamcast with `sh-elf-gcc`: a place and its own prompt, `tools/A-port/dreamcast-gcc/PROMPT_setup.md`, which offers sh4zam of project C); `macos-arm64`, `mister-arm`, `web`, `windows`, `linux-arm64`, `psp`, `wii` and `ps1` are a place each, with a port made from a decomp as its example. The ports are at an early stage and contributions are welcome. Each port's own tools and prompts are in its folder of `tools/A-port/`, what every host port uses is in `tools/A-port/` itself, and a port with code to start from has it in `port/<port>/`. Starting the project, ask the user which ports they want, one or more. A host port is three tasks, done in this order, each a task of its own with one prompt given to an agent as it is: **setup** (`tools/A-port/linux-x86-64/PROMPT_setup.md`: `game.h`, `game.c`, `nlib.c` right for this game), **build** (`tools/A-port/linux-x86-64/PROMPT_build.md`: the program links, and what the build left out is read and explained), **boot** (`tools/A-port/linux-x86-64/PROMPT_boot.md`: from a program that links to a game that reaches its first screens with a picture). A task starts only when the one before it reached its end; one that finds the earlier state wrong stops and says so. The build is told which port (`native_build.py --target linux-x86-64`; none is the default) and `port/linux-x86-64/README.md` has the commands. The console build and the decomp are complete without the SDK as C; for a port, every SDK function needs C except the hardware drivers (`sdk.txt`'s `hardware` lines); how to debug it is in "Debugging the native port" below. It needs nothing from steps 7 to 9; what it finds goes back to steps 2, 5 and 6 |
| B | Game mods | A layer of source changes over the decomp (`layer.patch`), applied to a copy of it and built by the decomp's own `make` and `make disc`. The decomp itself is never edited for a mod. Start from `examples/sample-mod/` (an empty layer that builds the base game; its `README.md` says how a mod is made from it): copy the folder under the mod's name. After a change to the decomp (a rename, a regenerated file) build every mod again: a layer that no longer applies stops its build and is written again (`build.sh --layer`) |
| C | Optimizations | A mod whose layer changes the game's own code for speed. Before starting one, read `tools/C-optimizations/README.md`. It is at an early stage and contributions are welcome: its first prompt is `tools/C-optimizations/PROMPT_sh4zam.md` (sh4zam's memory routines first, one link flag, then what the user chooses, on the `dreamcast-gcc` port of project A, whose setup offers it) |
| D | Language translation | The game's text in another language. Before starting it, read `tools/D-translation/README.md` (what the decomp gives, what Shuriken Explorer shows, what earlier translations found; early stage, contributions welcome). It needs no C, since the build takes the assembly for whatever has no C yet: step 3's text map (`text-map/`) and text dump (`text-dump/`) say where the text is. The analysis is the agent's: the maps say where text is; what it takes to change it is worked out per game, by reading the files and the code that uses them. **Where the text lives**: `text-map/exe_strings.tsv` has the executable's strings with every pointer to them, `files.tsv` the text density of each disc file; a game may keep nearly all its text in its own message files, one set per language: list those in `models.txt` (`text <disc path>`) so `text-dump/` holds them. **The format of those files**: work out their layout from the bytes and from the function that reads them: the encoding, how a line ends, the tables of offsets or lengths in front of the text. **The font**: find where the glyphs are and whether the target language's characters have one; add the missing ones. **Length**: a translated line is longer; find the buffers and slots with a fixed size (a field, a file's slot in a table on the disc) and test with a deliberately long text; a file that grows is moved to free sectors of the disc by `tools/8-build/disc_patch.py`, and a table in the executable that records its position and size is changed in `asm/`. **Text in images**: `bash textures.sh <disc.gdi>` puts every texture on one page; a person looks through it for drawn text. The text is the user's or the translator's to write; the agent's part is finding, format, font, limits and the rebuild. **The rebuild**: Text in the executable is changed in the data words of `asm/` (`tools/1-2-baseline/apply_bin.py` writes a modified executable's changes into them) and rebuilt with `DC_EXPECT_CHANGES=1 bash build.sh`, which lets a changed game through; changed disc files go under `disc/`; `bash disc.sh <disc.gdi>` writes the rebuilt executable and those files into a copy of the disc |

**Before starting a step, read its tools' README**: how the step's tools work and fit together.
[1-2](tools/1-2-baseline/README.md), [3](tools/3-assets/README.md), [4](tools/4-boosts/README.md),
[5](tools/5-generated/README.md), [6](tools/6-agentic/README.md), [7](tools/7-reduction/README.md),
[8](tools/8-build/README.md), [9](tools/9-runtime/README.md), decomp-based project A: [the ports](tools/A-port/README.md), decomp-based projects B and C: [the sample mod](examples/sample-mod/README.md); what the check of steps 5 to 7
compares: [`tools/sim/README.md`](tools/sim/README.md); a game with code overlays: [`tools/overlay/README.md`](tools/overlay/README.md).

**Step 2, a note on missed routines:** a routine that is only passed around as a pointer (a callback, a task) is called by nothing.
Run `python3 tools/common/boundaries.py --discover` and list what it finds before step 5: left unlisted it is missing from the
progress figures, and `make c` (step 8) refuses it once the C around it replaces its piece.

If you are the session that ran the kickoff and the user chose to continue, this file is your instructions. If you are a new session,
you are a guided agent: read this file, run `python3 tools/progress.py` to see where the run stands, and start at the first step not done.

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
2. Take the Katana SDK out of the README, `AGENTS.md` and `.env.sample`: the build uses the compilers `get_compilers.py` fetches (it is in the repo's root, from the template), and `SDK_PATH` may also name the user's own SDK.
3. Do not commit `tools/`: it stays git-ignored and the README says where to get it.
4. Commit all of it together, through the pre-commit hook.

## Layout *(both)*
- `functions.txt`: every function (`F <addr> <size> <name>`). The source of truth for names and
  boundaries: `asm/` is generated from it (`python3 tools/1-2-baseline/split_asm.py 1ST_READ.BIN "$(cat BASE)"
  functions.txt .`).
- `asm/<addr>_<name>.src`: one file per function, in link order (`objects.txt`). Each starts as data
  words (`.DATA.W`), which is what makes the first build match.
- `src/<file>.c`: C for the game's code. (equivalent mode: without a header it is checked for behaviour only
  (`tools/sim/equiv.py`) and stays out of the build; in matching mode every file has a header.) A file whose first line is `/* @unit <start>-<end> [shc options] */`
  replaces every asm file in that range (`tools/1-2-baseline/units.py`, `tools/1-2-baseline/fill.py`). A unit with constant
  data (tables, strings) adds `@data <dstart>-<dend>`: the range where the original link put that data. Its ends are
  `D <addr> 0 data_<addr>` lines in `functions.txt` (data boundaries, not counted as functions).
- `sdk/<library>/<file>.c`: the SDK's C (the bundled libraries of `sdk.txt`), one folder per library (`shinobi/`, `kamui/`, `naomi/`, `runtime/`, `sofdec/`). A file is found by its name without `.c`, which is unique across `src/` and `sdk/`; its cases stay in `tests/<name>/`. The console build compiles `src/` alone and gives the same executable with `sdk/` there or not; a port builds from both.
- `symbols.txt`: `<addr> <name>` for what the C uses that no file defines yet (RAM, data still inside
  asm); the linker gets them as defines.
- `sdk.txt`: the bundled Sega SDK's code. `python3 tools/progress.py` reports the state.
- `tests/<file>/<function>.json` *(equivalent)*: test cases for a function (a list; each gives registers, bytes to
  put in memory, return values for the calls it makes, optionally a RAM dump to start from:
  `tools/sim/sh4sim.py`). `tests/equivalent.txt`: the functions `tools/sim/equiv.py` found equivalent.
- `python3 tools/sim/shdis.py <start> <end>`: SH-4 disassembly with FPU, pool values and names, to
  read the original while writing C.
- `BASE`: the address the executable is linked at. `1ST_READ.BIN`: yours, never committed.
- Names: `FUN_<addr>` is unknown; anything else came from SDK signatures or
  reading the code.

## Naming (step 2: fast, safe, worth doing first) *(both)*
Rename in `functions.txt`, delete the old `asm/<addr>_FUN_<addr>.src`, re-run `split_asm.py`, build:
still `MATCH` (names never change bytes). A function missed by the analysis (`tools/1-2-baseline/missed_funcs.py`
lists candidates) is added the same way, as `F <addr> <size> FUN_<addr>`. Its size runs to the end
of its last `rts` and delay slot before the next entry, pool included: a function with a literal
pool in the middle of its body (a stray "branch" inside the pool fools a linear sweep) is sized
that way, not by where the sweep stopped.

Optional, when RetroArch with the Flycast core is at hand: `tools/6-agentic/live.py` reads the running game
by address or by name (`python3 tools/6-agentic/live.py watch <name>`, `vec <name>+4`), so a global's
name can be checked against what the value does in play. Setup and commands: `tools/6-agentic/live.py` with
no arguments. Reading the code stays the evidence; a live value confirms it or sends you back.

## Matching (step 5 in matching mode; also written in step 6 in equivalent mode) *(both)*
1. **Find the unit.** The compiler's literal pools are shared by every function of one source file,
   and `bsr` calls only reach functions of the same file: a unit runs from just after the previous
   file's pool (and its padding) to the end of its own last pool. Both ends must be function
   boundaries in `functions.txt` (`units.py` refuses otherwise).
2. **Write `src/<unit>.c`** with the `@unit` header, every function of the unit in address order.
   Globals and data the code uses go in `symbols.txt` (C names, no leading underscore).
3. **Build.** `build.sh` compiles it (`shc` with the flags in `build.sh` plus the header's options),
   lays it out like the original (`fill.py`) and links it in place. Iterate until `MATCH`.
   Compare function by function while iterating: the first wrong function shifts everything after
   it, so a whole-file byte compare says little.
4. **Progress**: `python3 tools/progress.py`.

A unit goes in only when all of it matches. One that will not match after a fair try stays asm,
written down (what differs) for later; move on.

## Matching notes *(both)*
- Options starting with `+` in an `@unit` header go to `fill.py` or `build.sh` (the original's literal-pool layout: `+pool32`, `+pool00`,
  `+tail0900`, `+poolafter=`, `+synth16`; another `shc` flag set: `+<x>flags`; another `shc` release: `@shc <release>`, the compiler under `SDK_PATH` that says it is that release;
  `@ddata`/`@bdata` pieces; a unit in a folder of `src/`), the others to `shc`. A unit that asks for none gets the default layout. What each is
  for: [`tools/1-2-baseline/README.md`](tools/1-2-baseline/README.md). `python3 tools/common/fcmp.py src/<file>.c [function ...] -v` compares a file function by
  function; `python3 tools/7-reduction/permute.py src/<file>.c <function>` tries rewrites that keep the meaning.
- Code overlays (a game with `overlays.tsv`): `bash build.sh --overlay <name>`, `bash build_overlays.sh`; [`tools/overlay/README.md`](tools/overlay/README.md).
- Library-style code padded with `nop`s to 16 or 32 bytes between functions and before branch
  targets was built with `-align16`: put it in the `@unit` header.
- Gaps the compiler reserves (`.RES`) were filled with `0xEE` by the original link; padding before
  the next unit too. `fill.py` does both.
- Register choice follows how the C is written: `if ((x = f()) != 0)` versus `x = f(); if (x)`,
  `a == b` versus `b == a` (operand order of `cmp/eq`), an early `return` versus an `if` block, a
  value re-read from memory versus the one just stored (`if ((e->prev = p->prev) == 0)`).
- A difference that no rewording moves is worth checking against another compiler version before
  more rewording; if two versions give the same bytes, it is the C.
- Idioms that decide matches (details in the kickoff skill: [getting a source file to match](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/matching-c.md)):
  `x ? 1 : 0` for a bit field set from a call (not `!= 0`); one-bit fields rather than `& mask`
  tests on a flags byte (no `extu.b`); a whole-word field (`unsigned int f : 32`) when the original
  stores through a computed address (`mov.w off,r2; add rP,r2; mov.l rX,@r2`); globals read at
  constant offsets as struct members, not array indexing; if/else order decides block layout and
  stack slots (local declaration order does not); a block-scoped temporary can stay in a register
  where a function-scoped one spills; `unsigned` can change which constant register is shared.
- Compiler runtime routines (`__modls`, `__bfslu`, `__quick_evn_mvn`, `__quick_odd_mvn`, ...) are
  named in `functions.txt` with one underscore less (`_modls`): the asm exports `_<name>`, so the
  label is exactly what the compiler calls and a C unit links without `symbols.txt` entries for
  them. If one is still `FUN_...`, rename it.

## Tools to try (steps 5 and 6) *(equivalent)*

Games differ, so there is no fixed order. Try a tool on a small sample, note what it gained and what it cost, keep it if it pays and drop it for this game if it doesn't. Write the result in `state/` (gitignored project state) so the next session does not repeat the experiment.

**For a library function, look before writing it.** [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide) points to what is already known about the SDK code: follow its
`AGENTS.md`. What it finds is reference, proven here like any other C.

| Tool | Try it when | What to measure |
|---|---|---|
| `tools/5-generated/gen_equiv` (a try run, then the whole game) | Always first: it is the cheapest and runs in parallel | Functions gained, seconds per function, the blockers in `build/gen_failed.txt` |
| `tools/5-generated/gen_equiv --draw src/<file>.c` | You wrote C by hand and need cases | Instructions the cases ran, as `equiv.py` reports them |
| `tools/5-generated/gen_equiv --retest` | Generated functions have weak coverage | Coverage before and after |
| `tools/1-2-baseline/checksizes.py` (`--hidden`, `--merge`) | Function sizes look wrong or entries run into each other | Entries fixed; `build.sh` still prints MATCH |
| `tools/5-generated/sdk_source.py` | You have the SDK's own library source | Functions verified byte-identical |
| `tools/5-generated/classify.py`, `tools/1-2-baseline/missed_funcs.py` | Choosing what to take next, or finding code not listed as functions | Functions per class; code left unlisted |
| `tools/6-agentic/gdbsnap.py` | A function depends on run-time state (a loop, a dispatcher, a struct) | Struct fields or counters found |
| `tools/5-generated/gen_equiv --recheck [--rebuild]` | You fixed the checker, the compiler flags or the C writer | Kept functions that now pass, without drawing their cases again (`state/kept`) |
| `tools/5-generated/remaining.py` | Choosing what to take next | Functions and bytes per state, and per cause |
| `tools/5-generated/diverge.py <function>` | A generated function differs from the original | The first mismatching call and where each side's value came from |
| `tools/5-generated/overreads.py src/<file>.c [function ...]` | A build from C runs in the emulator but not on the console, or before trusting a file of proven C | Functions whose C differs from the original when unused RAM holds junk instead of 0 (reads memory the original does not); how many cases touched unset memory at all |
| `tools/common/consistency.py` (`--fix`) | After several runs overlapped, or before a commit. It is expensive: it needs the operator's approval each time | C defined twice, cases without C, C without a recorded pass, a call without an argument the original sets (`short call`) |
| `tools/1-2-baseline/sdk_identical.py` | Functions that look like the SDK's own library code | Functions byte-identical to the compiled SDK libraries |
| `tools/1-2-baseline/compiler_rules.py <rules folder> [--write]` | You want to know which compiler and options built a part of the game | The stretches of code where a rule of dc-sdk-decomp-guide decides, and what it says there (`--write`: as hint lines of `compiler_scan.txt`) |
| `tools/6-agentic/handcase.py <function> <cases.json>` | The random draw of cases never finishes for a function (a loop over a list that finds a cycle, a wait for a flag) | The function becomes Equivalent on your hand-made cases; the instructions they ran |
| `tools/6-agentic/fuzzcases.py <function>` | A function's cases leave instructions unrun | Instructions run before and after: a new case is kept only when it runs one no kept case ran |
| `tools/6-agentic/frametest.py <function> <snapshot prefix>` | The cases cannot show a missing stack word or a wrong argument; needs a full snapshot of the original, RAM and registers (`tools/9-runtime/flycast_gdb.py snap`) | Functions whose C differs from the original on the real game state |
| `tools/6-agentic/codeaddr.py` (`--apply`) | The C hands one function to another as a number (a callback, a stored function pointer), which stays put when the code moves | Numbers rewritten to function names |
| `tools/6-agentic/poolconst.py` (`--apply`) | The C reads constants from the original's literal pools by address, which a build from C breaks | Reads turned into constants |
| `tools/6-agentic/poollist.py <name or address>` | Writing a function by hand, to see what its literal pool holds | Pool values, and the RAM addresses `symbols.txt` is missing |
| `tools/6-agentic/unpoke_code.py` (`--apply`, `--drop-faulting`) | Cases poke the original's own literal pool or code, or the original faults on a case | Case files fixed; faulting cases taken out |
| `tools/6-agentic/parts.py map\|read <function>` (`PROMPT_parts.md`) | One function far larger than the rest, or a timeout of its own | Parts of at most 600 instructions, and each part's C |
| `tools/5-generated/audit_equivalent.py` (`--fix`) | After runs were stopped, or before a commit | Names in `tests/equivalent.txt` with no C behind them (exit 1 when there are any) |
| `tools/5-generated/sdk_place.py` (`--fix`) | SDK functions have their C in `src/` (the commit is refused) | Files moved to `sdk/<library>/` |
| `tools/5-generated/srcmap.py` | You want the original source files' boundaries | `state/srcmap.tsv`: runs of functions tied by shared literal pools and branches |
| `tools/5-generated/status.py` | Long jobs are running and you want to know where they are | Each job, how long it has run, the last line of its log |
| `tools/5-generated/watch.py <run> ...` | Generator runs are going, under a monitor | One progress line per run, and a DONE line at the end |
| Hand-written C with cases | The tools above have run dry | Functions per hour, in the order below |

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

Take the functions that unlock the most others first: many callers, a family of similar siblings, or a neighbour whose size or arguments they settle. Smallest-first is only the tiebreak.

1. **Write `src/<file>.c`**: the functions you read, in C, as the original source would have them
   (one file per original source file is the goal, but a few functions are fine to start).
   Outside names it uses come from `functions.txt`, `globals.txt` and `symbols.txt`.
2. **Write cases** in `tests/<file>/<function>.json`: the inputs that reach each branch (registers,
   memory bytes via `poke`, a RAM dump for the world state), what each call it makes returns, and
   what each case covers (`about`). Split them `{"dev": [...], "holdout": [...]}`: write the dev
   cases first and iterate on them; then write holdout cases the C was never checked against (other
   values, another RAM dump) and run once more. A function counts only when both pass.
   Before writing C, run the three checks (the section below): the
   size is right (`python3 tools/1-2-baseline/checksizes.py <name>`: a literal pool mid-body ends a listing early), the
   function can be C (`python3 tools/5-generated/classify.py <name>`: a control register SHC has no intrinsic for, and `ldtlb`, cannot) and every name it uses exists (`python3 tools/6-agentic/poollist.py <name>`; `python3 tools/sim/shdis.py --func <name>`
   prints it).
3. **Check**: `python3 tools/sim/equiv.py src/<file>.c` (`-q`: only what is not Equivalent). Each function runs in the SH-4 interpreter
   twice per case, the original bytes and your compiled C, and must agree on calls (target and the
   arguments the callee takes, from the prototype you declare for it; the compiler's `_...` runtime helpers
   run for real; a stack address is "the stack"), memory writes, cache operations and the return register (from your prototype; if you mix up int and float, the original's; a `void` whose value a caller uses does not pass).
   A call may fill an output slot: `"poke_arg": {"r7": "<hex>"}`. `DIFFERS` names the
   first case and what differed. A function with all cases agreeing is Equivalent: it goes into
   `tests/equivalent.txt`, and its evidence (address, size, file, case counts, what they cover)
   into `docs/equivalent.md`, one entry per function.
   Blind spot: the simulator gives 0 for RAM a case did not set, so C that reads memory the original does not passes whenever that memory is 0 (a console holds leftovers there). `python3 tools/5-generated/overreads.py src/<file>.c` reruns the cases with junk in unused RAM and lists the functions that differ; a report, it records nothing.
4. **Name it**: a function written by hand has been read by someone, instruction by instruction, which no generated function has.
   That reading is the costly part and it is already paid: before moving on, give a function still called `FUN_<addr>` the name
   of what it does, in the style of the names around it (who calls it and with what, what it calls, what it writes), and do the
   same for the globals it settled. `python3 tools/common/rename.py <map> --apply` renames it everywhere at once (the C, the
   cases, the evidence). A name you are not sure of is better left as `FUN_<addr>` than guessed.
5. **Progress**: `python3 tools/progress.py`.

Cases are the evidence: one case proves little; cover each branch and edge (zero, negative, the
values the game really uses). A RAM dump from the running game (`tools/6-agentic/live.py`) gives real
world state to start from.

## Before writing any C: the three checks (step 6; a minute each, scripted) *(equivalent)*

1. **The size is right.** `python3 tools/1-2-baseline/checksizes.py [name ...]`: a function with a literal pool in
   the middle ends at its last `rts` and delay slot, not at the pool; listings made by a linear sweep stop
   too early, and the C then "stops" or jumps to an address just past the function. Fix the `F` line
   (`functions.txt`), re-run `split_asm.py` and `build.sh` (still `MATCH`). Read the function first:
   `python3 tools/sim/shdis.py --func <name>`.
   `python3 tools/1-2-baseline/checksizes.py --hidden` is the other direction: an entry listed longer than its code has
   another function inside it, which counts as proven with the entry though no case runs it. Split it (`functions.txt`,
   `split_asm.py`, build `MATCH`) before counting.
2. **It can be C.** `python3 tools/5-generated/classify.py [name ...]`: a control register SHC has no intrinsic for
   (a banked register, DBR, SSR, SPC, SGR) has no C form, and `ldtlb` is blocked. The FPU register banks (`frchg`, `fschg`),
   `ftrv`, `fipr`, prefetch, `trapa`, `sleep`, `tas`, GBR and VBR are fine: SHC has intrinsics for them, and the cache
   instructions get an inline-assembly helper. `fsrra` and `fsca` are fine: the simulator gives the hardware's own bits for
   them (`tools/sim/sh4fpu.py`). Moving SR to or from a register is fine: SHC's `get_imask`/`set_imask` (`_builtin_get_imask`,
   `_builtin_set_imask`) write it in C. `fipr` and `fmac` are fine with values that are exact in float (they round once).
   Classify first; do not spend a try on a function that cannot be done. Run `checksizes.py` first: the
   classifier reads only the listed size.
3. **Every name it uses exists.** `python3 tools/6-agentic/poollist.py <name>`: each literal-pool value, as a
   function (or "no F line": a function the analysis missed, add it to `functions.txt`), a RAM address
   (its name, or `MISSING`: add `<ADDR> <name>` to `symbols.txt`; a pool word that is a RAM address is the
   *address* of a global) or a plain number.

## Writing the C (step 6) *(equivalent)*

The first function of a group costs a few minutes; the rest are mechanical.

- Constants: take them from the pool bits, not from a decimal (`0x3f317217` and `0x3f317218` are different
  `ln 10`s). Compare the original's value with `struct.pack('<f', ...)`.
- 16-bit pool constants (`mov.w @(...),Rn  ; =4304 (0x10d0)`) are field offsets or counts: read the decimal
  and the hex that `shdis.py` prints; do not treat a decimal as hex.
- A pool word that is a RAM address is the address of a global: pass `&g`, not `g`. Whether that global holds a pointer (a
  double dereference) is only visible in the instructions after the load.
- Read each `tst` / `bf` polarity from the disassembly, not from what the code should do.
- A skip path that ends in a shared `rts` or a tail call returns whatever the caller left in `r0`: declare
  such a function `void`, or the check compares a leftover.
- A variadic callee is fine to declare `(char *fmt, ...)`: both versions leave the same registers.
  Only a function whose own definition is variadic cannot be written in C.
- A function that compiles to `_divlu` or `_modlu` needs `extern void _divlu(void); extern void _modlu(void);`
  (like `_quick_odd_mvn`) so the linker defines the helpers.
- Duplicate function names in `functions.txt` (the linker takes the first): give the copies unique names.
- To see what the compiler made of your C, run `tools/sim/shdis.py --func` on the compiled file: copy
  `build/equiv/<file>.bin` into a scratch dir as `1ST_READ.BIN` beside a `BASE` holding `0E100000`.

## Writing the cases (step 6) *(equivalent)*

`python3 tools/5-generated/gen_equiv --draw src/<file>.c` writes the cases for C you write by hand (an existing file is kept
unless `--force`): they are drawn from the prototype and chosen by how much of the original they run, so a small function
gets full coverage without a hand-written JSON. Write cases by hand only for what coverage shows nobody reached.

- Keep a generator script per file that writes the `tests/<file>/<function>.json` cases (helpers for pokes, floats, call
  returns).
- Cover every branch and edge. A case for every failure branch is what shows a wrong prototype that passed by luck.
- Write the holdout cases *after* the C passes the development ones, with other values (a pilot worker wrote both in one pass
  and said so: that is weaker evidence).
- Tail calls and calls through a table check fine: `"calls": [{}]`, with the table poked in memory.
- A callee that fills an output slot (a loop that reads a cursor it passed by pointer) is a case with
  `"poke_arg": {"r7": "<bytes>"}` on that call: the bytes are written at the address `r7` holds.
- Stack arguments after the fourth are set with `poke` at `0DFFFF00`, `0DFFFF04`, ... (r15 starts there).
- Hardware registers are set with `device_reads`.
- A loop that polls millions of times cannot be covered (the mocked calls are a finite list): leave that
  path out of the cases and say so.

Pass one name to `checksizes.py`, `classify.py` and `poollist.py` per call when scripting in zsh: an unquoted variable
holding several names is not split there.

## Running many workers at once (step 6) *(equivalent)*

- Split the candidate list into groups of about 20 (smallest, named, plain C first). One worker per group,
  its own `src/<group>.c` and `tests/<group>/`, nothing else of its own.
- Shared files are the trap: `tools/sim/equiv.py` rewrites `tests/equivalent.txt`, `docs/equivalent.md` and
  `build/equiv/*.log`, and `functions.txt` and `symbols.txt` are edited by everyone. Run every check and every
  edit of those through one lock (a `mkdir`-based wrapper, `build/eqlock.sh <command>`), and append symbols
  only after `grep -i <address> symbols.txt globals.txt` shows no name. Use `g_<address>` for unnamed globals so
  two workers name one address the same.
- Brief each worker with the full rules (below); no git, no `build.sh`, no editing of tools. Ask for a
  table (function, state, note), the size fixes and symbols added, and the lessons.
- After they finish: re-run every group yourself (`python3 tools/sim/equiv.py -q src/<group>.c`), re-run
  `split_asm.py` and `build.sh` (sizes changed: `MATCH`), then `progress.py`. A worker's count is a claim;
  the tool's output is the evidence.

## Worker brief (fill in the batch letter, list file and repo path) *(equivalent)*

> You are one of several parallel workers writing Equivalent C for small functions of a Dreamcast decomp.
> Your list is `<file>` (address, size, name). Run commands from `<repo>`. Read `AGENTS.md` and the
> examples `src/<example>.c` with `tests/<example>/`. Write C to `src/<group>.c` and cases to
> `tests/<group>/<function>.json` (dev first, then holdout written after the C passes dev; every branch).
> Run `python3 tools/1-2-baseline/checksizes.py <name>`, `classify.py` and `poollist.py` first. Always run the check
> through the lock: `build/eqlock.sh python3 tools/sim/equiv.py -q src/<group>.c [function]`. Fix a wrong size
> or add a symbol only through the lock / a grep first. Never touch other files, `tools/`, `docs/`,
> `tests/equivalent.txt`, git, or `build.sh`. Blocked (the C cannot express it): say why and move on. At most
> two attempts per function, then mark it FAILED with the first DIFFERS line. Final report, under 450 words:
> a table function / address / state (EQUIVALENT n cases, BLOCKED reason, FAILED diff) / note, the size fixes
> and symbols you made, and the lessons. Report only what `equiv.py` printed.

`build/eqlock.sh`:
```sh
#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
n=0; while ! mkdir build/.eqlock 2>/dev/null; do n=$((n+1)); [ $n -gt 600 ] && exit 1; sleep 2; done
trap 'rmdir build/.eqlock' EXIT
"$@"
```

## Live data (step 6) *(equivalent)*

Static reading runs dry where a function depends on run-time state: what a loop sees, which branch a
dispatcher takes, how a struct fills in. RAM is dynamic, so one dump is a single frozen moment; a
timeline of snapshots shows which bytes change together.

1. The user starts a Flycast built with the GDB server (release builds have none; see `tools/6-agentic/gdbsnap.py`),
   with `-config config:Debug.GDBEnabled=yes`. The agent never starts or drives the emulator.
2. `gdbsnap.py timeline REGIONS --every S --count N` while the user plays the scene in question; label
   each run after the scene.
3. `gdbsnap.py diff A.json B.json` in the decomp repo: the changed words, each with the nearest global.
   Words that change together are a struct; a word that steps by one is a counter.
4. A snapshot is also an `equiv.py` case: a `"dump"` case runs the original and the C from that RAM.

Each snapshot pauses the game for the read (about 580 KB/s, so a 1.5 MB region takes under 3 s); keep the
regions to what the question needs. The port listens on every interface while that Flycast runs.

Only live data needs the user: to start the GDB build and to play the scene. Ask for the scene, not for a
dump: the agent takes the snapshots itself.

## Building from C (step 8) *(equivalent)*
The libraries are not game code, so they are not built from C: before the first build, `keep` in `layout.txt` must cover the
NAOMI library and C runtime (`nl*`, sprites, textures, the `nl_objasm_*` renderer) as well as the Katana libraries. Their functions then
stay as the original bytes at their address, whatever C exists for them. The block starts at the library's first function
(`nlInitCommonTexture`, 0xA0 before `nlFreeCommonTextureAll`, or earlier: every function the library reaches by `bsrf` or `braf` at a fixed distance must be inside the block, or the call lands elsewhere once the code moves) and runs on to the end of the C runtime. Left in
`game`, the library's hand-written assembly passes state in registers and the T flag, so C for part of it breaks what the rest relies on,
and `tools/sim/equiv.py`, which compares results, memory and calls, cannot see it.

Dropped arguments: a pass-through trampoline (a few bytes that jump on to another function, r4-r7
untouched) whose C predates the generator's count of pass-through arguments is `(void)` in C, and
`tools/sim/equiv.py` compares its callers on that, so a call that drops the arguments still passes and the
callee reads leftovers on the console. Before the first build, list the trampolines whose C takes fewer
integer arguments than `state/arity_scan.json` gives for the original, regenerate them and their callers
(`python3 tools/5-generated/gen_equiv --regen <name> ...`), and fix by hand (`/* manual: */`) a caller
that still passes fewer than the original sets before its `jsr` (delay slot included). An entry `"pass-through"` in the scan is
a trampoline that jumps through a table (its target is read from memory): its arity is unknown, not zero, so list those too, regenerate their callers, and
check each caller against the registers the original sets before the call.

## Runtime repairs (step 9) *(equivalent)*
The disc from C stops, hangs or restarts. Find the function, and the step that caused it, before changing anything. Never write another
capture script: add what is missing to [`flycast_gdb.py`](tools/9-runtime/flycast_gdb.py) (its docstring has every command), with a test.

### After a tools update, or when a stop is traced to generated C
Run `python3 tools/9-runtime/survey.py` (or with the function's name): generated C does not get a generator fix by itself. It changes
nothing and writes `build/survey/report.txt`: `differs: calls` first, then `differs: code`. A difference is not proof that the old C is
wrong, and a size pass or an edit shows the same way: choose what to write again, and prove it.

### In Flycast: a stop that shows in the emulator
Use a Flycast built with the GDB server, started from a terminal with its output in a file, on a copy of the emulator that is not the
user's. Then, in this order:
1. **Read the emulator's log.** `SB/HOLLY: System reset requested` is a reset the code asked for: the game's exit routine, or the
   CPU reaching the boot ROM (its start code resets when it is not a power-on). A fault with interrupts blocked prints its own line.
2. **See where it stops**: start with `-config config:rend.EmulateFramebuffer=yes` and `dump A5200000 96000 <out>` every few seconds
   (640x480, 16 bits a pixel).
3. **Check the built image for stale addresses** before running anything more: pointers moved by the build against the original.
4. **`running 120` before anything else on the CPU.** Until the game's vector base shows, the loader is still writing: breakpoints
   and patches are overwritten and report nothing. The boot ROM and the BIOS menu run at the game's own addresses, so a program
   counter names game code only with the game's vector base.
5. **A restart**: `trail <s> 0.02 0 0 <out> 192 --vbr` keeps the last 60 states, with their stacks, before the game's vector base goes.
6. **What ran last**: `bp <s> <out> @all.txt` with every function's built address (from `build/mbuild/game.map`) logs each first
   call in order. Each costs a stop: give it several times the time the game needs to get there, and check the last entry is near
   the stop.
7. **One suspect**: `hook` counts its calls and returns; `write <address> feaf0900` holds the CPU at an entry; `snap` takes registers
   and RAM there.

Facts that cost a day each:
- Breakpoints are matched on `8C...`, the address the CPU reports; the script takes either mirror.
- The boot ROM cannot be patched or take a breakpoint, and sampling does not catch the CPU in it.
- Sampling slows the game several times over: a state a few seconds in takes minutes to reach.
- Stack words are leftovers as much as they are callers: confirm a suspect with `hook` before reading its C.

### On the console, with the coder's cable
A stop that only the console shows: use the serial debugger ([tools/9-runtime/README.md](tools/9-runtime/README.md) says what it is).

Once per game:
- Give [PROMPT_serial_debug.md](tools/9-runtime/PROMPT_serial_debug.md) to an agent. It writes `tools/9-runtime/gen_dbg_patch.py`, the game's copy of [dbg_patch_template.py](tools/9-runtime/dbg_patch_template.py) with its `GAME` block filled (where in RAM the payload sits,
  which two functions it is polled from) and checks the build calls the patcher. Until then `SERIAL_DEBUG=1` stops the build and says what is
  empty.

Each time:
1. `SERIAL_DEBUG=1` in `.env` ([.env.sample](.env.sample) documents it; `0` or no line builds without the payload), then build as usual
   (`make c` or `make disc`). The executable's name does not change.
2. Plug the cable, start `python3 tools/9-runtime/serial_debug.py hello`, then switch the console on: it waits for the payload's
   first message. The port is the one USB-serial adapter found, or `--port`.
3. Look, with the commands in the README.

Before reading memory:
- A build moves the game's data: an address in the original's code is not where the build keeps it. Take addresses from the built
  executable's literal pools and from `build/mbuild/game.map` (`ENT` compiled C, `DAT` the original's code, moved).
- A read of an `8C......` address goes through the CPU's cache and shows what the game itself reads; the same address as `AC......` reads the
  RAM under the cache, which differs while the cache holds a change not yet written back. Compare the two when memory looks stale.

### On the console, without the cable
Have the game show the data on its own screen and ask the operator for a photo of it. Draw it from the
vertical blank's callback, which keeps running when the main thread is stuck, straight into the frame buffers (no text or texture system
of the game), and keep a ring of one-byte ids written at each step of the failing path: the last ones name where it stopped. One
photo of such a readout found a hang that days of emulator comparison had not
([the Virtua Tennis entry of the evidence log](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/evidence.md)).

## Debugging the native port (decomp-based project A) *(equivalent)*
The port is an ordinary host program with symbols. Ask the running program; do not rebuild to ask.

For a port, the SDK code at 100% is required: nothing on the host runs the original SDK, so every SDK function without C is a gap, except the hardware ones below. The `SDK` rows of `tools/progress.py` show how many have C. Two rules go with it:

- **The SDK's C lives in `sdk/<library>/`, not in `src/`.** `src/` is the game's own code; a function inside a library block of `sdk.txt` (a `range` line) belongs in `sdk/naomi/`, `sdk/kamui/`, `sdk/shinobi/`, `sdk/sofdec/`, `sdk/runtime/` or `sdk/boot/`. The generator and `handcase.py` write it there; C left in `src/` refuses the commit, and `python3 tools/5-generated/sdk_place.py --fix` moves it (a mixed file is split by function; the cases follow). The console build compiles `src/` alone; a port builds from `src/` and `sdk/`. `sdk/` is committed and holds the decomp's C only: the SDK's own source stays in the git-ignored `sdk-source/`, and a function whose text is the source's refuses the commit.
- **Library code that drives hardware a host does not have is marked `hardware` in `sdk.txt`, and the port implements or stubs it.** One line per block of addresses, the end exclusive: `hardware <start> <end> <what>` (the GD-ROM drive and file system, the Maple bus driver, the memory card and its flash, the pad and peripherals, the real-time clock, the SH-4 timers, the store queues, the cable check, the boot configuration). Mark only functions that touch the hardware; never mark game code or the C runtime to hide a gap. Marking changes what the build does with a function that has no C: it is no longer run from the original code in the interpreter; it gets a stub that reports itself when called (the port prints each one once, with a count at exit). A function inside the range that does have C still uses that C. So for every hardware block, the port's runtime (`port/runtime/*.c`, the game's `game.c`) must stand in for the library from above, by replacing the higher-level functions the game calls (the file reads, the controller reads, the memory card calls) or by giving the function a host body of its own; a stub the running game reports is an implementation still to write. A function with no C that is not marked is run from the original code, and the build lists it: `no C and not hardware: <name> (<why>)`. That list is the work left: C for the function, or a `hardware` line if it drives hardware.

- **Use the host's tools first.** A debugger stops the game in a function by name and shows its arguments, its locals and
  the call stack; a watchpoint on a record names the function that writes the bad value at the moment it does. Checkers for
  uninitialised reads and out-of-bounds accesses flag lost arguments as they happen. One build answers many questions.
- **Do not bisect by rebuilding.** Swapping a group of functions and running again costs minutes and answers yes or no.
  Treat a second rebuild for the same question as the sign to stop and look inside the process instead.
- **The picture is the last symptom, not the instrument.** Before reading frames, have the port print the state the
  picture depends on (the game's mode, the camera's eye and target, the texture memory left, the configuration block) once
  a second. A "missing world" was, in turn, a hardware register the host left at 0, an argument order the SH-4 does not care
  about, and matrix register pairs loaded in the wrong order: three causes with one picture.
- **A run that ends is not a run that passed.** Read the log's last lines: a fault near the time limit looks like the time
  limit. Have the port print where it was (host stack by function name) whenever it stops.
- **Take ground truth from the emulator's memory, not from guesses.** The same words read in the emulator and in the port
  at the same screen (allocator counters, the graphics configuration block, a guard flag) settle in minutes which side is
  wrong. Read them when the two first differ, not after reasoning about why they might.
- **Both versions of a function are in the process**: its C, and the original's bytes for the interpreter. Running one
  named function from the original instead of its C tests a single suspect cleanly. Use it for a suspect a stop in the
  debugger gave you, not to search.
- **List what the game calls by address.** Have the port report each address it is called at that `functions.txt` does not
  list, once, with a count at exit: the list is short, and it names the unlisted functions and the jumps into the middle of
  one that the C makes.
- **Read a crash by name.** A fault report's host addresses (`rip=...`, `callers ...`) go through `tools/A-port/linux-x86-64/where.sh`,
  which gives the functions and source lines.
- **Run it unattended.** `--keys FRAME:BUTTON,...` presses buttons at given frames, and `--screenshot-every N FILE` saves the
  screen, so a path through the menus runs with no one at the keyboard.
- **A stopped picture is a wait.** The watchdog's "no frame for N s" means the game waits on something the runtime never
  gives; the game thread's position in the report says what.

What a port finds that `tools/sim/equiv.py` cannot see, because the SH-4 puts the values in the same places either way and the
host does not. Each goes back to the C of the decomp by its documented step; none is patched in the port:

| What differs | On the SH-4 | On the host |
|---|---|---|
| A caller declares the parameters in another order or shape than the definition, with a structure passed by value among them | every value lands in the same register or stack word | the order picks the register: the callee reads one argument where another was put |
| A caller's C leaves out an argument the original leaves in its register | the callee finds it there | lost, or there by luck |
| A function listed as two entries, its C calling into the middle of the other | the jump works by luck of the frame | the second part runs without the frame the first set up |
| A function that returns through a tail call, written `void` or `int` where the last function of the chain returns a float | the caller reads fr0 anyway | the caller reads a value the C never returned |
| A hardware register the game reads once at start-up to pick a code path (a revision, a cable type) | holds the console's value | reads 0 unless the port sets it, and the game takes the other path silently |

## Changing the game *(equivalent)*
The boot block is not free space. The entry stub copies the start of the executable elsewhere and
runs it there (seen on a game linked at `0x0C010000`: `0x0C010100-0x0C014000` to `0x0C004000`),
and the filler after the boot code, which looks unused and has no pointer into it, can be reused
once gameplay starts: code placed there can give a black screen. Space that has worked for new
code: an unused function the game's own code already calls.
