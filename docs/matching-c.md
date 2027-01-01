# Getting a source file to match

Used in step 6 (Experience-driven agentic decomp), for matching C, and as the whole of step 5 in a project
with `MODE: matching` (`status.txt`). The `@unit` header and its options: [`tools/1-2-baseline/README.md`](../scripts/tools/1-2-baseline/README.md); code overlays: [`tools/overlay/README.md`](../scripts/tools/overlay/README.md).

What the C side of a Katana decomp needs (where it was learned: `evidence.md`). The repo's `AGENTS.md`
has the short version; this is the detail.

## The unit is the original source file, not the function

The Hitachi compiler shares one literal pool among several functions of a file (a function's
`mov.l @(disp,pc)` can load a word placed after a *later* function), and `bsr` only reaches
functions of the same file. So C replaces asm one whole file at a time, and only once every
function in it matches.

Finding a unit's extent from the asm:
- it starts right after the previous file's last literal pool and its padding;
- it ends after its own last pool (pools are `.DATA.L` runs after an `rts` and its delay slot);
- every pool word it loads lies inside it, and every `bsr` target too.

Both ends must be function boundaries in `functions.txt`. The analysis misses functions
(`missed_funcs.py`); a unit that swallows a leaf the split does not have comes out short by
that leaf's size. `units.py` now refuses such a unit.

## Compiler and flags

- These flags reproduce Katana game code:
  `-cpu=sh4 -endian=little -fpu=single -division=cpu -round=nearest -pic=0 -macsave=0
  -optimize=1 -size -string=const -section=p=P,c=C,d=D,b=B` (in `build.sh`).
- `-size`, `-speed` and `-optimize=1` alone gave the same code on what was tried; `-optimize=0` is
  very different (everything through the stack) and easy to recognise.
- **`-align16`**: library-style code pads every function *and*
  branch targets to 16 or 32 bytes with `nop`s. Seeing `nop` runs before function starts or
  before an isolated `rts` means `-align16` for that unit. Game code had none.
- **`-extra=a=<hex>`**: option bits that change the code with the C unchanged. A unit takes one only when the
  original's code shows it, never to lower a score:
  - `-extra=a=400` puts a `nop` after every register copy into `r0`. Seen in the asm as every `mov rm,r0` followed by a
    `nop`. A unit takes it when at least one of its functions shows the `nop` and none shows a plain copy; a span that
    has both is not one unit with one flag set.
  - `-extra=a=800` changes instruction scheduling, and in long functions where mid-function literal pools fall (code
    and pool aligned to 32 bytes).
  - `-extra=a=c00` is both bits. SHC keeps only the last `-extra=` it is given, so two bits are written as one value:
    `compiler_scan.py` joins a unit's bits with the build's this way.
  - `-noextra` in a unit's options leaves every `-extra=` out, the build's too; it is not passed to `shc`.
- **Compiler version**: SHC 5.1 Release 04 (SDK R1.42J), Release 08 (SDK R9, Nov 1999) and Release
  11 (SDK R10.1, May 2000) gave byte-identical output on everything compared. A difference that survives every rewording
  is still more likely the C than the compiler: check another version once, then keep rewording.
  SHC 5.0 is not the same: Release 27 (SDK R4) and Release 28 (R1.00J) allocate registers and
  schedule differently from every 5.1 build (Crazy Taxi's `extRand`: 5.0 puts a mask in `r3` like
  the original, 5.1 in `r2`, and 5.0 moves the `sts.l macl` save after the first load where the
  original has it before). A single-register difference that no wording moves can mean a release
  between those, which no SDK copy so far carries. 5.0 Release 10 (SDK 0.40) has no `-fpu` or
  `-round`, and 6.0 AD (R2.00J) gives no object with these flags.
- **Read from the code**: what a game's own code shows about its compiler is written as rules, one file each, in
  [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/tree/main/rules): the compiler family, the releases it can be, an option.
  `python3 tools/1-2-baseline/compiler_rules.py <rules folder>` prints each stretch of code where a rule decides and what it says
  there, one original source file at a time; with `--write` they go into `compiler_scan.txt` as hint lines. Nothing is compiled.

## How SHC decides the code (phases)

`shc` is a driver over five programs run in turn. A difference is fixed fastest by knowing which of them made it:

| phase | decides |
|---|---|
| `SHCPP` | the front end: parsing, constant folding, which literals and symbols a statement uses |
| `SHCMDL` | global register colouring, spill slots, common subexpressions and hoisting (`glbx`) |
| `SHCGEN` | the instructions for each expression tree, scratch registers |
| `SHCASM` | instruction scheduling |
| `SHCPEP` | peepholes, delay slots, cross-jumping, literal-pool placement |

- **`SHCMDL` colouring.** A variable that lives across calls gets a callee-saved register, `r8`..`r14` (`fr12`..`fr15`
  for floats). Each variable is a node weighted by its references (more inside loops). Nodes are sorted by priority (the
  weight less the integer mean weight of the nodes it interferes with) and coloured greedily from `r14` down. The sort is
  not stable; ties fall to creation order, a node being created at its first use. Two callee-saved registers swapped over
  a whole function are therefore a one-point weight difference or a tie, moved by the number of references, `j = j + 1`
  against `j++`, where an initialiser or a symbol's first use sits, or one extra copy (`T *q = p;`).
- **Spill slots.** Nodes left uncoloured get negative colours `-1`, `-2`, ..., which become the stack slots `@(0,r15)`,
  `@(4,r15)`, ..., handed out in the same priority order. A permuted frame is a colouring problem, moved by the same
  levers.
- **`glbx`** shares common subexpressions and hoists loop-invariant loads: an address read twice may be loaded once.
- **`SHCGEN`** matches each tree to a template and picks scratch registers from `r0`..`r7`, avoiding the ones it used
  last (its `avoid` state). One scratch register off is usually the shape of a condition (`!x` or `x == 0`, a nested
  `if` or `&&`), statement order, or `break` against `return`.
- **`SHCASM`** schedules from a ready queue. The same instructions in another order are a tie between ready
  instructions, moved by statement order and by how long a value lives.
- **`SHCPEP`** fills delay slots (an instruction or a `nop` in the slot depends on what precedes the branch), merges
  identical tails (cross-jumping: one shared epilogue) and places literal pools.

### Literal pools: constants vs. symbols

- SHC folds `constant + offset` into one pool word, but not `symbol + offset`: `*(int *)(ADDR + 0x20)` with a
  constant `ADDR` loads one word, `*(int *)((char *)&table + 0x20)` loads `_table` and adds. A pool word that holds an
  address inside an object needs a symbol at that exact address (`symbols.txt`), not the sum.
- `((T *)sym)[i]`, with the cast, gives the code of a constant array base; `sym[i]` does not.
- Constant and symbol nodes weigh differently in `SHCMDL` and are created at different points: turning literals into
  symbols can move registers. Convert one function at a time and compare each.
- `volatile` objects are never hoisted: the address is reloaded from the pool at every use. Use it where the behaviour
  needs it, not to steer.
- Pool order follows the order constants and symbols are first set up, before scheduling. The pool planner starts at
  the top of the file and carries its distance from one function to the next, so a pool-only difference (same code,
  another pool order or place) can come from an earlier function of the unit, or from one the split missed
  (`missed_funcs.py`).
- Every `#pragma inline_asm` body flushes the pending pool before it.

## Layout the compiler does not control

- **0xEE fill.** Gaps the compiler reserves (`.RES`, before a pool to align it) and the padding up
  to the next file were filled with `0xEE` by the original link. The SDK's `lnk` (6.0A) and
  `optlnksh` have no fill option, so `fill.py` writes them out explicitly.
- **Section alignment.** A C object declared `ALIGN=16` next to asm files declared `ALIGN=2` is
  not kept in input order by `lnk`: it is moved to the end of the program. `fill.py` therefore
  declares the section `ALIGN=2` and spells every `.ALIGN` out as `nop`s, computed from the unit's
  known start address (SH-4 instructions are all 2 bytes, so offsets are easy to count).
- **Constant data (`@data`).** Initialised local arrays, const tables and string literals go to the
  object's `C` section, which the original link put in the data area, each file's in file order,
  far from its code. A unit with any of them adds `@data <dstart>-<dend>` to its `@unit` line:
  `fill.py` splits the `C` section into its own piece laid out from `<dstart>` (alignment as zero
  bytes), `units.py` links that piece in place of the asm files in that range, and labels shared
  by the two pieces get unit-unique names. Its ends must be asm file boundaries: add them to `functions.txt` as `D <addr> 0 data_<addr>`
  (a data boundary: it splits the asm like an `F` line but is not counted as a function). The
  range is the unit's whole `C` section: find it from
  the code's literal pool (the addresses it loads) and the copy sizes; `fill.py` refuses data over
  `<dend>` and notes data short of it. Inside the range the order is source order, which also
  orders the unit's functions and statements. Writable initialised data (`D`) and zeroed data (`B`)
  are not supported yet: keep those variables in asm (`symbols.txt`).
- **The asm route.** `build.sh` compiles C to assembly (`-code=asm`), post-processes it and
  assembles it with `asmsh`, instead of taking `shc`'s object directly: that is what makes the
  fill and the alignment controllable.

## Comparing while iterating

A whole-file byte compare is misleading: the first function that is one instruction off shifts
everything after it. Compare per function, using the linker map for where each of your functions
landed, and ignore the displacement byte of `mov.l/mov.w @(disp,pc)` and of `bsr/bra` until the
layout before it matches (those only change because something moved). Fix functions in address
order: when an earlier one matches, later ones often follow.

The tools for it:

- `python3 tools/common/fcmp.py src/<file>.c [function ...] -v`: compiles the file with the build's flags and compares each function with the
  original instruction by instruction. `--score` prints the number the permuter uses.
- `python3 tools/5-generated/permute.py src/<file>.c <function>`: tries rewrites that keep the meaning, kept when the score gets no worse.
- `shc` flags live in one file, `tools/1-2-baseline/shc_flags.txt`; `build.sh` and `fcmp.py` read it.

### Symptom-first matching loop

1. **Read before the first compile**: the unit's whole asm with its pool values; the callers (which registers they
   pass, whether they read `r0`); the callees' prototypes and the types of the globals (widths change the code at the
   call: `exts`, `extu`); the matched units of the same original source file (same author, idioms and options).
2. **Read the first divergence** (`fcmp.py -v`) and name its kind instead of chasing the file's score: one early
   register change cascades through the rest, and later differences mean nothing until the earlier ones are gone.

   | first divergence | decided by | try |
   |---|---|---|
   | callee-saved `r8`..`r14` swapped over the function | `SHCMDL` colouring | reference counts, spellings, first uses (above) |
   | one scratch register in `r0`..`r7` | `SHCGEN` | the condition's shape, statement order |
   | the same code, another pool order or place | the pool planner | first uses, constant or symbol, the functions before |
   | the same instructions in another order | `SHCASM` | statement order, how long values live |
   | a delay slot filled against a `nop` | `SHCPEP` | what comes just before the branch |
   | `add #-n,r15` or the stack slots differ | `SHCMDL` spill colours | as for a register swap |
   | a `nop` after every `mov rm,r0`, or after none | a flag, not the C | `-extra=a=400` |
   | an extra or missing `exts`/`extu` | the types | field width and signedness, the callee's prototype |

   A pc-relative load into another register is a register difference, even if its displacement changed too; the same
   register with another displacement is a pool difference. A `nop` is a delay-slot difference only after a delayed
   branch.
3. **Change one thing per compile** and write down what it showed, so a refuted idea is not tried again.
4. **Stalled at a small score on a rigid register tie**: stop rewording at random. `permute.py` and other blind mutation
   loops clear easy residue but do not settle such a tie. Find the phase that decides it (the table), cut a large unit
   down to the function and its declarations (check that it still gives the same registers), look at that decision or
   trace it (`shcdbg`, below), then write the plain C spelling that produces it.
5. **Zero-code steering.** SHC builds a statement's trees, references and pool uses before it deletes unreachable code,
   so a dead statement can move a weight, a shared subexpression or the pool order and still compile to nothing:
   `if (0U) p->f = v;`, `(void)&x;`, `(void)0;`. Some are what a stripped debug macro left in the original. Each one gets
   a comment saying it is there for the bytes, so a port can take it out.
6. **`#pragma inline_asm`** only for what SHC cannot emit from C: the SH-4 FPU bank and matrix instructions (`frchg`,
   `fschg`, `ftrv`, `fipr`, a paired `fmov` on `dr`/`xd`) that work on the matrix in the back bank (`xmtrx`). Keep
   each helper small, at least one such instruction and the rest of the unit in C; it flushes the literal pool; and it
   needs a portable C twin for a port.

## Idioms that changed register allocation

| the original had | written as |
|---|---|
| the call's result tested in `r0` and kept in `r5` | `if ((e = alloc(size)) != 0)` (not `e = alloc(size); if (e)`) |
| `cmp/eq r2,r14` vs `cmp/eq r14,r2` | the operand order of `==` (`e == list.next` vs `list.next == e`) |
| a value tested right after being copied, not re-read | `if ((e->prev = before->prev) == 0)` |
| the entry `mov #8,r5; cmp/hs r5,r4` with the argument kept in `r4` | a `while` loop instead of `for`, with the list head loaded before it |
| a flag test that jumps to a padded `rts` | `if (flag == 0) return;` before the work, not `if (flag) { ... }` |
| a bit field set from a call's result | `f.bit = g() ? 1 : 0;` (not `g() != 0`) |
| a store through a computed address (`mov.w off,r2; add rP,r2; mov.l rX,@r2`), not `@(r0,rP)` | a whole-word bit field, `unsigned int f : 32;` |
| flag tests with no `extu.b` | one-bit fields in a struct, not `flags & mask` on a byte |
| a global read at constant offsets (the pool holds `symbol+offset`) | the global as a struct and its members, not array indexing |
| a different block order and different stack slots | the if/else order: it decides both (the order locals are declared in changed nothing) |
| a temporary kept in a register where you got a spill | declare it in the block that uses it, not at function scope |
| a different register holding a shared constant | `unsigned` on the field or variable that uses it |

What did *not* move anything: `-speed` vs `-size`, signed vs unsigned parameters, `register`,
explicit casts on null pointers.

## The SDK's own source

The Shinobi (system, GD-ROM, controllers, sound) and Kamui (3D) libraries exist as source
(where they have been seen: `sdk-releases.md`). Once a game's SDK functions are named by signature, their C is
already written: the SDK part of the game can be matched from that source with the game's compiler
flags, and it shows the structs and conventions the game code around it uses. Versions differ
between the source drop and a given game's libraries (compare the banners), so expect to adjust.

## Compiler runtime routines

The code calls a few routines from the compiler's own library (`sh4nlfzn.lib`): `__modls` (signed
modulo), `__bfslu` (bit-field store), `__quick_evn_mvn` / `__quick_odd_mvn` (block copies), and
others. They are hand-written assembly, typed as data in the library's link map; the kick-off's
`sdk_sigs.sh` hashes them too (code-section data symbols). In `functions.txt` they carry one
underscore less (`_modls`): `split_asm.py` exports `_<name>`, so the label is the compiler's own
name and a C unit calling them links without `symbols.txt` entries.

## Further reading and external tools

Optional community references; nothing here needs them.

- [shc-decomp-guide](https://github.com/FrescoFlacko/shc-decomp-guide): a playbook for matching SHC 5.x code and a catalogue
  of source shapes indexed by the first divergence they fix.
- [shcdbg](https://github.com/FrescoFlacko/shcdbg): runs SHC 5.1 under an instrumented `wibo` on Linux and prints the state
  behind a decision (colouring nodes and weights, scratch picks, hoisting, scheduling, delay slots, pool placement).
- [Kodachi](https://github.com/reshaped/kodachi): a Dreamcast decompilation toolkit that carves a `1ST_READ.BIN` into
  function starts and reference maps, and builds the Hitachi SHC compilers of the Dreamcast releases from source, on macOS
  and Linux.
