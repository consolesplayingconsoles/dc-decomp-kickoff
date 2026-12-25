# The simulator and its checker

The SH-4 simulator, the behaviour check built on it (a C function against the original, case by case), and the
disassembler both read. Every step that proves C uses them.

## Tools

| tool | what it does |
|---|---|
| [sh4sim.py](sh4sim.py) | A small SH-4 interpreter for behaviour checks: run one function from a known state and record what it does. |
| [equiv.py](equiv.py) | Behaviour check: does a C file's code do what the original does? |
| [shdis.py](shdis.py) | SH-4 disassembly of part of the executable, FPU included, with pool values and names (stdlib). |
| [sh4fpu.py](sh4fpu.py) | The hardware's own results for fipr, ftrv, fsrra and fsca (a bit-exact model of the SH-4's approximating datapath), used by sh4sim. |

## How the check works

`python3 tools/sim/equiv.py src/<file>.c [function ...]` compiles the file with the SDK's compiler and runs each of its
functions twice per test case in the SH-4 simulator (`tools/sim/sh4sim.py`): the original bytes, then the compiled C. A
function whose cases all agree is Equivalent. `-q` prints only what is not Equivalent.

The two runs must agree on:

- **The calls out, in order**: by target and by the arguments the callee takes, read from the prototype the C file declares
  for it. Registers a call leaves over are not arguments. An argument register the original set again after an earlier call
  and the C did not shows as `UNSET`. A buffer of the frame handed to a call is compared by the words stored in it.
- **Memory**: the final value at each address either run wrote. The order of plain stores is the compiler's business.
- **Accesses outside RAM** (hardware registers, the store queues): one by one, in order.
- **The cache operations** (`ocbi`, `ocbp`, `ocbwb`): by their 32-byte lines, in order.
- **The return register**, by the prototype (where int and float are mixed up, the original's; a `void` whose value another
  file uses fails).
- **The registers a function hands back as they came** (r8 to r15): C that changes one fails.
- **The final SR**, without its M, Q, S and T flags (a condition flag left over is not behaviour). A case may set the starting
  SR with `"sr"`, so a function that saves and restores the interrupt mask is checked with several masks.

Two things are the compiler's and are not held against the C:

- **Where the frame is.** A pointer into the simulator's stack is "the stack": a local's address is the compiler's frame
  layout.
- **Its own helpers.** `_divls`, `_quick_odd_mvn` and anything named `_...` in `functions.txt` run for real in both versions,
  so a division the original does by helper and the C inlines agree, and a struct copy is compared by what it wrote.

It also reports, without failing the function: under a function whose cases did not run all of it, the original's addresses
no case ran (`not run: ...`, also kept in `docs/equivalent.md`); and a float literal one bit off a constant of the original,
matching none.

## More

How good a pass is (instruction coverage, the two tiers) and how the cases are drawn: [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md).
