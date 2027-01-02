# Native port: macOS on Apple silicon

The game as a macOS program on Apple silicon, on the runtime the host ports share (`port/runtime/`).

**Early stage.** The template supplies guest memory mapping, floating-point hooks and interpreter support. See `port/macos-arm64/README.md` for the tests. The compiler, runner and display still need to be integrated before a game can be built.

## Where it has been done

These are references, not templates: how well each is made and whether it fits what you want are for you and your agent to judge before building on one.

| Project | By | From | Where |
|---|---|---|---|
| [Jet Set Radio](https://github.com/Pimentoso/jet-set-radio-decomp/tree/mac-arm-port) | Pimentoso | the [Jet Set Radio decomp](https://github.com/consolesplayingconsoles/jet-set-radio-decomp) | `port/`, branch `mac-arm-port` |

[macOS in the SDK decomp guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/ports/macos/README.md).
