# Prompt: setting up the Dreamcast GCC port for this game (decomp-based project A, port `dreamcast-gcc`: setup)

Give this to an agent as it is. This port is at an early stage: the prompt says where it starts and what a first setup is, and the
build it leads to is still to be written. What you work out here is a contribution to the skill as much as to this game.

---

**Starts from:** the game's proven C, and `port/dreamcast-gcc/` as the kickoff copied it. **Ends at:** a written plan in
`port/dreamcast-gcc/README.md` of what this game needs to build with `sh-elf-gcc`, checked against its code, and the
user's answer on sh4zam.

Read first: `port/dreamcast-gcc/README.md` (what the port needs, and where it has been done), `port/README.md` and
`tools/A-port/README.md`. Run from the repo root. `src/` is not changed: whatever GCC needs different is changed in a copy, as
the Linux port's build does.

1. **What the C uses that GCC does not take.** List, with counts and one example each: the original compiler's pragmas, its
   inline assembly, its section names, and any extension the C relies on.
2. **What stays assembly.** The pieces the decomp keeps as assembly (`asm/`): how many, and what their syntax needs to become
   GNU assembler input.
3. **Where things must sit.** Whether the game reaches its own code or data by fixed address (a build that must keep every
   address) or only by name (a build that may move them).
4. **The SDK.** Which libraries the game links (`sdk.txt`), and for each whether the decomp has its C or only the original
   objects.
5. **Offer sh4zam.** Ask the user whether this port should include sh4zam, a library of fast SH-4 math routines for GCC, starting with its drop-in `memcpy`, `memset` and `memmove`, which cost
   one link flag. If
   yes, that is a task of its own with its own prompt, `tools/C-optimizations/PROMPT_sh4zam.md` (decomp-based project C), started
   once this port builds. Record the answer in the plan.

Write the plan, report it, and stop: the build is the next task.
