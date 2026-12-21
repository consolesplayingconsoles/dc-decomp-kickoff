# Native port: MiSTer

The game's code on the MiSTer's ARM, with an FPGA core
([Pinedra GPU SPEC VR2](https://github.com/pinedra-collection/pinedra-gpu-spec-vr2)) in place of the Dreamcast's graphics chip.

**Early stage.** This folder is the place for the port's tools and prompts: it has none yet. Contributions are welcome.

## Where it has been done

These are references, not templates: how well each is made and whether it fits what you want are for you and your agent to judge before building on one.

| Project | By | From | Where |
|---|---|---|---|
| [Crazy Taxi (Dreamcast)](https://gitlab.com/catallo/crazy-taxi-dreamcast-port) | catallo | the [Crazy Taxi decomp](https://github.com/consolesplayingconsoles/crazy-taxi-decomp) | `port/runtime/pnd_*.c`, `port/arm/` |
| [Crazy Taxi (NAOMI)](https://gitlab.com/catallo/crazy-taxi-naomi-port) | catallo | itself, from the [Crazy Taxi decomp](https://github.com/consolesplayingconsoles/crazy-taxi-decomp) | `port/runtime/`, `port/arm/` |

[MiSTer in the SDK decomp guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/port-stubs/mister/README.md).
