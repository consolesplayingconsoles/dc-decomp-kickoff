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

### Decomp-based project A: a debug print that read its format from a register nobody set (2026-12-24)
- State at the start: the port plays; a crash, three times in a row, while the second stage loads, in the code that copies the
  characters of a formatted message (a fault reading a source pointer that is no address of the game's).
- What stopped it: four of the SDK's debug-print functions take every argument on the stack, as SHC passes the arguments of a function
  declared with `...`: the format is stack word 0, the values follow. The generator's definition of each takes them as its fifth,
  sixth and seventh parameters (a8, a9, a10), and its callers are written `int f(int, ...)` with the words alone (48 files declare
  one of them that way). On the SH-4 both agree. On x86-64 the caller's first argument goes in the first parameter and the fifth is a
  register nobody set: the format was garbage, and the message formatter read a character from it -> `sh4abi.py` now rewrites such a
  call to the definition's parameters, argument n to stack word n and the register parameters 0 (`StackPlan`, in
  `tests/test_port_sh4abi.py`: `StackVariadic`).
- The generator writes the same functions in a second form, one structure for the stack words (`int f(Stk3 s)`): the call is
  rewritten to build the structure from the words (`StackPlan` takes both forms).
- A float argument goes as its bits, as the console passes it (`stack_word`: `_Generic` picks the conversion by the argument's type):
  `(int)(12.5f)` had made the word 12, and a message with `%f` printed 0.000000.
- Still open: the definition keeps only three stack words, so a message with more than two values reads the rest from a frame the
  host never filled: the build now prints each call that passes more words than the definition reads. `dropped_args.py` is the tool
  that lists such functions, and the game's port wrote host versions of the four to read every word.
- Where it ended: the call rewrite and the test are in; the second stage's load was not played through headless (the game needs a
  played-through first stage to reach it).

### Decomp-based project A: the interpreter decodes every instruction each time it runs one (2026-12-26)
- State at the start: the port plays; the functions with no C run from the original code in the interpreter, one instruction at a time, decoding it each time.
- What the port needed: that decode out of the run. Each such function is written ahead of time as C with one call of the interpreter's own `exec` per instruction, the address and word as constants, so the compiler leaves of each call what that instruction does (`scripts/tools/A-port/xlate.py`, `template/port/runtime/sh4.c`).
- Where it ended: the same behaviour as the interpreter, since the meaning of an instruction is written once. The speed was not measured in a test.

