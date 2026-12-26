# Charge 'N Blast

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Decomp-based project A: Native port

### Decomp-based project A: from a black screen to the title, through the interpreter and a renderer's own register convention (2026-12-22)
- State at the start: every function that can be C proven Equivalent; the disc build from C plays in the emulator. The native port, on the
  runtime of another port of the kit, built and ran 60 s headless with no fault, but every frame was black.
- What stopped it, in the order met:
  - a black screen with the frames going on -> the game's file opens go through the file system's overlay wrappers (a table the library
    fills), which were unnamed, so the runtime's disc code never got the calls and the game retried its open for ever -> named in the
    game's repo; nothing in the skill.
  - `unknown instruction` in the interpreter -> the game's renderer, a hand-written routine with no C, keeps values in the other register
    bank (`ldc Rm,Rn_BANK`, `stc Rm_BANK,Rn`), which `template/port/runtime/sh4.c` did not run -> the four banked forms (and their `.l`
    forms) added, with `tests/c/test_sh4.c`.
  - a stall in the renderer's command loop -> the loop calls a handler from a table of 64 function addresses and reads the command
    pointer the handler moved on in r4. 11 of the handlers had C, proven Equivalent: the check compares r0 and memory, so a C that drops
    the r4 it leaves passes. In the port the interpreter called their C and the pointer never moved -> the 11 handlers kept as original
    code in the game's repo, and pending in the skill: a function whose original callers read a register it leaves is not written as C
    (step 5).
- Where it ended: the port reaches the title screen and the attract mode headless. Input, play, sound and saves not tried.

### Decomp-based project A: the interpreter decodes every instruction each time it runs one (2026-12-26)
- State at the start: the port plays; the functions with no C run from the original code in the interpreter, one instruction at a time, decoding it each time.
- What the port needed: that decode out of the run. Each such function is written ahead of time as C with one call of the interpreter's own `exec` per instruction, the address and word as constants, so the compiler leaves of each call what that instruction does (`scripts/tools/A-port/xlate.py`, `template/port/runtime/sh4.c`).
- Where it ended: the same behaviour as the interpreter, since the meaning of an instruction is written once. The speed was not measured in a test.
