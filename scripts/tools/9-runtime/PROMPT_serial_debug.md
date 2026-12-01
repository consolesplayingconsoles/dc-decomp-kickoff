# Prompt: the serial debugger for this game (step 9)

Give this to an agent as it is. It is self-contained; the agent needs no other briefing.

---

Complete `tools/9-runtime/dbg_patch.py` for this game, so that `SERIAL_DEBUG=1` in `.env` puts the serial debug payload into the
executable the build from C writes, and `tools/9-runtime/serial_debug.py` can read the running game's RAM over the console's serial
port. `dbg_patch.py` is the skill's template: its two values under `GAME` (`BASE`, `POLLED`) are empty and the build refuses until
they are filled. Everything else (`serial_debug.py`, `serial_payload/`) is the same for every game and is not changed here.

Read first: `tools/9-runtime/README.md` (the serial debugger section) and the docstring of `dbg_patch.py`. Run from the repo root.
Nothing here runs on the console and no build is yours to run: the user builds and plugs the cable.

1. **The executable's start.** The first 12 bytes of the executable (`build/mbuild/game.bin` after a build, else `1ST_READ.BIN`) must be
   six nops, bytes `09 00` six times: the patch writes its jump over them. If they are not, stop and report what the first
   instructions are. Do not choose another place: a jump over real code needs the code it covers moved, and that is the user's call.
2. **BASE: 8 KB of RAM nothing in the game uses** (`0x2000` bytes, written as an uncached address, `0xAC......`). Find, with the numbers
   in front of you:
   - the executable's range: `BASE` file to the end of its bss (`_bss` and its size in `build/mbuild/game.map`, `layout.txt`);
   - the stack: where the entry code sets `r15` (the first instructions of the executable) and how far down the game uses it;
   - the heap: the range the game gives its allocator at start-up (`docs/memory-map.md` names the SDK's allocator);
   - the system area (`8C000000` to `8C007FFF`) and the disc's boot data (loaded at `8C008000`).
   Choose a range outside all of them, normally the gap below the executable that the stack does not reach. Then
   `python3 -I tools/9-runtime/dbg_patch.py --room`: it lists every word of the executable that holds an address inside the range.
   Explain each one (a table that happens to hold the number, or a real pointer into it); a real one means another range.
   Say plainly that an address the game computes could still reach the range, and that only the console shows it.
3. **POLLED: two functions of `build/mbuild/game.map`**, the first one every drawing loop reaches, the second one the vertical blank's
   chain reaches, so a game that stopped drawing can still be looked into. Katana games usually have `kmRender` and
   `sdSysVsyncServer`. For each: it is in the map; the code enters it at its first instruction (look at its callers: a `jsr` or `bsr`
   to it, not a jump into its middle); its first instruction is not a delay slot; say whether it is compiled C (`ENT`) or the
   moved original (`DAT`). If a name is missing, pick the nearest function that does the same and say why. If the game has no vertical
   blank function you can name, write `'0'` for the second: no second point.
4. **Fill the `GAME` block of `tools/9-runtime/dbg_patch.py`**: one comment on each value says how it was found (map line, address,
   function names). Change nothing else in that file.
5. **The build calls it.** The end of `tools/8-build/mbuild.py` must have, after the executable and the map are written:
   `import dbg_patch` and `if dbg_patch.wanted(): print(dbg_patch.apply(OUT + '/game.bin', OUT + '/game.map'))`. If it does not, add
   those lines and say that a tools update replaces `mbuild.py` and takes them with it.
6. **`.env.sample`** has the `SERIAL_DEBUG` line (see the skill's `template/env.sample`); add it if the repo's file lacks it.
7. **Check what can be checked without the console:** `python3 -I tools/9-runtime/dbg_patch.py` compiles the payload with your values
   (a compile: run it only when no build of the user's is running). It must print the payload's size.

Rules: write only the `GAME` block of `dbg_patch.py`, the two lines of `mbuild.py` and the line of `.env.sample`. No other script, no new
tool, no build, no console, no git. `serial_payload/` and `serial_debug.py` are not edited here: a thing they cannot do is added in the
skill, with a test.

Report: a table, one row each for `BASE` (range, what lies next to it, the `--room` result), `POLLED` (both names, addresses, `ENT` or
`DAT`, how each entry was checked) and the `mbuild.py` lines (present or added). Under it, in one or two lines, what is not proven (the
console has not run this payload for this game), and what the user does next: `SERIAL_DEBUG=1` in `.env`, build, plug the cable, then
`python3 tools/9-runtime/serial_debug.py hello` before switching the console on. Short.
