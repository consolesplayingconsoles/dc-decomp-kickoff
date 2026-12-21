# Decomp-based project C: optimizations

Changes to the game's own code for speed. An optimization is a mod: a layer over the decomp, built by the decomp's own build
(`examples/sample-mod/` is the starting point), so the decomp itself stays as proven.

**Early stage.** The project has its first prompt. If optimizing Dreamcast games is what you do,
contributions are welcome.

## Prompts

| task | prompt | starts from | ends at |
|---|---|---|---|
| sh4zam | [PROMPT_sh4zam.md](PROMPT_sh4zam.md) | a game that builds with `sh-elf-gcc` (the `dreamcast-gcc` port of [project A](../A-port/README.md)) | the game's `memcpy`, `memset` and `memmove` served by sh4zam (one link flag), and the user's choice on what comes next |

## How it works

**An optimization keeps the game's behaviour.** A routine that is replaced is checked against the original on test cases, as
proven C is; where the faster routine is not exact to the bit (float approximations), the difference it is allowed is stated
with the replacement.

**A port can open optimizations of its own.** Its setup prompt offers them and points here: the `dreamcast-gcc` port offers sh4zam,
which needs code built with GCC.

## Files it reads and writes

- Reads `src/`, `sdk/<library>/`, `symbols.txt`.
- Writes the mod's folder under `examples/`.
