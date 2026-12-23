# Decomp-based project A: native ports

The game built from its proven C to run somewhere else. **Early stage**; contributions are welcome: a new port, or work on one
of these.

## The ports

Each port has a folder here with its own tools and prompts. What every host port uses is in this folder.

| port | what it is | state |
|---|---|---|
| [linux-x86-64/](linux-x86-64/README.md) | An x86-64 Linux program: SDL 3 and OpenGL, 16:9 widescreen. | Crazy Taxi runs on it. The template has its code: `port/linux-x86-64/`. |
| [dreamcast-gcc/](dreamcast-gcc/README.md) | The game built again for the Dreamcast with `sh-elf-gcc`. | A setup prompt. |
| [macos-arm64/](macos-arm64/README.md) | A macOS program on Apple silicon. | Guest memory mapping in `port/macos-arm64/`. No game build yet. |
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

The tools in this folder are based on the tools proposed in the [native-port branch of the fork](https://github.com/Subarasheese/virtua-tennis-decomp/tree/native-port) of [virtua-tennis-decomp](https://github.com/consolesplayingconsoles/virtua-tennis-decomp) by Subarasheese.

### Scripts

| tool | what it does |
|---|---|
| [game_h.py](game_h.py) | This game's addresses for `port/runtime/game.h`, read from its code, each with the instruction it came from; `--write` fills them in, and `--boot <file>` names the executable when the disc's boot file only loads it. |
| [sh4abi.py](sh4abi.py) | Calls whose declaration puts the arguments where the callee's definition does not, on the host. |
| [forwarded.py](forwarded.py) | Arguments the SH-4 passes on in registers the C leaves out. |
| [dropped_args.py](dropped_args.py) | Functions whose C takes fewer arguments than its callers pass. |
| [frame_reads.py](frame_reads.py) | Functions whose C reads past its own local frame: stack words the caller passed that the C does not declare. |
| [thunks.py](thunks.py) | Short functions that end in a tail jump to another function, passing on argument registers they never write. |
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

## Files it reads and writes

- Reads `src/`, `sdk/<library>/`, `symbols.txt`, `port/`.
- Writes `build/native/` (objects, `errors.txt`, the program, `data/` with the disc's files).

## Contributions

The tools in this folder are based on the tools proposed in the [native-port branch of the fork](https://github.com/Subarasheese/virtua-tennis-decomp/tree/native-port) of [virtua-tennis-decomp](https://github.com/consolesplayingconsoles/virtua-tennis-decomp) by Subarasheese.
