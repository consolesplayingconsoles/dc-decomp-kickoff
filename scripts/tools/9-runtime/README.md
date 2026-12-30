# Step 9: runtime repairs

Step 9 runs the built disc on an emulator or the console and traces each stop to its function and its step, until the game is stable.

## What to do

`status.txt` records how far the game gets on each target, and the repo has two badges. `badges/progress.svg` shows the metrics: covered functions and covered bytes large, test coverage and the matching percentage small. `badges/status.svg` shows the statuses, a line for each (BUILDS FROM C, BOOTS TO MENU, PLAYABLE, STABLE) and a column for each target: Flycast, Dreamcast, then every port. A column shows once its BUILDS FROM C is ticked.

In `status.txt` a status has two marks, Flycast then Dreamcast: `[x] [x] BUILDS FROM C`, `[x] [?] BOOTS TO MENU`. A port has one line, with its folder in `port/` and a mark for each status in the same order: `PORT linux-x86-64 [x] [x] [ ] [?]`. The file keeps at least one `PORT` line, ticked or not. `[x]` reached, `[ ]` tested and not reached, `[?]` not tested yet. Each needs the ones before it on the same target, and progress.py stops on a tick after an untick. A `status.txt` with three marks a line (Flycast, Dreamcast, Native) and no `PORT` line has them on the progress badge.

The work is the path of the repo's mode, below.

## Equivalence path

### How it works

The tracing goes from cheap to costly: reading, then the emulator's debugger, then the console's serial port. The two debuggers:

### Flycast (flycast_gdb.py)

[flycast_gdb.py](flycast_gdb.py) watches the game run in the [Flycast](https://github.com/flyinghead/flycast) emulator through Flycast's GDB server. It can wait for the game, sample it, read and write its memory and show what ran before a reset. Its docstring lists
every command. Use it for a stop that shows in the emulator; for one that only the console shows, use the serial debugger below.

#### Which Flycast

A Flycast release has no GDB server: [flycast_gdb.py](flycast_gdb.py) needs one built with it (`-DENABLE_GDB_SERVER=ON`).

- **Flycast built with the GDB server.** Everything in this section is about it unless it says otherwise.
- **The fork** at [github.com/consolesplayingconsoles/flycast-debug](https://github.com/consolesplayingconsoles/flycast-debug), which adds two things upstream does not have:
  - a jump to address 0 from main RAM stops there, with registers and call stack, before the boot ROM runs;
  - `monitor limit <address> <value>` (hex) stops once, as soon as the word at the address is over the value; `monitor limit` clears
    it. The script's `limit` command uses it.

#### What the debugger offers

The script covers part of what the GDB server does: [core/debug/gdb_server.cpp](https://github.com/flyinghead/flycast/blob/master/core/debug/gdb_server.cpp), has the rest.

- It keeps a call stack (`monitor stack`; `trail ... --stack` keeps it with every state): take callers from it, not from stack words.
- With the debugger on it runs its interpreter. Single step and range step run only the CPU, with no timers, interrupts or graphics:
  they cannot run the game to a fault.
- A reset clears the registers and the call stack: read them before it.

### Serial debugger (serial_debug.py, dbg_patch_template.py, serial_payload/)

For a bug that shows on the console and not in the emulator: the build can carry a small payload that answers over the console's serial
port, so the stuck game's RAM and registers can be read from a computer while it runs.

#### How it works

[serial_payload/](serial_payload) is SH-4 code that the patcher appends to the build's executable. The executable's first
12 bytes (six nops) become a jump to it. At boot it copies itself to 8 KB of RAM the game does not use, sets up the console's serial port
and the SH-4's user break controller, and gives control back to the game. The break controller stops on the first instruction of two of the
game's functions, one every drawing loop reaches and one the vertical blank reaches; there the payload answers whatever the computer has
asked since the last time, with the registers of the code it interrupted, and the game goes on. [serial_debug.py](serial_debug.py) is the
computer's side, the same for every game.

#### What it needs

- The coder's cable and a USB-serial board on the computer.
- The decomp's build: `build/mbuild/game.bin` and `build/mbuild/game.map` give the names `where` and `regs` print.

#### How it is used

The payload goes into the executable when `.env` has `SERIAL_DEBUG=1` ([.env.sample](../../.env.sample) documents it; `0` or no
line builds without it); the executable keeps its name. [dbg_patch_template.py](dbg_patch_template.py) is a template and is never edited in a
repo. The game's copy, `gen_dbg_patch.py`, is the template with its two values filled (where in RAM the payload sits and which two
functions it is polled from): [PROMPT_serial_debug.md](PROMPT_serial_debug.md) writes it once per game, and after the skill's tools are copied
in `python3 tools/9-runtime/dbg_patch_template.py --gen` rewrites everything but its values from the new template. Files named `gen_*` are
the game's: the skill ships none. Until the copy exists `SERIAL_DEBUG=1` stops the build and says what is empty.

With the cable plugged in, `serial_debug.py hello` waits for the payload's first message after the console is switched on, for up to two
minutes. The port is the one USB-serial adapter found, or `--port`. The other commands are below.

#### Commands

Addresses and lengths are hex.

| command | what it does |
|---|---|
| `hello` | Waits for the payload's first message after the console is switched on. |
| `ping` | Is the payload there, is the game stopped, how many frames it has seen. |
| `where` | Stops the game, prints the registers and the calls on the stack by name, and lets the game go on. |
| `regs` | The registers, with `pc` and `pr` named. |
| `read ADDR LEN` | Memory, as hex. |
| `dump ADDR LEN FILE` | Memory into a file. |
| `crc ADDR LEN` | The CRC-32 of a stretch of memory, without moving it. |
| `write ADDR HEXBYTES` | Memory written. Not tried on a console (see Limits). |
| `stop`, `cont` | Hold the game, release it. |

#### Limits

- Only RAM is read.
- A dump goes at about 5 KB a second.
- The tool switches DTR off on the port: with it on, the console's replies arrive with bits flipped and bytes lost.
- The payload runs when the game reaches one of its two polled functions. A game that reaches neither does not answer.
- Run on one console so far: boot, `ping`, `where`, `regs`, `read`, `dump`. `write` has not been tried there, and a write into code is
  not safe: the payload does not clear the instruction cache.

#### Reading memory

- A build moves the game's data: an address in the original's code is not where the build keeps it. Addresses come from the built
  executable's literal pools and from `build/mbuild/game.map`, where `ENT` is compiled C and `DAT` is the original's code, moved.
- A read of an `8C......` address goes through the CPU's cache and shows what the game itself reads; the same address as `AC......` reads the
  RAM under the cache, which differs while the cache holds a change not yet written back. Compare the two when memory looks stale.

### What to do

- **Run**: the user runs the disc on the console or an emulator and reports where it stops or what is wrong. Each stop is traced to
  one function and to the step whose output caused it (a function cut wrong in `functions.txt` from step 2, generated C or a
  declaration from step 5), and fixed there, proven again, built again. Nothing is guessed from the symptom: the frame it stops in,
  its call graph from the original, the built image against the original (stale addresses, second copies, result registers), then
  the one function.
- **When reading does not settle it**: `tools/9-runtime/flycast_gdb.py` on a Flycast with the GDB server, in the order of
  "In Flycast" below: the emulator's log, the screen, then the script. Never an ad hoc capture script: a thing it
  cannot do is added to it, with a test.
- **When the console stops and the emulator does not**: the serial debugger. `SERIAL_DEBUG=1` in `.env` puts its payload in the build, and
  `tools/9-runtime/serial_debug.py` reads the stuck game's RAM and registers; once per game `tools/9-runtime/PROMPT_serial_debug.md`
  writes the game's copy of the patcher ("On the console" below). A build moves the game's data: take addresses
  from the built executable and its map, never from the original's code.
- **After a tools update, and when a stop is traced to generated C**: `tools/9-runtime/survey.py` lists the functions today's
  generator would write otherwise (a fix reaches no function already written); with names, it shows their new C. It is read-only
  (it writes only `build/survey/`) and proves nothing: what to write again is chosen from its report.
- **Known classes** (Crazy Taxi, 2026-10-24; `docs/evidence.md`): constants read from the original's literal pools by address
  (`tools/8-build/codeconsts.py --write` puts the values in); a C call into another function's middle from a wrong cut (`cbuild.py`
  refuses it); a result type declared on the wrong register (`tools/8-build/retcheck.py` refuses it).

The disc from C stops, hangs or restarts. Find the function, and the step that caused it, before changing anything. Never write another
capture script: add what is missing to [`flycast_gdb.py`](flycast_gdb.py) (its docstring has every command), with a test.

#### After a tools update, or when a stop is traced to generated C
Run `python3 tools/9-runtime/survey.py` (or with the function's name): generated C does not get a generator fix by itself. It changes
nothing and writes `build/survey/report.txt`: `differs: calls` first, then `differs: code`. A difference is not proof that the old C is
wrong, and a size pass or an edit shows the same way: choose what to write again, and prove it.

#### In Flycast: a stop that shows in the emulator
Use a Flycast built with the GDB server, started from a terminal with its output in a file, on a copy of the emulator that is not the
user's. Then, in this order:
1. **Read the emulator's log.** `SB/HOLLY: System reset requested` is a reset the code asked for: the game's exit routine, or the
   CPU reaching the boot ROM (its start code resets when it is not a power-on). A fault with interrupts blocked prints its own line.
2. **See where it stops**: start with `-config config:rend.EmulateFramebuffer=yes` and `dump A5200000 96000 <out>` every few seconds
   (640x480, 16 bits a pixel).
3. **Check the built image for stale addresses** before running anything more: pointers moved by the build against the original.
4. **`running 120` before anything else on the CPU.** Until the game's vector base shows, the loader is still writing: breakpoints
   and patches are overwritten and report nothing. The boot ROM and the BIOS menu run at the game's own addresses, so a program
   counter names game code only with the game's vector base.
5. **A restart**: `trail <s> 0.02 0 0 <out> 192 --vbr` keeps the last 60 states, with their stacks, before the game's vector base goes.
6. **What ran last**: `bp <s> <out> @all.txt` with every function's built address (from `build/mbuild/game.map`) logs each first
   call in order. Each costs a stop: give it several times the time the game needs to get there, and check the last entry is near
   the stop.
7. **One suspect**: `hook` counts its calls and returns; `write <address> feaf0900` holds the CPU at an entry; `snap` takes registers
   and RAM there.

Facts that cost a day each:
- Breakpoints are matched on `8C...`, the address the CPU reports; the script takes either mirror.
- The boot ROM cannot be patched or take a breakpoint, and sampling does not catch the CPU in it.
- Sampling slows the game several times over: a state a few seconds in takes minutes to reach.
- Stack words are leftovers as much as they are callers: confirm a suspect with `hook` before reading its C.

#### On the console, with the coder's cable
A stop that only the console shows: use the serial debugger ("Serial debugger" above says what it is).

Once per game:
- Give [PROMPT_serial_debug.md](PROMPT_serial_debug.md) to an agent. It writes `tools/9-runtime/gen_dbg_patch.py`, the game's copy of [dbg_patch_template.py](dbg_patch_template.py) with its `GAME` block filled (where in RAM the payload sits,
  which two functions it is polled from) and checks the build calls the patcher. Until then `SERIAL_DEBUG=1` stops the build and says what is
  empty.

Each time:
1. `SERIAL_DEBUG=1` in `.env` ([.env.sample](../../.env.sample) documents it; `0` or no line builds without the payload), then build as usual
   (`make c` or `make disc`). The executable's name does not change.
2. Plug the cable, start `python3 tools/9-runtime/serial_debug.py hello`, then switch the console on: it waits for the payload's
   first message. The port is the one USB-serial adapter found, or `--port`.
3. Look, with the commands above.

Before reading memory: "Reading memory" above.

#### On the console, without the cable
Have the game show the data on its own screen and ask the operator for a photo of it. Draw it from the
vertical blank's callback, which keeps running when the main thread is stuck, straight into the frame buffers (no text or texture system
of the game), and keep a ring of one-byte ids written at each step of the failing path: the last ones name where it stopped. One
photo of such a readout found a hang that days of emulator comparison had not
([the Virtua Tennis entry of the evidence log](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/evidence.md)).

### Equivalence tools

| tool | what it does |
|---|---|
| [survey.py](survey.py) | Which generated functions today's generator would write otherwise, calls first. Read-only: the report is `build/survey/report.txt`. |
| [flycast_gdb.py](flycast_gdb.py) | The running game over Flycast's GDB server: wait for it, sample it, the states before it resets, which code ran first and last, calls counted, memory read, written and dumped. |
| [serial_debug.py](serial_debug.py) | The running game on a Dreamcast, over its serial port: read its RAM and registers, name the calls on its stack, stop and continue it. The same for every game. |
| [dbg_patch_template.py](dbg_patch_template.py) | The template of the patcher that puts the debug payload into the build's executable when `.env` says `SERIAL_DEBUG=1`. Two values are the game's; the prompt below fills them. |
| [serial_payload/](serial_payload) | The payload itself (SH-4 assembly and C): the same for every game. The patcher appends it to the executable and fills in three addresses. |

#### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_serial_debug.md](PROMPT_serial_debug.md) | Write `gen_dbg_patch.py`, the game's copy of [dbg_patch_template.py](dbg_patch_template.py): the 8 KB of RAM the payload takes, the two functions it is polled from, the build's hook. The cable and the console stay the user's. |

### Files it reads and writes

- Reads `build/mbuild/game.bin` and its map (addresses are the build's, not the original's) and `.env` (`SERIAL_DEBUG`).
- Writes `build/survey/` (the survey's report), `gen_dbg_patch.py` (the game's copy of the patcher template: its `GAME` block
  is written once, the rest is rewritten by `--gen`), `build/dbg/`, and the payload into `build/mbuild/game.bin`.

## Matching path

Nothing of its own at this step.
