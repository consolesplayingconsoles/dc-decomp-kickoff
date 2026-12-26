# Native port: Windows

The game as a Windows program.

**Early stage.** One tool so far; contributions are welcome.

## Tools

| tool | what it does |
|---|---|
| [block.py](block.py) | The game's C linked as one block at a fixed address, for a Windows program that holds the runtime at addresses of its own (built with mingw-w64) and loads the block into memory. It compiles the game's C as `linux-x86-64/native_build.py` does, keeps the x32 objects and links them itself (`link()`), so the Windows program needs neither a Windows build of the game's C nor a linker: only `clang` and `opt` run. It reads `runtime.sym` (the program's names and addresses) and `needs.txt` (the names the program takes from the game) from its `made/` folder, and writes `build/native-windows/<name>`. The runtime must define `port_unimplemented` and `PORT_INTERP` (`port.h`), as the generated stubs use them. Written for the Bangai-O and Charge 'N Blast ports; tried with those two only, and under wine. |

## Where it has been done

These are references, not templates: how well each is made and whether it fits what you want are for you and your agent to judge before building on one.

| Project | By | From | Where |
|---|---|---|---|
| [Bangai-O](https://github.com/TimeLincoln/bangaio) | TimeLincoln | itself | `port/windows/`: Windows under the Linux port's `port/runtime/`, built with mingw-w64 |
| [Charge 'N Blast](https://github.com/TimeLincoln/chargenblast) | TimeLincoln | itself | `port/windows/` and `port/package/windows/`: the same layer as Bangai-O's, and a package that makes the game from the player's disc (untested on Windows) |
| [Toy Commander](https://github.com/Phangrade-Ports/ToyCommander_DC_NativePort) | Phangrade-Ports | itself | `port/`: Direct3D 11 |
| [Shenmue I and II](https://github.com/LemonHaze420/shenmue) | LemonHaze | itself | `src/platform/dc/host/`: 32-bit x86, Direct3D 11 and XAudio |
| Virtua Fighter 3tb | celsowm | itself | `src/`, built with CMake and SDL 3 |

[Windows in the SDK decomp guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/ports/windows/README.md).
