# Prompt: sh4zam for this game (decomp-based project C: optimizations)

Give this to an agent as it is. This task is at an early stage: the prompt says where it starts and what it ends at, and it has no
tools of its own yet. What you work out here is a contribution to the skill as much as to this game.

[sh4zam](https://github.com/gyrovorbis/sh4zam) is a library of fast SH-4 math routines for code built with GCC.

---

**Starts from:** a game that builds with `sh-elf-gcc` (the `dreamcast-gcc` port, `port/dreamcast-gcc/`), and the user's yes
to sh4zam in that port's setup. **Ends at:** the game's memory routines served by sh4zam, and the user's choice on what comes
next.

Read first: `tools/C-optimizations/README.md` and sh4zam's own documentation. Run from the repo root. `src/` is not changed.

1. **Bring the library in** as a git submodule, at a version you name in `port/dreamcast-gcc/README.md`. It is linked,
   never copied into the game's code.
2. **The memory routines first: they cost one link flag.** sh4zam replaces `memcpy`, `memset` and `memmove` for the whole
   program, libraries included, with
   `-Wl,--defsym=_memcpy=_shz_memcpy,--defsym=_memset=_shz_memset,--defsym=_memmove=_shz_memmove`
   ([its README](https://github.com/gyrovorbis/sh4zam#overriding-memcpy-memset-and-memmove)). Dreamcast builds only. Before
   adding it, check where this game's three routines come from: if the game links its own (the SDK's C library defines
   `_memcpy` too), that definition is left out of the link so the flag's can take its place. Check each of the three against
   the original on test cases, as any replacement.
3. **For more gainz,** refer to sh4zam's own documentation and ask the user what they want to do.
