# Step 5: script-generated decomp

Step 5 writes C by script: the SDK's own library source where it reproduces the bytes, then generated C checked against the original in the simulator, then more cases for what the first ones missed. In a matching project it is matching C, one original source file at a time.

Do "What to do", then the path of the repo's mode (`grep '^MODE:' status.txt`; no `MODE:` line means `equivalent`), then end the step:
`python3 tools/progress.py`, and in an equivalent project the instruction coverage `equiv.py` reports.

## What to do

For both modes, before the path.

- **Library functions:** check [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide) first (step 2).
- **Library sources (optional).** Ask the user for the Shinobi or Kamui library source dump (a path, or "no"). With it:
  `python3 tools/5-generated/sdk_source.py <source folder>...` in the repo. It
  compiles them with the SDK's own shc and keeps every function whose bytes they reproduce: the exact C goes to
  `sdk-source/` (git-ignored), the names to `sdk-verified.txt`, and `progress.py` counts them in. Tell the user
  what it wrote, and that `sdk-source/` is the SDK's own code: adding it to the repo is their choice.
  Report its `suspect` lines as such. Count `@NAMED@` and `@NAMED_SDK@` after it.

### Tools for both paths

| tool | what it does |
|---|---|
| [sdk_source.py](sdk_source.py) | Compiles the library sources the user supplied with the SDK's shc; the functions whose bytes they reproduce go to `sdk-source/` (exact C, git-ignored) and `sdk-verified.txt` (names, counted by `progress.py`); the source files that reproduce whole are written as C units a build can take (`sdk-source/units/`). |
| [srcmap.py](srcmap.py) | The original source files of the executable, from the code alone: runs of functions tied by shared literal pools, `bsr` and branches (cells), written to `state/srcmap.tsv`. |
| [../overlay/README.md](../overlay/README.md) | Games with code overlays: `overlays.tsv`, `overlays/<name>/`, `build.sh --overlay`, `build_overlays.sh`, `in.sh`, carrying a unit to every copy. |

## Equivalence path

For a repo with `MODE: equivalent`. What the check compares: [`tools/sim/README.md`](../sim/README.md).

### How it works

**The generator.** `python3 tools/5-generated/gen_equiv [max size]` writes C and test cases and keeps only the functions
`tools/sim/equiv.py` calls Equivalent, in `src/gen_<letter>.c` and `tests/gen_<letter>/`. How it reads a function (three
readings, each tried when the one before cannot write it) and how it draws the cases (random, grown by coverage, directed):
[the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md#step-5-script-generated-decomp).

**A run** goes once over every function up to the size limit (`[max size]`, 200 bytes when none is given) that has no C yet,
prints a progress line every 25 functions and a `drawn` line per function, and checks and writes the passing functions batch
by batch as it goes. [status.py](status.py) says what is running and [watch.py](watch.py) follows it. `--direct NAME ...` aims new cases at the
branches the named functions' cases never flip; `--retest` draws again for functions already generated.

**Writing functions again.** `python3 tools/5-generated/gen_equiv --regen <name> ...` writes functions again whose generated C exists, after a generator
fix: the old C, cases and `tests/equivalent.txt` line are taken out (kept in `state/regen/`), the run picks the functions as
having no C, and whatever the run does not prove gets its old C back, also when the run is stopped. Hand-written C and C
marked `manual` are skipped.

**After the run.** [diverge.py](diverge.py) says why one function's generated C differs; [overreads.py](overreads.py) reruns
the cases with junk in unused RAM; [audit_equivalent.py](audit_equivalent.py) and [rawcalls.py](rawcalls.py) check what the
run recorded.

### What to do

1. **The first run is a try run.** The run is long on a big game and the machine stays busy: run it detached and keep working, and do not
   start a whole-game run while other work needs the machine. The first time, tell the user: "we'll do a short try run to be able to
   estimate bigger runs better", and run it on the smallest functions only (a small max size), detached. Then report what it measured
   (seconds per function, how many passed) and offer options based on that data. Each option says its gain and its wait as ranges, not
   exact numbers (for example "5 to 10% more of the functions", "1 to 2 hours"; the real values come from the try run on the user's
   machine): a range is enough to plan, and it says the machine stays busy meanwhile, so the user can plan around it. Run the chosen
   option detached. Later runs reuse the measured seconds per function. People accept waiting when the work is done for them and they
   know in advance how long it takes.
2. **Generated C.** `python3 tools/5-generated/gen_equiv` writes Equivalent C for the functions that need no thinking, checked against the original in the SH-4 simulator.
   Report it apart from hand-written C. A function that passes is done; there is no coverage pass mark, and the total test coverage is the quality figure.
   A draw has a time limit (`max(60, size/8)` s times `GEN_TIME_FACTOR`). It is CPU time, not load: a small function with big call answers
   can need minutes. The first pass keeps the short limit, so one function that really hangs cannot hold a run; the run ends by printing the
   second pass for the functions that timed out, and only those: `GEN_TIME_FACTOR=8 python3 tools/5-generated/gen_equiv --jobs 1 <size> <names>`,
   smallest first, alone on the machine (`tools/5-generated/gen_equiv/secondpass.py`, `tests/test_gen_secondpass.py`).
3. **Unlisted routines, after every generation or regeneration.** The agent runs `python3 tools/common/boundaries.py --discover`
   and `python3 tools/5-generated/rawcalls.py`, and deals with what they list before going on (a routine the C reaches and
   `functions.txt` does not list stops the build from C much later).
4. **Polish.** `python3 tools/5-generated/gen_equiv --direct` / `--retest` widen the cases, guided by how much of the original they run, and list functions whose C fails on them.

Through all of it:

- **Do not lose work.** `state/kept` and `gen_equiv --recheck` keep and re-check what failed; `tools/common/consistency.py --fix` after overlapping runs; run in byte batches (`GEN_BATCH`); `tools/5-generated/remaining.py --table` shows where every function stands.
- **The SDK's C in its own folder.** `src/` is the game's own code. A function inside a library block of `sdk.txt` is the SDK's: its C belongs in `sdk/<library>/` (`sdk/shinobi/`, `sdk/kamui/`, `sdk/naomi/`, `sdk/sofdec/`, `sdk/runtime/`, `sdk/boot/`), committed, the C a port builds the libraries from. The generator and `handcase.py` write it there themselves, making the folder as they make `src/`. C a hand or an older run left in `src/` refuses the commit (the pre-commit hook runs `sdk_place.py --check`); `python3 tools/5-generated/sdk_place.py --fix` moves each file (or splits a file that mixes libraries, its cases following each function). `sdk/` is the decomp's C, never the SDK's own source: that stays in the git-ignored `sdk-source/`, and a function whose text is the source's refuses the commit (`sdk_place.py --leaks`).

### Equivalence tools

| tool | what it does |
|---|---|
| [gen_equiv/](gen_equiv) | Writes Equivalent C for the functions that need no thinking, and checks each against the original (script-generated: report it apart from hand C). `--regen <name> ...` writes generated functions again after a generator fix, keeping the old C unless the new is proven; `--retest` draws the cases again, guided by the original's instruction coverage, and lists functions whose C fails on them; `--draw src/<file>.c` draws coverage-guided cases for C you wrote by hand (arguments from the prototype, memory behind pointers, answers for calls). |
| [classify.py](classify.py) | Which functions can have Equivalent C written for them (tools/sim/equiv.py), and which not (`ldtlb`: blocked; a control register SHC has no intrinsic for, or a register convention of its own: no C form). |
| [remaining.py](remaining.py) | Every function that is not done yet, by its current state and the cause it shares with others (`--table`). |
| [diverge.py](diverge.py) | Why the generated C of one function differs from the original: the first mismatching call and where each argument came from. |
| [overreads.py](overreads.py) | Which Equivalent C reads memory the original does not: reruns the cases with junk in unused RAM, on the original and on the C, and reports the functions that now differ (a report; it records nothing). |
| [audit_equivalent.py](audit_equivalent.py) | Every function tests/equivalent.txt calls Equivalent must have C behind it (or be SDK-verified); `--fix` removes the rest (the pre-commit hook runs it). |
| [rawcalls.py](rawcalls.py) | C that calls original code by a raw address no function in `functions.txt` starts at: it passes `equiv.py` but a build from C has nothing to call. A new one fails; `tests/rawcalls_allowed.txt` is a ratchet list that only shrinks; `--update` drops the fixed, `--allow` rewrites the list, `--list` shows every one. |
| [unpoke_code.py](unpoke_code.py) | Take the code out of what a test case may change: every function `functions.txt` lists, with its pool, and `layout.txt`'s `code` region when there is one. Every tool that draws a case's memory strips it through here. Try it (`--apply`, `--drop-faulting`) when: Cases poke the original's own literal pool or code, or the original faults on a case. Measure: Case files fixed; faulting cases taken out. |
| [sdk_place.py](sdk_place.py) | The SDK's C in its library's folder: `sdk/<library>/`, out of the game's `src/`; prints the plan, `--fix` moves a one-library file whole and splits a mixed one by function, their cases following each function; the generator and `handcase.py` write there through `where()`; `--check` and `--leaks` (the pre-commit hook) fail on SDK C in `src/` and on the SDK's own source in the repo's C. |
| [status.py](status.py) | What is running in this repo right now, and where to follow it. |
| [watch.py](watch.py) | One line of progress with an estimate per running generator run, every few minutes, and a result line when all are done. |
| [../sim/sh4sim.py](../sim/sh4sim.py) | An SH-4 interpreter (integer, single-precision FPU, delay slots) that runs one function from a case (registers, memory, a RAM dump, mocked call returns) and records its calls, writes and result (stdlib). |
| [../sim/equiv.py](../sim/equiv.py) | Compiles a C file and checks each function against the original on its test cases (`tests/<file>/<function>.json`); the Equivalent tier, written to `tests/equivalent.txt`; each result also says how many of the original's instructions the cases ran (coverage). |
| [../4-boosts/port_equiv.py](../4-boosts/port_equiv.py) | Carries Equivalent C for shared library code from a sibling decomp into this one (masked-code match, pool-word mapping, ported cases), every function re-checked by this repo's `equiv.py`. |
| [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md) | Equivalent C at scale, explained: what the check compares, coverage, what the generator writes, how the cases are drawn. |

### Files it reads and writes

- `state/results.jsonl` (`tools/common/ledger.py`) records every outcome; a case set is archived before it is replaced.
- `state/kept/<function>.json` keeps the C, the cases and the first difference of everything that reached the check and did
  not pass. `gen_equiv --recheck [--rebuild]` checks it again in seconds after a fix to the checker or the C writer, with no
  new draw; cases are reused only while the draw is the version that made them.
- Named runs (`--run NAME --jobs N`) have their own log and report and take turns on `state/.gen.lock` for the shared steps.
  Results are checked and written in **byte batches** (`GEN_BATCH`, default 8000 bytes of original code), biggest functions
  first, so one slow function never holds the rest back and an interrupted run loses only the draws in flight. The log has one
  line per function with its bytes and seconds. `GEN_TIME_FACTOR` gives a slow machine more time. A draw that times out is usually CPU time, not load: the run prints at
  its end a second pass for exactly those functions (`GEN_TIME_FACTOR=8`, one job, smallest first); a function the original
  never finishes on is not in it.
- `tools/common/consistency.py [--fix]` reports and repairs C defined twice, cases without C, C without a recorded pass: what
  overlapping runs leave behind.

## Matching path

For a repo with `MODE: matching`: this step is the rest of the decomp. An equivalent project follows it too for each file it writes
to match (step 6 there). How matching C is written: [getting a source file to match](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/matching-c.md); the `@unit` header and its options: [`tools/1-2-baseline/README.md`](../1-2-baseline/README.md).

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

Notes:

- Options starting with `+` in an `@unit` header go to `fill.py` or `build.sh` (the original's literal-pool layout: `+pool32`, `+pool00`,
  `+tail0900`, `+poolafter=`, `+synth16`; another `shc` flag set: `+<x>flags`; another `shc` release: `@shc <release>`, found in `DC_SDK_ROOT` or under `SDK_PATH` (`get_compilers.py <folder> <decomp>` fetches the ones a decomp names);
  `@ddata`/`@bdata` pieces; a unit in a folder of `src/`), the others to `shc`. A unit that asks for none gets the default layout. What each is
  for: [`tools/1-2-baseline/README.md`](../1-2-baseline/README.md). `python3 tools/common/fcmp.py src/<file>.c [function ...] -v` compares a file function by
  function; `python3 tools/5-generated/permute.py src/<file>.c <function>` tries rewrites that keep the meaning.
- Code overlays (a game with `overlays.tsv`): `bash build.sh --overlay <name>`, `bash build_overlays.sh`; [`tools/overlay/README.md`](../overlay/README.md).
- Library-style code padded with `nop`s to 16 or 32 bytes between functions and before branch
  targets was built with `-align16`: put it in the `@unit` header.
- Gaps the compiler reserves (`.RES`) were filled with `0xEE` by the original link; padding before
  the next unit too. `fill.py` does both.
- Register choice follows how the C is written: `if ((x = f()) != 0)` versus `x = f(); if (x)`,
  `a == b` versus `b == a` (operand order of `cmp/eq`), an early `return` versus an `if` block, a
  value re-read from memory versus the one just stored (`if ((e->prev = p->prev) == 0)`).
- A difference that no rewording moves is worth checking against another compiler version before
  more rewording; if two versions give the same bytes, it is the C.
- Read the first divergence, name it and change one thing per compile; which SHC phase decides each kind of difference,
  literal pools (constants against symbols) and the `-extra=a=` options: [getting a source file to match](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/matching-c.md#symptom-first-matching-loop).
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

### Matching tools

| tool | what it does |
|---|---|
| [../1-2-baseline/units.py](../1-2-baseline/units.py) | The link order with C units in place of the asm files they replace; refuses a unit whose ends are not function boundaries in `functions.txt`. |
| [../1-2-baseline/fill.py](../1-2-baseline/fill.py) | Shc's asm output laid out exactly like the game. |
| [../common/fcmp.py](../common/fcmp.py) | Compare a C unit with the game function by function, instruction by instruction (`--score` for the permuter). |
| [permute.py](permute.py) | Try rewrites of one function that keep its meaning, kept when `fcmp.py --score` gets no worse: it scores a rewrite by how close the compiled instructions are to the game's. |
