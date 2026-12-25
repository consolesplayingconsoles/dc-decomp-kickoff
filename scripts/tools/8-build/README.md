# Step 8: build from C

Step 8 builds the executable from the C, checks the image and makes a disc to play.

## What to do

The work is the path of the repo's mode, below.

### Tools for both paths

| tool | what it does |
|---|---|
| [disc.py](disc.py) | `make disc`: the game built the way status.txt's MODE says (equivalent: `make c`; matching: `build.sh` and the overlays), in a copy of the disc. |
| [disc_patch.py](disc_patch.py) | Build a playable disc image: a copy of the original GDI with some files replaced. |

## Equivalence path

### How it works

**What is built.** The game code region is the compiled C; everything else in the executable is the original: the boot code,
the entry, the libraries, the data. The image keeps the original size, and outside the game code only the words that point at
game functions change, each to its function's new address. `layout.txt` ([`tools/common/layout.py`](../common/layout.py)) says
where the game's own code is (`game`), what spare room the file has before it (`fill`) and what stays at its address inside it
(`keep`). A `game` line that spans the whole executable rebuilds the libraries at the C's size for nothing: Virtua Tennis lost about 45 KB of its budget that way (SDK +27 KB, NAOMI and runtime +19 KB by function sizes) and spent a day shrinking code that should not have been in the build.

**The build** (`make c`) runs, in order, [retcheck.py](retcheck.py), [`pointers.py`](../1-2-baseline/pointers.py),
[`symbolize.py`](../1-2-baseline/symbolize.py), [`movecheck.py`](../1-2-baseline/movecheck.py) and [mbuild.py](mbuild.py), and
writes `build/mbuild/game.bin` with its map. mbuild.py builds on the movable split, where every address is a name: copies of the
C (each function only in the file that proves it), every number in them that is an address of the image turned into a symbol,
the copies compiled, the split's pieces in their order with each C file's object in place of the pieces it covers, two
links, then its check: no undefined name, no branch out of reach, the image and its BSS below `fixed`. `src/` is never changed.

**The build in place** ([cbuild.py](cbuild.py), run step by step) keeps everything outside the game code at its address and
fits the compiled C into the room the original code had. Its steps:

1. `prep`: a copy of each C file with each function only in the file that proves it, and an assembly piece for what has no C.
2. `compile`: the copies compiled and the pieces assembled, with compiled objects kept by content ([buildcache.py](buildcache.py)).
3. `prelim`: the game block linked alone, to measure every object.
4. `unity`: generated files merged into units, so they share literal pools and reach each other with short calls.
5. `layout`: the objects placed in the fill block and the old game code.
6. `link`: the whole executable linked at its base, `build/cbuild/game.bin`.
7. `fit`: layout and link repeated, reading from the linked map whether every part lies in its place ([fit.py](fit.py)); when
   it fits, [audit.py](audit.py) looks for a number in the C, a copied word or a table piece that still points into the old game
   code.

With `OPTIMIZE` set the link goes through Hitachi's inter-module optimizer, and `prelim` measures what that saves.

**Checks and helpers.** [retcheck.py](retcheck.py) runs first in `make c` and in the pre-commit hook: each function returns in
the register the original returns in. [protocheck.py](protocheck.py) lists calls that pass fewer arguments than the callee
takes; it is run by hand, and `tools/common/consistency.py` uses its scans. [relocasm.py](relocasm.py) writes the pieces that
have no C so that they can move, [relocptr.py](relocptr.py) makes the pointers in the pieces that stay follow the functions
that moved, and [codeconsts.py](codeconsts.py) puts the constants the C read from the original's code by address into the C.

**More room.** When the C does not fit, `layout.txt`'s `shift <bytes> <end>` ([shift.py](shift.py)) moves everything from the
kept block up, and every reference into the moved range follows. The movable build takes code of any size, since nothing in it is tied to an address.

**The disc.** `make disc GDI="..."` ([disc.py](disc.py), [disc_patch.py](disc_patch.py)) writes a copy of the original disc with
the built executable in place, sector by sector with the error correction recomputed, so it runs on emulators and on hardware.

### What to do

- **Layout**: write `layout.txt` in the repo (`tools/common/layout.py`): `game` (the game's own code, required), `fill` (spare room in
  the file before it), `code` (what the cases may not write to), `spare` (unused RAM, test builds only). Read it off the RAM map:
  the boot code, the entry, the libraries, the data and the SDK stay where they are. **`game` is the game's own code only**: the
  library ranges of `sdk.txt` (SDK, NAOMI, the C runtime) and the data blocks stay outside it, as the original bytes, and are not
  compiled from the C by default. The SDK's C, where there is some, lives in `sdk/<library>/`: the console build compiles `src/` alone, a port builds from both. Building the SDK from C as well is possible, but it is not the default and needs work on the user's side. The libraries are Sega's: a build takes them as the original bytes, or links them from
  the user's own SDK (bring your own SDK), never from C of ours. A library or data block in the middle of the game code is a `keep`
  region (it stays at its address; the words in it that point at moved game code are followed); a block at the end is where
  `game` ends. Before any shrinking, put the layout beside the one of a game that fits (Crazy Taxi: `game` 342 KB of game code,
  `fill` 49 KB, libraries outside) and account for every difference.
- **Build**: `make c` builds `build/mbuild/game.bin` from the C, on the movable split: `tools/8-build/retcheck.py`, `tools/1-2-baseline/pointers.py`, `tools/1-2-baseline/symbolize.py`, `tools/1-2-baseline/movecheck.py`, then `tools/8-build/mbuild.py`.
  `tools/8-build/cbuild.py` is the build in place, run by hand step by step. What each build does: "How it works" above. `asm-functions.txt` (one name a line) makes
  the build take those functions from the original asm although their C is proven: a test aid, empty in a real build. The image must have the original size; outside the game
  code only the pointer words to game functions may differ, each pointing at its function's new address. `make disc GDI="..."`
  writes a copy of the disc with it.
- **Checks before the build**: `make c` first runs `tools/8-build/retcheck.py`: every function's C must return in the register the
  original returns in (`sts fpul,r0` / `mov ...,r0` is r0, a write to `fr0` is fr0); a mismatch stops the build. The pre-commit hook
  runs it too. `cbuild.py` refuses a C call into the middle of another C function, naming the address and the C line.
- **Before the first build** (each one failed a build from C once; `docs/evidence.md` has the cases):
  1. Missed functions: step 2's `missed_funcs.py` has run (`missed.txt`) and its findings are in `functions.txt`; a repo
     that passed step 2 before the tool existed runs it now. Code it misses is built as a data table, its pools break.
     Functions listed this late go back through the steps after 2 like any other: step 5 draws them, the rest is step 6.
  2. Dropped arguments: "Dropped arguments" below.
  3. Undefined names: the build stops on them (`mbuild.py`'s check; `cbuild.py` too). The linker alone sends every such call to address 0.
  4. Stale references: `cbuild.py fit` runs `tools/8-build/audit.py` after the link that fits and stops when a C number, a
     copied word or a table piece still points into the old game code, or a table piece holds code. In the movable build those
     addresses are symbols, so they follow the code.

#### The libraries stay out of the build

The libraries are not game code, so they are not built from C: before the first build, `keep` in `layout.txt` must cover the
NAOMI library and C runtime (`nl*`, sprites, textures, the `nl_objasm_*` renderer) as well as the Katana libraries. Their functions then
stay as the original bytes at their address, whatever C exists for them. The block starts at the library's first function
(`nlInitCommonTexture`, 0xA0 before `nlFreeCommonTextureAll`, or earlier: every function the library reaches by `bsrf` or `braf` at a fixed distance must be inside the block, or the call lands elsewhere once the code moves) and runs on to the end of the C runtime. Left in
`game`, the library's hand-written assembly passes state in registers and the T flag, so C for part of it breaks what the rest relies on,
and `tools/sim/equiv.py`, which compares results, memory and calls, cannot see it.

#### Dropped arguments

A pass-through trampoline (a few bytes that jump on to another function, r4-r7
untouched) whose C predates the generator's count of pass-through arguments is `(void)` in C, and
`tools/sim/equiv.py` compares its callers on that, so a call that drops the arguments still passes and the
callee reads leftovers on the console. Before the first build, list the trampolines whose C takes fewer
integer arguments than `state/arity_scan.json` gives for the original, regenerate them and their callers
(`python3 tools/5-generated/gen_equiv --regen <name> ...`), and fix by hand (`/* manual: */`) a caller
that still passes fewer than the original sets before its `jsr` (delay slot included). An entry `"pass-through"` in the scan is
a trampoline that jumps through a table (its target is read from memory): its arity is unknown, not zero, so list those too, regenerate their callers, and
check each caller against the registers the original sets before the call.

### Equivalence tools

| tool | what it does |
|---|---|
| [cbuild.py](cbuild.py) | A build of the game from the proven C: the game code region is the compiled C, everything else is the original. |
| [relocasm.py](relocasm.py) | Assembly pieces that can move, for functions with no C: real instructions, labels for branches, symbols for the functions they call. |
| [protocheck.py](protocheck.py) | Calls in the C that pass fewer stack words or argument registers than the callee takes, also with no declaration, one inside the function, a `(...)` that the definition does not have, or through a cast (an empty `()` is left alone), and values loaded right before a call and passed nowhere; `--lost` keeps the ones where the original sets the register before the call, which `consistency.py` lists as `short call` and `--fix` hands back to the generator; `consistency.py` prints the rest as `short, listed`, some of them harmless; a callee with no C in `src/` (library code kept as the original) is checked on the registers its original reads at its entry. |
| [relocptr.py](relocptr.py) | Pointers to game functions, in the pieces that stay where they are, follow the functions. |
| [codeconsts.py](codeconsts.py) | C that reads a constant from the original's code by its address (a literal pool the build overwrites): lists them, `--write` puts the values in. |
| [retcheck.py](retcheck.py) | Each function's result register, from the original's code before its `rts`, against its C declaration; `make c` and the pre-commit hook run it, and a mismatch refuses. |
| [audit.py](audit.py) | After a build from C: every reference into the game code must follow the code that moved. |
| [buildcache.py](buildcache.py) | A content-addressed cache of compiled objects for `cbuild.py`. |
| [fit.py](fit.py) | Whether a build from C fits, read from its linked map: every part inside its place, the room a part has by the optimizer's ratio; used by `cbuild.py`. |
| [mbuild.py](mbuild.py) | The game built from the proven C on the movable split: every address a name, one link. |
| [shift.py](shift.py) | The shifted layout: room for code compiled bigger than the original. |

#### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_triage.md](PROMPT_triage.md) | A build from C that stopped: its own message read, the cause found, the step that fixes it named; nothing changed. |

### Files it reads and writes

- Reads `layout.txt`, `src/`, the split's pieces, `asm-functions.txt` (functions taken from the original although their C is
  proven: a test aid, empty in a real build).
- Writes `build/mbuild/` (`make c`: `game.bin`, its map, its log) and `build/cbuild/` (the build in place: the copies, the objects, `game.bin` and its map, `opt.json`).

## Matching path

Nothing of its own at this step.
