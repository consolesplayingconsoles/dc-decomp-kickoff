# NAOMI

What arcade programs showed, filed by step as a game is, kept apart from the Dreamcast games and the SDK. High level: lessons for
a next NAOMI game. The first one is Crazy Taxi, in a repo set up by hand with the skill's tools linked, not by a kickoff.

## Step 2: Signature-driven baseline

### The program out of the cart, and bogus or short entries in the function list (with Crazy Taxi, 2026-12-08)
- The program is the part of the cart image the header's load table names; the game and the test program have separate entries.
- Data after the code decodes as hundreds of fake functions: import only the code range.
- The first 4 KB of the program name addresses inside functions, which the analysis took as function starts: leave them out of the
  import, or join those entries afterwards.
- The size check (`checksizes.py --extend`) was skipped at first: 450 of about 2,000 entries were listed shorter than their code,
  and early generator losses came from it. Run the whole step 2 cleanup before any C.
- Not every odd entry is wrong: a second entry point, a function that calls itself and one that calls a neighbour through the
  uncached mirror are all real. Read the code before joining or cutting.
- Later, three functions were found cut in two and one listed two bytes early; one entry held eight small library wrappers. Each
  showed as a function that would not check; the list was fixed, not the C.

## Step 4: Opportunity-driven optional boosts

### C carried over from Dreamcast decomps (with Crazy Taxi, 2026-12-08)
- 308 functions proven: 192 from the Dreamcast version of the same game, the rest from three other games of the period.
- Far less than the code the two versions share: most matches were set aside untested, as several identical candidates or one address
  mapped two ways. A low carry-over says little about how much is shared.
- `port_equiv.py`: one case that needs a RAM dump ends its whole batch, a check that never finishes holds the run, and C in
  subfolders of `src/` is not found. Worked around in the repo, not changed in the skill.

### Carrying over again, for the functions left at the end (with Crazy Taxi, 2026-12-08)
- Of 14 Dreamcast functions matched to ones still left, 11 had never been tried. Carry over again near the end, not only at step 4.
- Addresses in the code are remapped; an address the C names through a `#define` is not, and fails the check. Look for them first.
- A global the Dreamcast C reads through a pointer was an array in the arcade program: same code, a different declaration.
- `_div64` was proven on Dreamcast with cases that mock `memset` and `memmove`. The checker now sets aside cases that read frame words
  nothing stored, so they all failed: the mocks never fill the buffers. Running both callees for real (`"real"`) proved it.

## Step 5: Incremental script-generated decomp

### The generator on a NAOMI program (with Crazy Taxi, functions up to 128 bytes, 2026-12-08)
- Generator, checker and simulator ran unchanged. A hand-made repo needs `sdk-verified.txt`, even empty.
- Proven: game code 97%, the NAOMI library 79%, other SDK code 83% (carried-over C included).
- Library code is a large share of the program, so whole-program figures lag the game's own. Most losses are functions the generator
  cannot read; whether the NAOMI library's are hand-written assembly was not examined.

### Stack words the caller reads back after a call (with Crazy Taxi, 2026-12-08)
- Functions differed on a word pushed for a call and read back afterwards: the original keeps a value there, the C keeps it in a
  register, and the checker compared the word as a stack argument.
- A checker change applies only when the callee is proven and takes no stack arguments (`NOSTACK`); a first version that let any
  read-back pass was unsafe and broke an existing test. Unit tests came before the change was used.

### Fixed delays that the check cannot run (with Crazy Taxi, 2026-12-08)
- The I/O-board code waits with a stack word counted down from 1,000,000, up to 70 times in one function: millions of simulated
  instructions a wait and nothing to compare. One such function was proven with a raised step limit; three chains of them were not
  worth it (C there risks the boot timing and adds nothing), so `classify.py` now counts this shape as having no C form.
- Mistake: the first version took the count from the last literal load of the register and missed a subtraction after it, so an
  ordinary function counting 4,080 turns was marked too. A review caught it; the count is now taken only from a load that reaches the
  store in a straight line, with a test for a computed count.

## Step 6: Experience-driven agentic decomp

### Functions that timed out (with Crazy Taxi, 2026-12-08)
- A timeout is a loop whose bound the drawn cases left large, not a slow function. A longer limit is a longer wait; reading the loop
  and writing cases is quicker.
- The bounds seen: a device register polled until it clears (scripted with `device_reads`), a retry while a callee answers -1 (answers
  that turn), a count filled by a callee (`poke_arg`), a count in a global or a menu table, and course-line lengths from the game's
  own data (poked small).
- Hand cases go in `cases-hand/`, and the generator writes and checks the C from them. It uses them only when six or more survive its
  pick: six were too few for one function, eighteen were enough.

### The last functions by hand, to 100% (with Crazy Taxi, 2026-12-09)
- The end: the game's own code first, its main loop last, then the 19 SDK functions left. Hand C and hand cases with the tools as they
  were, except one checker fix for the very last function. 0 of 1,824 functions left; 4 are counted apart as having no C form.
- The main loop never returns. In an endless case the checker compares which of r8-r14 changed by the cut, so the cases gave r4-r14
  distinct entry values, ran the copy helper for real and raised the step limit. That left one register: the generated C passed a
  variable it never set to its calls; giving it the 0 the original holds there made the compiler keep the same registers.
- The compiler (SHC) gives each variable one saved register for the whole function, from r14 down, and keeps constants and global
  addresses it uses often in saved registers too. To match the original's set: fewer variables, reused as the original reuses them; a
  global reached through a small static function in the same file; the work moved into a static helper. Calls into the C's own code
  run as part of the C and are not compared. A `volatile` local or a named global did not stop the hoisting; `#pragma noregsave` is
  refused by the checker.
- Hand-written library code leaves saved registers changed (r14 in a strip walker, r8, r9 and r11 in the vertex lighting). A
  `#pragma inline_asm` setter at the end leaves them the same. `fsrra` went in as a raw word inside inline asm: the intrinsic and
  inline asm in one file do not assemble.
- Cases: `seq_reads` for a RAM frame counter an interrupt moves; a store-queue output address, where a real caller writes, so the
  checker makes no aliased copy with the output laid over the input; cases that return, so registers are compared at the return and not
  at a cut; `poke_stack` for a struct the callee fills; `same_trap` for `trapa #48`.
- Carried C again: Power Stone's strip walker as it was; Dreamcast Crazy Taxi's fatal trap adapted (on NAOMI only error 1 stops, the
  others trap and return).
- Coverage left short: the board upload (0c068068) runs 170 packets of a fixed delay, about 10M simulated instructions, so its cases
  cover the early exits only (186 of 265).
- The last two. FUN_0c0907c0 is a hand-written prologue that runs into the next function without returning: written as inline asm that
  jumps there. FUN_0c07e496 hands a callee a pointer to its local as a pushed fifth argument. Its fill was refused because the callee's
  address has three names and `equiv.py stack_fills` asked only the last. The checker now asks every name (`tests/test_equiv_stackfill_names.py`).
- Mistakes on the way, in order:
  - A count of the functions left read 16 from a pattern that missed lines; it was 20, 19 of them SDK.
  - The game code was reported at 100% while the main loop was still unproven.
  - SDK work was started before the game's code was done.
  - Tool changes were proposed after they had been ruled out, and it was argued that other games' main loops had not passed.
  - The last two functions were set aside as "needs a tool change" and "cannot be C". The first needed a name lookup, not the
    stack-argument change named; the second was written in C with inline asm.
  - A second opinion that no tool change was needed came from a direct simulator run that skipped that lookup; it was wrong.
  - Renaming the callee's aliases in six carried files was tried and reverted in full. It made kmiReqRestOfDMA differ with "r5
    handed on as it came in", which was false: the original loads r5, and the value it loads equalled the entry value. The checker now
    reruns the original with another entry value before taking a loaded register as handed on (`tests/test_equiv_passedon_own.py`).
  - A re-check during that state dropped three proven vertex functions from `tests/equivalent.txt` for the same reason; they are
    recorded again.
  - The pre-commit hook was run once on the broken state.

## Step 8: Build

### Code in a spare region of the cart (with Crazy Taxi, 2026-12-09)
- `layout.txt` names a spare region (0DFC0000-0E000000) and sets `relocate_overflow_to_spare 1`. `cbuild.py fit` then accepts
  code there (`tests/test_fit_spare.py`), and the cart script appends the spare block to the cart. Possible because the image is
  sent to a NetDIMM, which loads the extra block; off for every game without the line.
- `cbuild.py prep` read three unused assignments of Dreamcast addresses in carried C as calls into the middle of functions. They were
  removed, and both files checked equivalent again.
