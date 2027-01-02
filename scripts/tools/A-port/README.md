# Decomp-based project A: native ports

The game built from its proven C to run somewhere else. **Early stage**; contributions are welcome: a new port, or work on one
of these.

## The ports

Each port has a folder here with its own tools and prompts. What every host port uses is in this folder.

| port | what it is | state |
|---|---|---|
| [linux-x86-64/](linux-x86-64/README.md) | An x86-64 Linux program: SDL 3 and OpenGL, 16:9 widescreen. | Crazy Taxi runs on it. The template has its code: `port/linux-x86-64/`. |
| [dreamcast-gcc/](dreamcast-gcc/README.md) | The game built again for the Dreamcast with `sh-elf-gcc`. | A setup prompt. |
| [macos-arm64/](macos-arm64/README.md) | A macOS program on Apple silicon. | Guest memory, floating-point hooks and interpreter support in `port/macos-arm64/`. No game build yet. |
| [mister-arm/](mister-arm/README.md) | The game's code on the MiSTer's ARM, with an FPGA core for the graphics. | A place, with two Crazy Taxi ports as its examples. |
| [web/](web/README.md) | The game in a browser. | A place, with a Crazy Taxi reconstruction as its example. |
| [windows/](windows/README.md) | A Windows program. | A place, with four ports as its examples. |
| [linux-arm64/](linux-arm64/README.md) | A Linux program on ARM64: handhelds and single-board computers. | A place, with a Jet Set Radio port as its example. |
| [psp/](psp/README.md) | The game on the PlayStation Portable. | A place, with a Shenmue port as its example. |
| [wii/](wii/README.md) | The game on the Nintendo Wii. | A place, with a Seaman port as its example. |
| [ps1/](ps1/README.md) | The game on the PlayStation. | A place, with a Sonic Adventure port as its example. |

**Starting the project:** ask the user which ports they want, one or more, and work on those. A port with code to start from has
it in the repo's `port/<port>/`, beside the `port/runtime/` the host ports share; a port without it starts from its folder here.

## Tools

### Scripts

| tool | what it does |
|---|---|
| [game_h.py](game_h.py) | This game's addresses for `port/runtime/game.h`, read from its code, each with the instruction it came from; `--write` fills them in, and `--boot <file>` names the executable when the disc's boot file only loads it. |
| [sh4abi.py](sh4abi.py) | Calls whose declaration puts the arguments where the callee's definition does not, on the host. |
| [shifts.py](shifts.py) | Shifts by a variable, made to do what the SH-4 does: a negative count shifts right. |
| [forwarded.py](forwarded.py) | Arguments the SH-4 passes on in registers the C leaves out. |
| [dropped_args.py](dropped_args.py) | Functions whose C takes fewer arguments than its callers pass. |
| [frame_reads.py](frame_reads.py) | Functions whose C reads past its own local frame: stack words the caller passed that the C does not declare. |
| [thunks.py](thunks.py) | Short functions that end in a tail jump to another function, passing on argument registers they never write. |
| [xlate.py](xlate.py) | The SH-4 code of the functions that have no C as C the host compiles ahead of time: each instruction is one call of the interpreter's own `exec` with constants, so the translated code cannot differ from the interpreted code (`native_build.py` writes `build/native/xlate.inc`; `sh4.c` includes it, and the functions are in `xlate_N.c` files of about 2,500 instructions, compiled together and left alone when they did not change; `exec` is in `sh4_exec.h`; `PORT_XLATE=0` turns it off). |
| [extract_disc.py](extract_disc.py) | Every file of the disc into the folder the native game reads (`build/native/data`). |

### Prompts

Each port's prompts are in its folder.

## How it works

**The game's `src/` is not changed** (the Linux port). [native_build.py](linux-x86-64/native_build.py) compiles a copy of it (`build/native/src_fixed`) for x32 (x86-64 instructions, 32-bit int, long
and pointers: the SH-4's sizes, so every record keeps its console layout) and links it with the runtime in `port/runtime` and the
port's own C in `port/<port>/`. The
game's memory sits at the console's addresses, and a call to a console address goes through a dispatch table to the host
function. Its steps: `compile`, `census` (what the objects define and need), `stubs` (one for each function the game needs and
no object defines), `table` (the dispatch table), `link`.

**What differs on the host is how arguments travel.** The SH-4 passes them in registers that C written for it can leave
implicit. In the copy, [sh4abi.py](sh4abi.py) has rewritten the calls whose declaration puts the arguments where the definition does
not, and the arguments the SH-4 passes on in registers the C leaves out ([forwarded.py](forwarded.py) lists them).
[dropped_args.py](dropped_args.py), [frame_reads.py](frame_reads.py) and [thunks.py](thunks.py) each report one more way a call
and its callee disagree.

**Seeing it run.** [extract_disc.py](extract_disc.py) lays the disc's files out where the program reads them,
[where.sh](linux-x86-64/where.sh) turns a fault's addresses into functions and lines, and [capture.sh](linux-x86-64/capture.sh) with
[frame_capture.py](linux-x86-64/frame_capture.py) reads a frame and RAM from the running game.

## What to do

The `dreamcast-gcc` port has its own prompt, `tools/A-port/dreamcast-gcc/PROMPT_setup.md`, which offers sh4zam of project C. The ports are at an early stage and contributions are welcome.

A host port is three tasks, done in this order, each a task of its own with one prompt given to an agent as it is: **setup** (`tools/A-port/linux-x86-64/PROMPT_setup.md`: `game.h`, `game.c`, `nlib.c` right for this game), **build** (`tools/A-port/linux-x86-64/PROMPT_build.md`: the program links, and what the build left out is read and explained), **boot** (`tools/A-port/linux-x86-64/PROMPT_boot.md`: from a program that links to a game that reaches its first screens with a picture). A task starts only when the one before it reached its end; one that finds the earlier state wrong stops and says so. The repo's `port/runtime/` is the runtime the host ports share: `python3 tools/A-port/game_h.py --write` fills in `port/runtime/game.h` from the game's code (each value with the instruction it came from; a NAOMI library game's list pointers, and any value it cannot find, by hand), `port/runtime/game.c` loses the functions the game's own C defines, and a game without the NAOMI library removes `port/runtime/nlib.c`; build the container from `port/linux-x86-64/Dockerfile`, then build (`native_build.py`), extract the disc's files and run as that folder's `README.md` lists. The game on the console does not need the SDK decompiled: it stays the original bytes in the build, and the decomp is complete without it. For a port every SDK function needs C, except the hardware drivers (`sdk.txt`'s `hardware` lines), which the runtime replaces (the `SDK` rows of `progress.py` show how many functions have C).

## Debugging the port

The port is an ordinary host program with symbols. Ask the running program; do not rebuild to ask.

For a port, the SDK code at 100% is required: nothing on the host runs the original SDK, so every SDK function without C is a gap, except the hardware ones below. The `SDK` rows of `tools/progress.py` show how many have C. Two rules go with it:

- **The SDK's C lives in `sdk/<library>/`, not in `src/`.** `src/` is the game's own code; a function inside a library block of `sdk.txt` (a `range` line) belongs in `sdk/naomi/`, `sdk/kamui/`, `sdk/shinobi/`, `sdk/sofdec/`, `sdk/runtime/` or `sdk/boot/`. The generator and `handcase.py` write it there; C left in `src/` refuses the commit, and `python3 tools/5-generated/sdk_place.py --fix` moves it (a mixed file is split by function; the cases follow). The console build compiles `src/` alone; a port builds from `src/` and `sdk/`. `sdk/` is committed and holds the decomp's C only: the SDK's own source stays in the git-ignored `sdk-source/`, and a function whose text is the source's refuses the commit.
- **Library code that drives hardware a host does not have is marked `hardware` in `sdk.txt`, and the port implements or stubs it.** One line per block of addresses, the end exclusive: `hardware <start> <end> <what>` (the GD-ROM drive and file system, the Maple bus driver, the memory card and its flash, the pad and peripherals, the real-time clock, the SH-4 timers, the store queues, the cable check, the boot configuration). Mark only functions that touch the hardware; never mark game code or the C runtime to hide a gap. Marking changes what the build does with a function that has no C: it is no longer run from the original code in the interpreter; it gets a stub that reports itself when called (the port prints each one once, with a count at exit). A function inside the range that does have C still uses that C. So for every hardware block, the port's runtime (`port/runtime/*.c`, the game's `game.c`) must stand in for the library from above, by replacing the higher-level functions the game calls (the file reads, the controller reads, the memory card calls) or by giving the function a host body of its own; a stub the running game reports is an implementation still to write. A function with no C that is not marked is run from the original code, and the build lists it: `no C and not hardware: <name> (<why>)`. That list is the work left: C for the function, or a `hardware` line if it drives hardware.

- **Use the host's tools first.** A debugger stops the game in a function by name and shows its arguments, its locals and
  the call stack; a watchpoint on a record names the function that writes the bad value at the moment it does. Checkers for
  uninitialised reads and out-of-bounds accesses flag lost arguments as they happen. One build answers many questions.
- **Do not bisect by rebuilding.** Swapping a group of functions and running again costs minutes and answers yes or no.
  Treat a second rebuild for the same question as the sign to stop and look inside the process instead.
- **The picture is the last symptom, not the instrument.** Before reading frames, have the port print the state the
  picture depends on (the game's mode, the camera's eye and target, the texture memory left, the configuration block) once
  a second. A "missing world" was, in turn, a hardware register the host left at 0, an argument order the SH-4 does not care
  about, and matrix register pairs loaded in the wrong order: three causes with one picture.
- **A run that ends is not a run that passed.** Read the log's last lines: a fault near the time limit looks like the time
  limit. Have the port print where it was (host stack by function name) whenever it stops.
- **Take ground truth from the emulator's memory, not from guesses.** The same words read in the emulator and in the port
  at the same screen (allocator counters, the graphics configuration block, a guard flag) settle in minutes which side is
  wrong. Read them when the two first differ, not after reasoning about why they might.
- **Both versions of a function are in the process**: its C, and the original's bytes for the interpreter. Running one
  named function from the original instead of its C tests a single suspect cleanly. Use it for a suspect a stop in the
  debugger gave you, not to search.
- **List what the game calls by address.** Have the port report each address it is called at that `functions.txt` does not
  list, once, with a count at exit: the list is short, and it names the unlisted functions and the jumps into the middle of
  one that the C makes.
- **Read a crash by name.** A fault report's host addresses (`rip=...`, `callers ...`) go through `tools/A-port/linux-x86-64/where.sh`,
  which gives the functions and source lines.
- **Run it unattended.** `--keys FRAME:BUTTON,...` presses buttons at given frames, and `--screenshot-every N FILE` saves the
  screen, so a path through the menus runs with no one at the keyboard.
- **A stopped picture is a wait.** The watchdog's "no frame for N s" means the game waits on something the runtime never
  gives; the game thread's position in the report says what.

What a port finds that `tools/sim/equiv.py` cannot see, because the SH-4 puts the values in the same places either way and the
host does not. Each goes back to the C of the decomp by its documented step; none is patched in the port:

| What differs | On the SH-4 | On the host |
|---|---|---|
| A caller declares the parameters in another order or shape than the definition, with a structure passed by value among them | every value lands in the same register or stack word | the order picks the register: the callee reads one argument where another was put |
| A caller's C leaves out an argument the original leaves in its register | the callee finds it there | lost, or there by luck |
| A function listed as two entries, its C calling into the middle of the other | the jump works by luck of the frame | the second part runs without the frame the first set up |
| A function that returns through a tail call, written `void` or `int` where the last function of the chain returns a float | the caller reads fr0 anyway | the caller reads a value the C never returned |
| A hardware register the game reads once at start-up to pick a code path (a revision, a cable type) | holds the console's value | reads 0 unless the port sets it, and the game takes the other path silently |

## Files it reads and writes

- Reads `src/`, `sdk/<library>/`, `symbols.txt`, `port/`.
- Writes `build/native/` (objects, `errors.txt`, the program, `data/` with the disc's files).

## Contributions

The tools in this folder are based on the tools proposed in the [native-port branch of the fork](https://github.com/Subarasheese/virtua-tennis-decomp/tree/native-port) of [virtua-tennis-decomp](https://github.com/consolesplayingconsoles/virtua-tennis-decomp) by Subarasheese.
