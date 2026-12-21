# Native port: Linux x86-64

The game as an x86-64 Linux program, with SDL 3 for the window, the controller and the sound, and OpenGL for the picture. It is
built on the shared runtime in [../../runtime/](../README.md). Its tools and prompts: [tools/A-port/linux-x86-64/](../../tools/A-port/linux-x86-64/README.md).

## What is here

| path | what it is |
|---|---|
| [runner.c](runner.c) | The program's entry: maps the RAM, loads the game's executable (`GAME_BOOT` in `game.h`), runs what the start code runs, then the game's main; the watchdog and the fault reports. |
| [platform.c](platform.c) | The window, the controller (SDL gamepad or keyboard), the sound thread, the peripheral API (`pd*`). |
| [draw.c](draw.c), [render.c](render.c) | The drawing through OpenGL, behind [render.h](../runtime/render.h). |
| [Dockerfile](Dockerfile) | The build container. |

## The commands

The three tasks that bring up a game (setup, build, boot) are in [port/README.md](../README.md). Their commands on this port:

- **The build container**, once: [Dockerfile](Dockerfile) (clang 16, LLVM 16, SDL 3, Mesa, Xvfb, gdb). Its name goes in the repo's
  `.env` as `PORT_IMAGE`, beside `GDI` (your original disc):

  ```
  docker build -t mygame-port port/linux-x86-64
  ```

- **Build** the program, named after your disc image: `build/native/<your disc's name>`. `PORT_WIDESCREEN` in `.env`: `1` 16:9 (the
  game's view wider, its menus 4:3 in the middle, its HUD at the sides with `GAME_HUD_MODE` in `game.h`), `0` the console's 4:3.
  `--keep-objects` compiles again only the files whose text changed:

  ```
  docker run --rm -v "$PWD":/work -w /work "$PORT_IMAGE" python3 tools/A-port/linux-x86-64/native_build.py --target linux-x86-64
  ```

- **The disc's files**, once, into the folder the program reads:

  ```
  python3 tools/A-port/extract_disc.py "$GDI"
  ```

- **Run** it. On x86-64 Linux with SDL 3, directly:

  ```
  "build/native/<your disc's name>" --data build/native/data
  ```

  Anywhere else, in the container on a virtual screen, with a screenshot every 300 frames (`--seconds` ends the run; `--init`
  gives the container an init process, without which `xvfb-run` never starts the program):

  ```
  docker run --rm --init --security-opt seccomp=unconfined -v "$PWD":/work -w /work "$PORT_IMAGE" \
      xvfb-run -a -s "-screen 0 1280x960x24" "build/native/<your disc's name>" --data build/native/data --seconds 60 \
      --screenshot-every 300 build/native/shot
  ```

  A crash prints where it stopped as host addresses (`rip=...`, `callers ...`); [tools/A-port/linux-x86-64/where.sh](../../tools/A-port/linux-x86-64/where.sh),
  run in the container, turns them into function names and source lines.
