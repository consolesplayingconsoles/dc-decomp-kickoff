# Step 8: build from C

Step 8 builds the executable from the C, checks the image and makes a disc to play.

## Tools

### Scripts

| tool | what it does |
|---|---|
| [cbuild.py](cbuild.py) | A build of the game from the proven C: the game code region is the compiled C, everything else is the original. |
| [disc.py](disc.py) | `make disc`: the game built the way status.txt's MODE says (equivalent: `make c`; matching: `build.sh` and the overlays), in a copy of the disc. |
| [disc_patch.py](disc_patch.py) | Build a playable disc image: a copy of the original GDI with some files replaced. |
| [relocasm.py](relocasm.py) | Assembly pieces that can move: real instructions, labels for branches, symbols for the functions they call. |
| [protocheck.py](protocheck.py) | Calls in the C that pass fewer arguments than the callee takes, and values loaded for a call and passed nowhere. |
| [relocptr.py](relocptr.py) | Pointers to game functions, in the pieces that stay where they are, follow the functions. |
| [codeconsts.py](codeconsts.py) | C that reads a constant from the original's code by its address (a literal pool the build overwrites): lists them, `--write` puts the values in. |
| [asmcallers.py](asmcallers.py) | Original code that reads a register a C function was called and left (r1-r7, r0 after a `void`, ...), which equiv.py does not compare: calls by a pool constant and through a table of functions; exit 1 when it lists any. |
| [retcheck.py](retcheck.py) | Each function's result register, from the original's code before its `rts`, against its C declaration; `make c` and the pre-commit hook run it. |
| [audit.py](audit.py) | After a build from C: every reference into the game code must follow the code that moved. |
| [buildcache.py](buildcache.py) | A content-addressed cache of compiled objects for `cbuild.py`. |
| [fit.py](fit.py) | Whether a build from C fits, read from its link; used by `cbuild.py`. |
| [mbuild.py](mbuild.py) | The game built from the proven C on the movable split: every address a name, one link. |
| [shift.py](shift.py) | The shifted layout: room for code compiled bigger than the original. |

### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_triage.md](PROMPT_triage.md) | A build from C that stopped: its own message read, the cause found, the step that fixes it named; nothing changed. |

## How the step works

**What is built.** The game code region is the compiled C; everything else in the executable is the original: the boot code,
the entry, the libraries, the data. The image keeps the original size, and outside the game code only the words that point at
game functions change, each to its function's new address. `layout.txt` ([`tools/common/layout.py`](../common/layout.py)) says
where the game's own code is (`game`), what spare room the file has before it (`fill`) and what stays at its address inside it
(`keep`).

**The build** (`make c`) runs, in order, [retcheck.py](retcheck.py), [`pointers.py`](../1-2-baseline/pointers.py),
[`symbolize.py`](../1-2-baseline/symbolize.py), [`movecheck.py`](../1-2-baseline/movecheck.py) and [mbuild.py](mbuild.py), and
writes `build/mbuild/game.bin` with its map. mbuild.py builds on the movable split, where every address is a name: copies of the
C (each function only in the file that proves it), every number in them that is an address of the image turned into a symbol,
the copies compiled, the split's pieces in their order with each C file's object in place of the pieces it covers, then the
links. `src/` is never changed.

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

## Files it reads and writes

- Reads `layout.txt`, `src/`, the split's pieces, `asm-functions.txt` (functions taken from the original although their C is
  proven: a test aid, empty in a real build).
- Writes `build/mbuild/` (`make c`: `game.bin`, its map, its log) and `build/cbuild/` (the build in place: the copies, the objects, `game.bin` and its map, `opt.json`).
