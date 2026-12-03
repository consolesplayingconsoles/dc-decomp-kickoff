# Prompt: setting up the native port for this game (step 10)

Give this to an agent as it is. It is self-contained; the agent needs no other briefing.

---

Set up `port/` so that this game's proven C (`src/`, `sdk/<library>/`) builds into the native program and starts. The runtime in
`port/runtime/` is the skill's, the same for every game, except two files that are this game's: `game.h` (its addresses and the
file it runs) and `game.c` (host versions of its console-only library functions). Everything you decide lands in those two files,
or in removing `nlib.c`. The tools in `tools/10-port/` are not edited here: a thing they get wrong is reported, and fixed in the skill
with a test.

Read first: `port/README.md` (what each runtime file is, the commands), `tools/10-port/README.md`, and the "Debugging the native
port" section of `AGENTS.md`. Run from the repo root. The build and every run are the user's: ask before each, and say what it is for.

1. **game.h, the addresses.** `python3 tools/10-port/game_h.py --write`. It reads them from the code once steps 1-2 named the SDK
   (`_INITSCT`, `syHwInit`, `syIntInit`, `kmiInterruptHandlerSH`, the division helpers), and prints each with the instruction it
   came from. Check every one against `functions.txt` and the code (`python3 tools/sim/shdis.py <start> <end>`):
   - `GAME_START`: the start code, the function that calls `_INITSCT` (it fills the system stack area with `SEGA`, then calls
     `_INITSCT`, `_INITLIBH` and main). The entry may copy code first and jump through it, so the tool does not follow the entry; a
     start code `functions.txt` does not list is found by its `bsr` to `_INITSCT`, from where a literal points.
   - `GAME_INITLIBH`, `GAME_MAIN`: the start code's next two calls; `_INITLIBH` is often unnamed (a `jmp` to the library modules'
     entry table with r4 loaded from a word).
   - `GAME_INTEVT_COPY`: the word the exception code stores INTEVT (0xFF000028) to. The address may be built from immediates
     (`mov #-1`, `shll16`, `shll8`, `add #40`); the tool follows the registers.
   - `GAME_DEFAULT_HANDLER`: the value `syIntInit` stores into every slot of the interrupt table (at `stc vbr` + 0x200). Nothing
     calls it, so `functions.txt` may not list it (`missed.txt` does).
   A value it cannot find stays 0 and is named, with the `#error` left in: find it by hand, and say how. `GAME_NL_LIST_PTRS` is
   always by hand in a game on the NAOMI library (0 without it).
2. **game.h, the file it runs.** `GAME_BOOT` is the disc file the runner loads as the game's executable; the default is the disc's
   boot file, `1ST_READ.BIN`. The project decompiled one file of the disc: the repo's `1ST_READ.BIN`, which `setup.sh` extracted (its
   `BOOT` line) and checked. When that is not the disc's boot file, because the boot file only loads it (a menu or a loader that
   starts the game), name it: `python3 tools/10-port/game_h.py --write --boot <file>`. Check by bytes: the disc file you name equals
   the repo's `1ST_READ.BIN`.
3. **game.c.** The build links the library's C in `sdk/` weak, so a function in `game.c` wins over it: keep it. A function the
   game's own C in `src/` defines is defined twice and the link fails: remove that one from `game.c`, and list what you removed.
4. **nlib.c.** Only for a game built on the NAOMI library (an `nl` function in `functions.txt`); without it, remove the file. With it,
   its constants are those of the game the runtime was first brought up on: find each as the same library variable or table in
   this game, by matching the library functions that use it, and say which function showed each.
5. **The build** (the user's, or with their word): `port/README.md` has the command. Read its summary, not just its exit code:
   - files that failed to compile (`build/native/errors.txt`): each with its first error;
   - the stubbed console functions (`build/native/census.txt`): a function of the game's own code (not the library) stubbed means
     it has no C; say which, and why it has none (`python3 tools/5-generated/classify.py <name>`);
   - the names the game's C shares with the host's C library (the build's "host libc" lines): the game's own definition wins and is
     renamed `game_<name>`, so the game calls its own routine (its heap, its `memcpy`, its printf); `setjmp` and `longjmp` stay the
     host's. A name the game calls without C for it goes to the host's (the census's "host libc"). Check each against the rule: a
     name that should be the host's and is the game's, or the other way, is a tool fix, reported, not a setting.
6. **The disc's files** into the folder the program reads, once: `python3 tools/10-port/extract_disc.py "$GDI"`.
7. **A first run** (the user's, or with their word), in the container with `--init` and a time limit (`port/README.md`). A run that
   ends is not a run that passed: read the log's last lines. A fault prints host addresses; `tools/10-port/where.sh` (in the
   container) turns them into functions and source lines. Stop at the first fault and report it: the cause goes back to the step
   that made it (the C, a value here), not to a patch in the runtime.

Rules: write only `port/runtime/game.h` (through `game_h.py`, then by hand for what it could not find), `port/runtime/game.c`
(removals), and remove `port/runtime/nlib.c` when the game has no NAOMI library. No edit of the runtime's other files or of the
tools, no new script, no git.

Report: a table, one row per `game.h` value (value, where it came from: the tool's instruction or how you found it by hand), then
`GAME_BOOT` (the file, and that its bytes equal the repo's `1ST_READ.BIN`), the functions removed from `game.c`, `nlib.c` (removed,
or its constants with the functions that showed them). Under it: the build's failures, stubs and host libc names, the first run's
last lines, and what is not done. Short.
