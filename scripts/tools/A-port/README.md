# Decomp-based project A: native port

The runtime the game is linked with lives in the repo's `port/` (`port/runtime/`, `port/third_party/`); the tools that build and
check the port are here.

## Tools

### Scripts

| tool | what it does |
|---|---|
| [game_h.py](game_h.py) | This game's addresses for `port/runtime/game.h`, read from its code, each with the instruction it came from; `--write` fills them in, and `--boot <file>` names the executable when the disc's boot file only loads it. |
| [libc_names.py](libc_names.py) | At setup, in the build container: the game functions named like a host C library function, each with its address and the name it takes (`game_<name>`). |
| [native_build.py](native_build.py) | Builds the native (x86-64 Linux) game from the game's C in `src/` and the SDK's C in `sdk/<library>/`: compile, census, stubs, dispatch table, link with `port/runtime`. |
| [sh4abi.py](sh4abi.py) | Calls whose declaration puts the arguments where the callee's definition does not, on the host. |
| [forwarded.py](forwarded.py) | Arguments the SH-4 passes on in registers the C leaves out. |
| [dropped_args.py](dropped_args.py) | Functions whose C takes fewer arguments than its callers pass. |
| [frame_reads.py](frame_reads.py) | Functions whose C reads past its own local frame: stack words the caller passed that the C does not declare. |
| [thunks.py](thunks.py) | Short functions that end in a tail jump to another function, passing on argument registers they never write. |
| [extract_disc.py](extract_disc.py) | Every file of the disc into the folder the native game reads (`build/native/data`). |
| [where.sh](where.sh) | The host addresses a fault report prints, as functions and source lines. |
| [capture.sh](capture.sh) | Waits for the running game to reach a mode (its `PORT_BOOT_LOG` line), then reads its frame and RAM a few times with `frame_capture.py`. |
| [frame_capture.py](frame_capture.py) | The running game's last frame (every polygon and vertex) and its RAM, read from its memory without stopping it. |

### Prompts

The port is three tasks, done in this order. Each is a task of its own: one prompt, given to an agent as it is, with the state it
starts from and the state it ends at. A task starts only when the one before it reached its end; one that finds the earlier state
wrong stops and says so, it does not redo the earlier task inside itself.

| task | prompt | starts from | ends at |
|---|---|---|---|
| 1. setup | [PROMPT_setup.md](PROMPT_setup.md) | the proven C, `port/` as the kickoff copied it | `game.h`, `game.c`, `nlib.c` right for this game |
| 2. build | [PROMPT_build.md](PROMPT_build.md) | a `port/` set up | the program links; what the build left out is read and explained |
| 3. boot | [PROMPT_boot.md](PROMPT_boot.md) | a program that links | the game reaches its first screens with a picture and takes input |

## How it works

**The game's `src/` is not changed.** [native_build.py](native_build.py) compiles a copy of it (`build/native/src_fixed`) for x32 (x86-64 instructions, 32-bit int, long
and pointers: the SH-4's sizes, so every record keeps its console layout) and links it with the runtime in `port/runtime`. The
game's memory sits at the console's addresses, and a call to a console address goes through a dispatch table to the host
function. Its steps: `compile`, `census` (what the objects define and need), `stubs` (one for each function the game needs and
no object defines), `table` (the dispatch table), `link`.

**What differs on the host is how arguments travel.** The SH-4 passes them in registers that C written for it can leave
implicit. In the copy, [sh4abi.py](sh4abi.py) has rewritten the calls whose declaration puts the arguments where the definition does
not, and the arguments the SH-4 passes on in registers the C leaves out ([forwarded.py](forwarded.py) lists them).
[dropped_args.py](dropped_args.py), [frame_reads.py](frame_reads.py) and [thunks.py](thunks.py) each report one more way a call
and its callee disagree.

**Seeing it run.** [extract_disc.py](extract_disc.py) lays the disc's files out where the program reads them,
[where.sh](where.sh) turns a fault's addresses into functions and lines, and [capture.sh](capture.sh) with
[frame_capture.py](frame_capture.py) reads a frame and RAM from the running game.

## Files it reads and writes

- Reads `src/`, `sdk/<library>/`, `symbols.txt`, `port/`.
- Writes `build/native/` (objects, `errors.txt`, the program, `data/` with the disc's files).

## Contributions

The tools in this folder are based on the tools proposed in the [native-port branch of the fork](https://github.com/Subarasheese/virtua-tennis-decomp/tree/native-port) of [virtua-tennis-decomp](https://github.com/consolesplayingconsoles/virtua-tennis-decomp) by Subarasheese.
