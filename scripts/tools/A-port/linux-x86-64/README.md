# Native port: Linux x86-64

The game as an x86-64 Linux program, with SDL 3 for the window, the controller and the sound, and OpenGL for the picture.
Crazy Taxi runs on it. Its code is the repo's [port/linux-x86-64/](../../../port/linux-x86-64/README.md), on the runtime in
`port/runtime/`; that README has the commands. Contributions are welcome.

## Scripts

| tool | what it does |
|---|---|
| [native_build.py](native_build.py) | `--target linux-x86-64` builds the game from the C in `src/` and `sdk/<library>/`: `compile`, `census`, `stubs`, `table`, `link`. |
| [libc_names.py](libc_names.py) | At setup, in the build container: the game functions named like a host C library function, each with its address and the name it takes (`game_<name>`). |
| [where.sh](where.sh) | The host addresses a fault report prints, as functions and source lines. |
| [capture.sh](capture.sh) | Waits for the running game to reach a mode (its `PORT_BOOT_LOG` line), then reads its frame and RAM a few times with `frame_capture.py`. |
| [frame_capture.py](frame_capture.py) | The running game's last frame (every polygon and vertex) and its RAM, read from its memory without stopping it. |

It also uses the tools every host port shares, in [../](../README.md).

## Prompts

Three tasks, done in this order. Each is a task of its own: one prompt, given to an agent as it is. A task starts only when the
one before it reached its end; one that finds the earlier state wrong stops and says so.

| task | prompt | starts from | ends at |
|---|---|---|---|
| 1. setup | [PROMPT_setup.md](PROMPT_setup.md) | the proven C, `port/` as it was copied | `game.h`, `game.c`, `nlib.c` right for this game |
| 2. build | [PROMPT_build.md](PROMPT_build.md) | a `port/` set up | the program links; what the build left out is read and explained |
| 3. boot | [PROMPT_boot.md](PROMPT_boot.md) | a program that links | the game reaches its first screens with a picture and takes input |

## Where it has been done

These are references, not templates: how well each is made and whether it fits what you want are for you and your agent to judge before building on one.

[Linux in the SDK decomp guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/port-stubs/linux/README.md): the Linux ports made so far, and where each replaces the SDK's hardware side.

## Contributions

This port started from the native port proposed in the [native-port branch of the fork](https://github.com/Subarasheese/virtua-tennis-decomp/tree/native-port) of [virtua-tennis-decomp](https://github.com/consolesplayingconsoles/virtua-tennis-decomp) by Subarasheese.
