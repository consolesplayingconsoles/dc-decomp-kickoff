# Equivalent C at scale (the pipeline)

How to turn a game's functions into Equivalent C quickly and reliably. The method comes from three places: the decomps in
the README's [worked examples](../README.md#worked-examples), each of which refined it; [several versions of the SDK](sdk-releases.md),
worked through on their own; and a simulator trained on a real Dreamcast over the
[coder's cable](../scripts/dev/README.md#the-coders-cable).

It has four parts. The first holds for every step: what Equivalent means, what the check compares and how far a pass can be
trusted. The other three are what belongs to step 4 (boosts), step 5 (script-generated decomp) and step 6 (agentic decomp).

This doc explains. What an agent does is written elsewhere: the rules of a game repo in
[`template/AGENTS.md`](../template/AGENTS.md) (the game repo's `AGENTS.md`), the procedure of each step in
[`SKILL.md`](../SKILL.md).

The last of these, the agentic decomp, and the code size reduction after it (step 7) get consistently smaller as the tools
grow and more games are decompiled: recent games ended with around 3% of diverged C. It could be less: the author runs this on a 2017 MacBook, where timeouts are a common cause.
Each game is easier than the last, and the agentic phase itself is cheaper: the experience of the earlier games guides it, so
their mistakes are not repeated. The record is in [`evidence.md`](evidence.md), with a file per game in
[`evidence/`](evidence/).

## All steps: what Equivalent means

### The check (tools/sim/equiv.py)

`python3 tools/sim/equiv.py src/<file>.c [function ...]` compiles the file with the SDK's compiler and runs each of its
functions twice per test case in the SH-4 simulator: the original bytes, then the compiled C. A function whose cases all agree
is Equivalent. The two runs must agree on everything a caller or the hardware can see: the calls out and their arguments, in
order; what memory holds at the end; every access outside RAM and every cache operation, in order; the result; the registers
handed back as they came; the final SR. Where the compiler put the frame and how it used its own helpers is not held against
the C. Each of these, exactly: [`tools/sim/README.md`](../scripts/tools/sim/README.md#how-the-check-works).

### How good "Equivalent" is: instruction coverage and the two tiers

Equivalent means the C agreed with the original on the cases, so it is only as strong as the cases. `equiv.py` prints, for
each function, how many of the original's instructions the cases ran ("212 of 220 instructions": the listed bytes without
literal pools and without the padding after the last return). An instruction no case ran is a branch nobody checked.

- **The quality figure is the total test coverage**: instructions the cases ran, summed over every Equivalent function,
  divided by their instructions (`tools/progress.py` prints it and the badge states it). Each function's own figure stays in
  `docs/equivalent.md`.
- **Nothing to compare.** A function that returns nothing, in which no case showed a write, a call or a device access, passes
  with "0 of N" and counts as done with no coverage when it has nothing to show: a delay loop, every instruction run. When
  calls or stores of the function were never run (the cases stopped at a guard before them), any C would have passed, so the
  check fails with "nothing compared" and names those instructions, until a case runs them. Stores to the function's own frame
  through r15 are not counted.
- **Two tiers.** Script-generated C (step 5) and hand-written C (step 6) are reported apart. Generated C is the lower tier:
  its C is plain and its cases are the tool's.

### Reads of memory the original does not read

The simulator gives 0 for every byte of RAM a case did not set, so C that reads the wrong struct offset, or a global the
original never touches, agrees with the original whenever that memory is 0. A console holds leftovers there, an emulator
usually zeros. `python3 tools/5-generated/overreads.py src/<file>.c` reruns every case on both sides with unused RAM filled
with junk (each byte a function of its address; the stack stays 0) and lists the functions that now differ. It is a report:
Equivalent keeps its meaning and nothing is recorded. It also says how many cases read unset memory at all; where that is near
zero (Crazy Taxi's hand-written files: 3 of about 600), a clean result says the cases already set what the function reads, not
that the C is right. A case where the original itself stops on junk is skipped.

### The SDK's code

A game carries Sega's libraries beside its own code, and the two are treated apart. Where the library code stands in each part
of a decomp:

- **In the build** (step 8) the libraries stay the original bytes. C for them is optional: the game builds, runs and is
  repaired without it.
- **In the progress figures** a library function leaves the count once it is proven to be the SDK's own: either the SDK source
  the user supplied compiles to the same bytes (`tools/1-2-baseline/sdk_source.py`, step 2), or the bytes are in the SDK's
  compiled libraries as they are, apart from what the linker fills in (`tools/1-2-baseline/sdk_identical.py`, step 2). Both
  are byte proofs, not behaviour checks. A library function with neither proof is counted like
  the game's own code, and needs Equivalent C for the decomp to reach 100%. So the SDK material the user brings decides how
  much library C the decomp has to write.
- **For a native port** (decomp-based project A) every SDK function needs C, because a host has no SDK to link: all but the
  hardware drivers (`sdk.txt`'s `hardware` lines), which the port's runtime replaces.

Before writing C for a library function, see what is already known about it: the sibling project [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide).

`tools/progress.py` shows the three in its `SDK` rows: with C, object code only, not done.

### Where a function stands

Every function that is not done is in one of these states, each named for the first step it has not passed
(`tools/5-generated/remaining.py --table`, the same rows as the README's Progress block):

| State | Meaning |
|---|---|
| Not written C | the reader has not produced C for it yet |
| Written C with errors | the reader could not write C (the reason is listed) |
| Not drawn | no test cases yet |
| Drawn with errors | the draw found no case the original finishes on, or timed out |
| Checked with errors | the C differs from the original on the cases, or does not compile |
| Done | the check passed |

Functions the compiler has no C for (control registers the SDK headers have no intrinsic for, registers other than r4-r7 read
as inputs, double precision in a range of `compiler_scan.txt` that carries no `-fpu=double` or `-fpu=mixed`) are counted apart as "No C form" and leave the denominator.

## Step 4: boosts

### Carrying the C to another game

`scripts/tools/4-boosts/port_equiv.py <source repo> <destination repo>` finds the source's Equivalent functions in the
destination by masked code, maps globals and callees from the aligned pools, ports the C and the cases
and lets the destination's own `equiv.py` decide. Between two NAOMI games it moved 39 library functions
(CT to VT) and 46 (VT to CT) with no hand work; what does not match is a different library version.
Once the shared library has gone from the richer decomp to the other, porting back finds little, and its renames can break
the destination's callers (see `evidence.md`).

## Step 5: script-generated decomp

`python3 tools/5-generated/gen_equiv [max size]` writes C and test cases for the functions that need no thinking and keeps
only the ones `equiv.py` calls Equivalent. It writes `src/gen_<letter>.c` and `tests/gen_<letter>/`.

### What the generator writes (gen_cfg.py builds the graph, gen_core.py writes the C)

Straight-line code, constant and argument stores, getters, forward `if`/`else`/early returns, loops, calls to named functions,
single-precision floats. A jump table is written as a `switch`, an indirect call as a call through a cast of the address, a
call's arguments past the fourth as arguments.

The code is followed by execution, not top to bottom, so literal pools in the middle of a function are never read. Each
conditional branch becomes an `if` / `else` between its two arms and their nearest common successor (the immediate
post-dominator); an arm that returns, breaks or continues is written as `if (c) { ...; return; }` with the rest after it. A
register the arms leave different becomes a variable assigned in each arm. A backward branch makes a loop (natural loop of
the graph): a register that is read in the next pass and changed by the loop becomes a C variable updated where the
instruction runs (the others stay expressions), and the loop is written as `while`, `do { } while` or `for (;;)` with `break`
/ `continue`. The registers that need a variable are found by a trial pass with markers on the candidates.

A function is read in up to three ways, each tried when the one before cannot write it:

1. **The stack as symbolic values.** The plain reading, above.
2. **The whole frame as a C array**, when the stack is the obstacle: narrow accesses, a local changed in a loop, the address
   of a local, a slot read before it is written. `stackparams.py --fix` then gives the stack words such a function reads from
   its caller a parameter each.
3. **Flat**, when the control flow has no `if` / `while` form: a label per block, every register a variable, `goto` between
   blocks. This takes a loop with several exits that do not lead on to one another, arms that meet at different joins, a loop
   entered from a jump table.

A function none of the three writes is listed with its reason.

Prototypes are read from the registers set before the call (ints and floats). The C is plain (temps `t0`, hex stores): read a
generated function before building on it.

### The cases (the draw)

The cases of a function are development and holdout cases, drawn in three stages. Calls are answered with varied results.

1. **Random candidates.** The original runs in the simulator on each; only those it finishes on are kept (in a loop function
   small values).
2. **Growth, guided by the original's own coverage.** Take the case that reaches the most code, change one memory word,
   register or call result to a value the code compares against, and keep the new case if it runs a new instruction.
3. **Directed cases.** They flip a branch only one side of which any case reached, found from where each value came from (an
   argument, a loaded word, a call result), with rescue chains for wait loops.

Raising the coverage afterwards: `--direct NAME ...` aims the directed cases at the named functions and `--retest` draws again
for functions already generated. A function whose C fails on the new cases was wrong on a branch the old ones never reached:
it is listed with the first difference, and its old cases stay. What they still leave is raised by hand: a function under its
target gets cases written for the branches that no case ran (step 6).

### A run

Drawing the cases is the slow part: the original runs in the simulator for every candidate case. A run goes once over every
function up to its size limit that has no C yet. The functions it cannot do are not retried: retry rounds found nothing (see
`evidence.md`). How long it takes depends on the machine, so this doc gives no figures: the first run on a game is a short try
run that measures them (`SKILL.md`, step 5). How runs are started, named, resumed and written again, and what each leaves in
`state/`: [`tools/5-generated/README.md`](../scripts/tools/5-generated/README.md#how-it-works).

## Step 6: agentic decomp

What the agent works on once the script-generated decomp has run dry.

### The pockets

What is left after the script-generated decomp (step 5) is a handful of pockets; split them by what blocks each and use the tool that fits:

| Pocket | What it is | How to take it |
|---|---|---|
| Library | SDK functions with no C yet | the SDK's own source where you have it (`sdk_source.py`: byte-identical = verified); hand C and the generator elsewhere |
| Game code | the game's own functions | generator, then hand-written C with cases; decomp names first |
| Compiler runtime, libm, tables | runtime routines and data counted as functions | name and size them correctly; a data table listed as a function is a `D` line, not work |

**Order.** Take the functions that unlock the most others first: many callers, a family of similar siblings, or a neighbour whose size or arguments they settle. Smallest-first is only the tiebreak.

Every pocket ends with the same bar: the cases run the original's instructions (instruction coverage and the two tiers, above).

### How the C is written

What the generator leaves is written by agents, one function at a time: three scripted checks before any C (the size is
right, it can be C, every name it uses exists), the C, the cases, the check. Many functions at once is several workers, each
with its own file and its own cases, taking turns on the shared files through one lock.

The first pilot of this was 100 SDK library functions written by five parallel workers: 91 Equivalent on the first full run,
20 minutes in all. A second pilot did 100 more functions in a second game.

The instructions are in [`template/AGENTS.md`](../template/AGENTS.md), which becomes the game repo's `AGENTS.md`: the three
checks, writing the C, writing the cases, running many workers and the brief each one gets.

### Live data

Static reading runs dry where a function depends on run-time state: what a loop sees, which branch a dispatcher takes, how a
struct fills in. RAM is dynamic, so one dump is a single frozen moment; a timeline of snapshots shows which bytes change
together. `tools/6-agentic/gdbsnap.py` takes them from a running game, and a snapshot is also an `equiv.py` case. How an agent
uses it, and what it asks the user for, is in [`template/AGENTS.md`](../template/AGENTS.md).
