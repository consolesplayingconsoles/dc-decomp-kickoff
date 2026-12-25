# Step 6: agentic decomp

Step 6 takes what the scripts leave: an agent works one function at a time, writing C and cases until each is checked Equivalent.

## What to do

The work is the path of the repo's mode, below.

## Equivalence path

### How it works

One function at a time: read the original, write C, write cases that reach its branches, check, and keep it when
`tools/sim/equiv.py` calls it Equivalent. The tools here are what that loop needs beyond the generator's.

- **Cases.** [handcase.py](handcase.py) proves a function on cases written by hand. [fuzzcases.py](fuzzcases.py) grows a
  function's cases by mutating the original's inputs toward new coverage. [casesearch.py](casesearch.py) makes cases for a
  function the random draw cannot cover.
- **Literal pools.** [poollist.py](poollist.py) says what a function's pool holds; [poolconst.py](poolconst.py) and
  [codeaddr.py](codeaddr.py) turn reads of the original's pools and addresses of its functions into constants and names, so
  the C does not depend on where the original code sits. [unpoke_code.py](unpoke_code.py) takes the code out of what a case
  may change.
- **Outliers.** [parts.py](parts.py) cuts a function too big for one reading along its dominator tree, has the generator read
  each part, and leaves the join to be written by hand.
- **Live data.** [gdbsnap.py](gdbsnap.py) takes RAM snapshots of regions of the running game and says what changed between
  two. [frametest.py](frametest.py) checks the C against the original on a full snapshot, registers and RAM, as
  `tools/9-runtime/flycast_gdb.py snap` writes it. [live.py](live.py) checks names against the running game.

### What to do

#### The C loop: Equivalent first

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

#### Before writing any C: the three checks (a minute each, scripted)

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

#### Writing the C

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

#### Writing the cases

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

#### Running many workers at once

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

#### Worker brief (fill in the batch letter, list file and repo path)

> You are one of several parallel workers writing Equivalent C for small functions of a Dreamcast decomp.
> Your list is `<file>` (address, size, name). Run commands from `<repo>`. Read `AGENTS.md`, `tools/6-agentic/README.md` and the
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

#### Live data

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

### Outliers

A function far larger than the rest is done in parts, never in one long run:

1. *Map it*: `python3 tools/6-agentic/parts.py map <name>` cuts it along its dominator tree (a block that dominates a region is entered only through its first instruction: a part), descending through chains with one big child until every part is at most 600 instructions (`--max`); long `jmp`s through a pool word to one place are the sections' shared exit. Read the map against the disassembly: repeated sections of the same shape are one routine written several times.
2. *Read each part*: `python3 tools/6-agentic/parts.py read <name>` lists every part as an entry of a scratch copy of the repo and has the generator read it as a small function (`state/parts/<name>/<part>.c`). What a part receives from the parts before it shows in its C: the parent's frame words as stack parameters, the callee-saved registers as temporaries read before they are set.
3. *Join by hand*: one function, one frame (the original's, as an array), the parts in order, the exits the compiler shared between parts written once. Calls trimmed to their callees' definitions.
4. *Prove the joined function* on drawn cases that reach every part, then directed cases (`--direct`) for what the drawn ones miss, at the coverage bar of step 7. The directed cases find the faults of the join.

Seen on Virtua Tennis cameraExec (14.6 KB, twelve camera modes, one part per case: 155 cases, 4,940 of 5,627 instructions) and on Jet Set Radio FUN_8c0d296c (13 KB, no calls, eleven `jmp`s to one exit: a 10-instruction head, then four sections of the same shape, parts of 100-580 instructions). `docs/evidence.md` has both.

### Equivalence tools

| tool | what it does |
|---|---|
| [codeaddr.py](codeaddr.py) | Addresses of the game's own functions written as numbers in the C become the functions' names; numbers inside a function are listed. Try it (`--apply`) when: The C hands one function to another as a number (a callback, a stored function pointer), which stays put when the code moves. Measure: Numbers rewritten to function names. |
| [gdbsnap.py](gdbsnap.py) | RAM snapshots of the running game over Flycast's GDB server (a build with `ENABLE_GDB_SERVER`), timelines, and what changed between two snapshots with the nearest global names (optional, stdlib). Try it when: A function depends on run-time state (a loop, a dispatcher, a struct). Measure: Struct fields or counters found. |
| [frametest.py](frametest.py) | The C against the original on a real RAM snapshot of the game (the display lists, memory, results): finds a missing stack word or a wrong argument the cases cannot. Try it when: The cases cannot show a missing stack word or a wrong argument; needs a full snapshot of the original, RAM and registers (`tools/9-runtime/flycast_gdb.py snap`). Measure: Functions whose C differs from the original on the real game state. |
| [live.py](live.py) | Check names against the running game (optional): read, watch and write it by address or name, screenshots, pad input. RetroArch with the Flycast core, driven over its network ports, nothing typed into the emulator's window (stdlib). |
| [handcase.py](handcase.py) | Prove a function on cases written by hand, with the C the generator writes. Try it when: The random draw of cases never finishes for a function (a loop over a list that finds a cycle, a wait for a flag). Measure: The function becomes Equivalent on your hand-made cases; the instructions they ran. |
| [fuzzcases.py](fuzzcases.py) | Grow a function's cases by coverage-guided mutation of the original's inputs (the original runs only). Try it when: A function's cases leave instructions unrun. Measure: Instructions run before and after: a new case is kept only when it runs one no kept case ran. |
| [poolconst.py](poolconst.py) | Turn the C's reads of the original code's literal pools into constants (or the function's name). Try it (`--apply`) when: The C reads constants from the original's literal pools by address, which a build from C breaks. Measure: Reads turned into constants. |
| [poollist.py](poollist.py) | What a function's literal pool holds, as functions, RAM addresses (named, or MISSING) and numbers: which of it still has no name. Try it when: Writing a function by hand, to see what its literal pool holds. Measure: Pool values, and the RAM addresses `symbols.txt` is missing. |
| [unpoke_code.py](unpoke_code.py) | Take the code out of what a test case may change (`layout.txt` `code`). Try it (`--apply`, `--drop-faulting`) when: Cases poke the original's own literal pool or code, or the original faults on a case. Measure: Case files fixed; faulting cases taken out. |
| [parts.py](parts.py) | An outlier function in parts: `map` cuts it along its dominator tree (`state/parts/<name>/parts.txt`), `read` has the generator read each part in a scratch copy (`<part>.c`, the material for the join by hand). With `map\|read <function>`: try it (`PROMPT_parts.md`) when: One function far larger than the rest, or a timeout of its own. Measure: Parts of at most 600 instructions, and each part's C. |
| [casesearch.py](casesearch.py) | Hand cases for a function the random draw cannot cover. |

#### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_parts.md](PROMPT_parts.md) | Write and prove an outlier function in parts: map, read, join by hand, prove. |
| [PROMPT_prove.md](PROMPT_prove.md) | Prove one function: read the original, check the C, raise its coverage with the tools above, explain a DIFFERS. |

### More

The pockets the work comes in, how the C is written and what live data is for: [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md#step-6-agentic-decomp).

## Matching path

Matching C, one source file at a time, is also written at this step: the matching path of [step 5](../5-generated/README.md#matching-path) and [matching-c.md](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/matching-c.md).
