# Step 7: code size reduction

Step 7 makes the proven C small enough to fit where the original code was, still proven.

## Tools

### Scripts

| tool | what it does |
|---|---|
| [hoist.py](hoist.py) | Hold a value the C recomputes again and again in a local, as the original held it in a register. |
| [shrink.py](shrink.py) | Write proven functions again with the current generator and keep the new C only when it is smaller and still proven; `--passes` rewrites the current C instead (over-wide callee declarations, self-copies, struct access, frame slots as locals, shared global bases, if-chains as switches, result copies merged, repeated builtins computed once, the stack array rebased, dead stack arrays dropped), unit by unit, with the same keep-if-smaller-and-proven rule. |
| [sizes.py](sizes.py) | Compiled size of every proven function's C against the original's size. |
| [permute.py](permute.py) | Try rewrites of one function that keep its meaning, kept when `fcmp.py --score` gets no worse. |
| [repeats.py](repeats.py) | The game functions whose original repeats one run of instructions many times: candidates for one loop written by hand (`PROMPT_handshrink.md`). |
| [residue.py](residue.py) | The C line shapes the bloated functions share and the fine ones lack: where the next rewrite pass comes from. Reads text only. |
| [textpass.py](textpass.py) | Apply one text pass (`register`, `frame`, `shift`) to the C a function has now, kept only when it compiles smaller and still passes. |

### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_handshrink.md](PROMPT_handshrink.md) | A smaller C version of one function by hand, in a scratch proof folder, proven at the coverage bar and marked `/* manual: */`. |
| [PROMPT_install.md](PROMPT_install.md) | That hand version checked again, its callers checked, put into the repo and proven there, the result registers checked. |
| [PROMPT_pass.md](PROMPT_pass.md) | A rewrite pass counted on the game's own code, tried on about 40 units in a scratch copy, judged, then run. |

## How the step works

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
   There are about thirty: callee declarations narrowed to their definitions, frame slots held in locals, far field accesses as
   structure members, nearby globals reached off one base, a chain of ifs on one variable as a switch, repeated expressions
   computed once. [shrink.py](shrink.py)'s docstring lists them, with what most of them rewrite and a measured saving for some.
   The generator ends every function it writes with fourteen of them (`rewrites.LAST_PASSES`) and narrows the callee
   declarations when it writes a file; the rest run only here.
2. **Writing a function again** (`shrink.py <name> ...`). The current generator writes the function from the original and the
   result is kept when it is strictly smaller. `--regen` keeps the new C at any size as long as it is proven, for after a
   generator fix.
3. **One rewrite on one function.** [hoist.py](hoist.py) and [textpass.py](textpass.py) change the C a function has now,
   without writing it again: a value the original loaded once held in a local; scalar locals declared `register`, frame slots
   as locals.
4. **By hand.** Some originals repeat one run of instructions many times (a loop unrolled by the compiler or by its author);
   C written as one loop comes out well under the original's size. [repeats.py](repeats.py) finds those functions, and the
   prompts above hand one over, check the result and install it. C written by hand carries `/* manual: <reason> */` above its
   definition, and `shrink.py`, `hoist.py` and the generator leave it alone.

**Where the next pass comes from.** [residue.py](residue.py) normalises every C line to its shape and prints the shapes the
functions furthest over have and the fitting ones lack. A shape that only the big ones share is a rewrite waiting to be written.

[permute.py](permute.py) belongs to matching C: it scores a rewrite by how close the compiled instructions are to the game's,
not by size.

## Files it reads and writes

- Reads `src/`, the functions' cases in `tests/`, `functions.txt` (the original sizes), `sdk.txt` (which functions are library)
  and `layout.txt` (`repeats.py`: which functions the build compiles).
- Writes `build/sizes.json` (name, original bytes, C bytes), and `src/` and `tests/equivalent.txt` for each function whose
  smaller C is kept.
