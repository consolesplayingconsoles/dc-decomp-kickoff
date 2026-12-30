# Step 7: code size reduction

Step 7 makes the proven C small enough to fit where the original code was, still proven.

## What to do

The work is the path of the repo's mode, below.

## Equivalence path

### How it works

**The goal.** The code compiled from the proven C has to fit the space the original game code had, so that the build from C
(step 8) leaves every other address of the executable where it was. The step ends when it fits, with a little spare.

**How size is counted.** [sizes.py](sizes.py) compiles every unit and takes a function's size as the distance from its symbol to
the next one in its compiled file, with a marker function after the last so the code ends where the code ends. It writes
`build/sizes.json` (name, original bytes, C bytes); `--report` gives the totals for game code and library and the functions
furthest over.

**Every change is proven.** Whatever a tool here rewrites, the new C replaces the old only when it compiles smaller and
`tools/sim/equiv.py` still calls the function Equivalent on its cases. Otherwise the old C stays.

**Four ways the C gets smaller:**

1. **Rewrite passes** (`shrink.py --passes`). Each pass rewrites the C a unit has now, without writing it again: a pass changes
   how the C is written, never an address or a type. They run in a fixed order, each on what the one before kept, unit by unit.
   There are about thirty: callees declared wider than their own definitions narrowed, with the leftover registers and frame words their calls passed dropped; frame slots stored back unchanged dropped; far field accesses as one-field structure members, frame slots held in locals, nearby globals reached off one base, a state chain of ifs on one variable as a switch, a result threaded up through nesting levels by `tA = (tB);` copies merged into one temporary, a pure builtin called repeatedly with the same variable computed once (`hoist`), the stack array based at its first used word (`rebase`), a stack array nothing reads dropped with its stores (`deadframe`); the sign sequence of a signed remainder by a power of two as `% 0x40` (`smod`) (`gen_equiv/rewrites.py`). [shrink.py](shrink.py)'s docstring lists them, with what most of them rewrite and a measured saving for some.
   Zombie Revenge, 80 random units: 28-38% less excess, 50% with `narrow`; on the medium units 25-41%; `rebase` ~4 bytes and `hoist` ~14 and `deadframe` ~17 per function they change.
   The generator ends every function it writes with fourteen of the passes (`rewrites.LAST_PASSES`: selfcopy, smod, imask, struct, globase, switch, copies, earlyret, deadframe, hoist, unused, pushstores, regorder, rebase; `narrow_unit` on each unit it writes). The other passes run only in `shrink.py --passes`, also on freshly generated C.
   No regeneration, so it is fast: it runs before the regenerating shrink.
2. **Writing a function again** (`shrink.py <name> ...`). The current generator writes the function from the original and the
   result is kept when it is strictly smaller. `--regen` keeps the new C at any size as long as it is proven, for after a
   generator fix.
3. **One rewrite on one function.** [hoist.py](hoist.py) and [textpass.py](textpass.py) change the C a function has now,
   without writing it again: a value the original loaded once held in a local; scalar locals declared `register`, frame slots
   as locals.
4. **By hand.** Some originals repeat one run of instructions many times (a loop unrolled by the compiler or by its author);
   C written as one loop comes out well under the original's size. [repeats.py](repeats.py) finds those functions, and the
   prompts below hand one over, check the result and install it. C written by hand carries `/* manual: <reason> */` above its
   definition, and `shrink.py`, `hoist.py` and the generator leave it alone. What only a person rewrites: an unrolled software-pipelined loop, flat register-level C, a join the structured form copied with renamed temporaries, switch cases differing only in constants.

**Where the next pass comes from.** [residue.py](residue.py) normalises every C line to its shape and prints the shapes the
functions furthest over have and the fitting ones lack. A shape that only the big ones share is a rewrite waiting to be written.

### What to do

- **Measure** with `make c`: `prelim` links the C at one address twice, plain and through the optimizer (`build/cbuild/opt.json`),
  and `fit` says how many bytes are over (the literal pools and constants count, as in the build). It needs `layout.txt` (step 8,
  first point).
- **Shrink**: `python3 tools/7-reduction/shrink.py <name> ...` writes each function again and keeps the new C only when it is
  strictly smaller (`tools/7-reduction/sizes.py` measures both the same way) and still proven on its cases. Smallest functions first: they
  are cheap and add up; stop when the target and a little spare are reached. `--regen` keeps the new C at any size when it is
  proven, for after a generator fix. `tools/7-reduction/hoist.py` holds a value the original loaded once in a local.
- **Rewrite passes first**: `python3 tools/7-reduction/shrink.py --passes` rewrites the current C of every unit with the
  strategies that change no address or type, and keeps each function that compiles smaller and is still proven. No regeneration, so it is fast: run it before the regenerating shrink.
  The passes one by one, what they saved, and what only a person rewrites: "How it works" above.
- **One pass at a time**, and never edit the generator, the checker or the simulator while one runs: a pass stamps what it keeps
  with their hashes, and every later re-proof fails.
- **Outliers** (one function the generator gets wrong) are fixed in the C by hand, proven, and reported as a skill unit test
  (`tests/`), not patched into the tools.
- **Manual only**: C written by hand carries `/* manual: <reason> */` right above its definition; shrink.py, hoist.py and the
  generator's recheck and rebuild leave it alone (`tools/common/consistency.py manual_names`).
- **Coverage bar for any rewrite**: a rewrite of a proven function (a shrink pass, a regeneration or C written by hand) is accepted only when `equiv.py` proves it on cases that cover at least 70-80% of the function's instructions (the `N of M instructions` of its line; aim far higher), and the instructions left uncovered are not a whole branch; below that the old C stays. `equiv.py` calls a function Equivalent whatever its coverage, and `shrink.py` does not enforce the bar. Power Stone 2: a hand version passed at 12% with two bugs in it (an inverted compare, a pool float read as -6.0 for -24.0) and was caught only at 98%; a function's old C had passed with 0 of 574 instructions run. Raise coverage with `tools/6-agentic/fuzzcases.py`, `casesearch.py` or hand-written case JSON.

### Equivalence tools

| tool | what it does |
|---|---|
| [hoist.py](hoist.py) | Hold a value the C recomputes again and again in a local, as the original held it in a register (`--loose`, `--apply`). |
| [shrink.py](shrink.py) | Write proven functions again with the current generator and keep the new C only when it is smaller and still proven; `--passes` rewrites the current C instead (over-wide callee declarations, self-copies, struct access, frame slots as locals, shared global bases, if-chains as switches, result copies merged, repeated builtins computed once, the stack array rebased, dead stack arrays dropped), unit by unit, with the same keep-if-smaller-and-proven rule. |
| [sizes.py](sizes.py) | Compiled size of every proven function's C against the original's size, literal pools and constants included. |
| [repeats.py](repeats.py) | The game functions whose original repeats one run of instructions many times: candidates for one loop written by hand (`PROMPT_handshrink.md`). |
| [residue.py](residue.py) | The C line shapes the bloated functions share and the fine ones lack: where the next rewrite pass comes from. Reads text only. |
| [textpass.py](textpass.py) | Apply one text pass (`register`, `frame`, `shift`) to the C a function has now, kept only when it compiles smaller and still passes. |

#### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_handshrink.md](PROMPT_handshrink.md) | A smaller C version of one function by hand, in a scratch proof folder, proven at the coverage bar and marked `/* manual: */`. |
| [PROMPT_install.md](PROMPT_install.md) | That hand version checked again, its callers checked, put into the repo and proven there, the result registers checked. |
| [PROMPT_pass.md](PROMPT_pass.md) | A rewrite pass counted on the game's own code, tried on about 40 units in a scratch copy, judged, then run. |

### Files it reads and writes

- Reads `src/`, the functions' cases in `tests/`, `functions.txt` (the original sizes), `sdk.txt` (which functions are library)
  and `layout.txt` (`repeats.py`: which functions the build compiles).
- Writes `build/sizes.json` (name, original bytes, C bytes), and `src/` and `tests/equivalent.txt` for each function whose
  smaller C is kept.

## Matching path

Nothing of its own at this step.
