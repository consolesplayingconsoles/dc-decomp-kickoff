# Native port: Dreamcast with GCC

The game built again for the Dreamcast from its C, with `sh-elf-gcc` in place of the original compiler. It runs on the console,
so it uses none of the host runtime in `port/runtime/`.

**Early stage.** The port has its first prompt; the build is still to be written. Contributions are welcome.

## Prompts

| task | prompt | starts from | ends at |
|---|---|---|---|
| setup | [PROMPT_setup.md](PROMPT_setup.md) | the proven C | a plan of what the game needs to build with `sh-elf-gcc`; it offers sh4zam ([project C](../../C-optimizations/README.md)) |

## What the port needs

- **The C prepared for GCC:** what the original compiler accepts and GCC does not (its pragmas, its inline assembly, its
  section names), changed in a copy, as the Linux port does: `src/` stays as proven.
- **The pieces kept as assembly** in GNU assembler syntax.
- **A link script** that places the code and data where the game expects them, or a relocated build where it does not.
- **The SDK:** linked as the original objects, or built from its C where the decomp has it.

## Where it has been done

These are references, not templates: how well each is made and whether it fits what you want are for you and your agent to judge before building on one.

[Dreamcast GCC builds in the SDK decomp guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/port-stubs/dreamcast-gcc/README.md).
