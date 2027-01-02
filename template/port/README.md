# Native ports

A native port: the game's own C ([src/](../src/), [sdk/<library>/](../sdk/)) built into a program that runs
without an emulator. The game's C is compiled for the host with the SH-4's sizes. The runtime maps console RAM
and stands in for the hardware and the boot ROM. The tools that build and check it are in
[tools/A-port/](../tools/A-port/README.md).

Keep console pointers as 32-bit words. At a data access, use `guest_addr` from [runtime/port.h](runtime/port.h).
Each port supplies `guest_memory.h` for addresses and `port_cpu.h` for the interpreter's float return register.
Put the port folder on the compiler's include path. Linux uses the address directly. Apple silicon uses [two host banks](macos-arm64/README.md#console-addresses).
The interpreter folds mirrors before translating. Host pointers, file handles and function dispatch keys stay separate.

## What is here

`runtime/` is shared by the host ports. What one port needs of its own (its entry, window, drawing and build) is a folder beside it, named after the port: [linux-x86-64/](linux-x86-64/README.md) and [macos-arm64/](macos-arm64/README.md) (memory, floating-point hooks and interpreter support).

| path | what it is |
|---|---|
| [runtime/hw.c](runtime/hw.c) | The hardware registers the game's C touches (system bus, interrupts, timers, DMA, the G2 bus) and the interrupt delivery. |
| [runtime/pvr.c](runtime/pvr.c), [render.h](runtime/render.h) | The PowerVR: the tile accelerator's lists and textures, and what a port's drawing code is given to draw. |
| [runtime/aica.c](runtime/aica.c), [sound.c](runtime/sound.c), [sound.h](runtime/sound.h), [adx.c](runtime/adx.c) | The sound chip (its ARM7 and channels) and ADX playback. |
| [runtime/files.c](runtime/files.c) | The disc's files from a folder (`--data DIR`): ADXF and the gdFs calls the game makes. |
| [runtime/vmu.c](runtime/vmu.c) | The memory card as a folder of files (the backup library, `bu*`). |
| [runtime/boot.c](runtime/boot.c) | The debug log: with `PORT_BOOT_LOG` set, each change of the game's mode and sub-mode, with the frame. |
| [runtime/bios.c](runtime/bios.c), [system.c](runtime/system.c) | The boot ROM's system calls (system information, flash, GD-ROM vector) and the system settings. |
| [runtime/nlib.c](runtime/nlib.c) | The NAOMI library's model kernel and matrix calls, for a game built on that library. |
| [runtime/sh4.c](runtime/sh4.c), [interp.h](runtime/interp.h) | An SH-4 interpreter for the functions that have no C. |
| [runtime/shim.c](runtime/shim.c), [prelude.h](runtime/prelude.h), [shift.h](runtime/shift.h), [port.h](runtime/port.h) | The SH-4 instructions with no C form (fsca, ftrv, fipr, fsrra) and what every game file is compiled with. |
| [runtime/game.c](runtime/game.c), [game.h](runtime/game.h) | **The scaffolding:** this game's addresses and the host versions of its console-only library functions. |
| [third_party/sa_numeric/](third_party/sa_numeric/NOTICE.md) | The SH-4's float approximations. |

## The ports

One folder per port, beside `runtime/`. A port's build makes a program for its own host and builds its own folder. Every
port, with its tools and prompts: [tools/A-port/](../tools/A-port/README.md).

## To bring up a game

Three tasks, in this order, each given to an agent as its own task: [setup](../tools/A-port/linux-x86-64/PROMPT_setup.md) (`game.h`: the
addresses, and `GAME_BOOT`, the file it runs; `game.c` pruned; `nlib.c` kept or removed), then [build](../tools/A-port/linux-x86-64/PROMPT_build.md)
(the program links, its summary read), then [boot](../tools/A-port/linux-x86-64/PROMPT_boot.md) (from a program that links to its first screens).
The commands are in [linux-x86-64/README.md](linux-x86-64/README.md).
