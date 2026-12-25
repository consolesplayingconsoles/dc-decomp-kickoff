# Jet Set Radio

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Step 5: Incremental script-generated decomp

### Step 5: generated C from 83% to 95% of the functions, and the generator fixes on the way (2026-11-23 to 2026-11-24)
- State at the start: 740 functions left (83.1% done), 456,022 bytes left (41.9%), instruction coverage 32.3%. Another job shared the machine
  throughout, so every run used 2 workers at low priority.
- First fixes, from functions that already failed (each with its test, in the skill since):
  - a float constant that is NaN or infinity was written as a literal SHC cannot compile; it is now an integer constant read as a float
    (`tests/test_nanconst`);
  - a function returning its stack pointer kept a frame placeholder in its return line, filled only before that line was added
    (`tests/test_retframe`);
  - a jump table of 32-bit absolute addresses (`mova; mov.l @(r0,rX),r0; jmp @r0`) was not read as a switch, only the 16-bit offset form was:
    about 27 functions passed once it was (`tests/test_abstable`);
  - a callee taking one structure on the stack is padded to four words, and the checker compared all four, two of them the caller's frame
    leftovers; it now compares only the words the original reads, when that can be told (`tests/test_stackcap`).
- The size bands, one after another (400, 600, 1000, 2000, 5000 bytes): 358, 297, 228, 206 and 46 functions written Equivalent. At the end:
  202 functions left (95.4%), 82,890 bytes left (89.4%), coverage 60.7%.
- Draw timeouts: 44 functions timed out while their cases were drawn, 25 of them under 200 bytes. Size was not the cause. Drawing those 25
  again with three times the time was too slow to be worth it and was stopped; writing them by hand teaches more.
- By hand: 4 functions Equivalent (two of them small timeouts, two from the retcheck refusal below). Where `fuzzcases.py` kept nothing, cases
  written by hand for each branch took coverage from 40 to 70 of 70 instructions and from 167 to 198 of 201.
- What the hand work showed, and the fixes (tested in the game's copy of the tools first, then ported to the skill with their tests):
  - a loop walking a list from a table entry: the argument that picks the entry appears in the address only scaled (`a << 3`), and it was drawn
    as an address like any parameter in an address. The entry it picked lay past any filled memory, read 0, and the walk never met its end
    word: 178 of 179 drawn runs went to the step limit. A parameter only ever scaled in an address is now drawn as an index (`tests/test_listwalk`).
    On the ten remaining functions with such a parameter it paid little: 3 written Equivalent (one on 2 cases and 22% of its instructions),
    3 differ, and 4 of the 5 that had timed out timed out again. Not covered: the same table indexed by a call's result (three functions,
    still no cases);
  - the commit was refused by retcheck: one function returning a float in fr0 was declared `int`, and five `void` functions returned a value
    their callers read. The declarations tried after the original's register (`gen_pipe.variants`) and the retry after "differs only in the
    return value" both accepted any register that passed, and the check compares only the declared one. Both now try only the register the
    original returns in (`tests/test_returnreg`). Written again in the right register, two of them differed: their proof had rested on the
    wrong register; they were written by hand;
  - three of those five warnings, and functions missing from later runs, were scratch files of earlier runs: a run removed
    `gen_tmp*p<pid>.c` but its files carry a letter after the id, so every run left them, and a scratch file's functions count as defined.
    A run now removes its own scratch on exit, also when stopped, and the scratch of a process that is gone when it starts. A stopped run's
    pool no longer outlives it (it waited for busy workers and replaced killed ones) (`tests/test_scratch`).
- Where it ended: 199 functions left (82,406 bytes), taken on by hand in step 6.
- Draw timeouts are CPU time: two small functions (82 and 92 bytes) that call a nine-argument registration function timed out at the 60 s
  floor, and again at 240 s on a quiet machine (load 5); `diverge.py`, which has no limit, used 318 s of user CPU on the 82-byte one. At
  8 times the limit both were written and proved Equivalent (46 and 41 instructions, all of them). The all-functions retry had run at load 20-44
  and read many such draws as failures. The run now ends by printing a second pass for the functions that timed out, and only those
  (`secondpass.py`, `tests/test_gen_secondpass.py`).

### Step 5 again with the 3.0 tools: correct C that differed on a null pointer (2026-12-01)
- State at the start: the tools of the checker backlog synced in, functions being written again.
- What stopped it -> cause -> change: six functions differed with the generator's own C and cases, and passed at every instruction
  with hand cases holding real pointers -> a pointer drawn as 0, or a mocked allocator answering 0, made the code store at a low
  address; what it read back was 0 (the range is read-only) where the compiled C kept what it stored. The drawer keeps a case of a
  function that names hardware unless it reaches a 16 MB region the function never names, and the video registers and the null page
  are in the same one -> a case whose original writes into the boot ROM and flash range is dropped (`directed.rom_write`, asked by
  `gen_drv.original_runs` and `directed.acceptable`; `tests/test_drawromwrite`).
  - the six still differed on a rerun: with every drawn case dropped, the fallback for functions whose cases never end
    (`directed.rescue`) supplied its empty case, null pointer again, which no rule looked at -> a store through a null pointer is
    mended instead, the pointer given a block at its source (an argument, a call's answer), in the drawer, in `directed.repair` for a
    function that names hardware too, and for the fallback's cases. Read-only on the six with the skill's tools: each fallback case
    then ends with a real pointer and no write into that range.
  - nine functions were not drawn, every case at the step limit: a loop count taken from a word drawn as 0 wraps to 2^32. Repair
    followed a count back through `add #imm` only; two shapes were not mended: the count shifted right from the word (`shad` by -16,
    then `dt`), and a bound made `mov #-1,r0 / add r0,r2` before `cmp/hi` -> `directed.shifted_count`, and `provenance` follows
    `add Rm,Rn` / `sub Rm,Rn` for a count or a bound (`tests/test_repair_counts`). Read-only on the nine: repair finds a case that
    ends, in 51 to 88 instructions.
  - on the game's rerun 13 of those 15 were written and Equivalent; one timed out and was proven on its sibling's cases.
  - two functions were a bit off in one float: the original adds, then subtracts, then divides, and the C had the three in one
    expression. Compiled both ways on the game: `(a + b) - c` in one expression differs, the add as a statement of its own agrees; the
    division does not matter -> the reader keeps a sum or a difference that is added to or subtracted from as a statement of its own,
    and the folding pass leaves it (`gen_core.top_additive`, `tests/test_gen_fproductsum`).
  - a function passed at 84 of 217 instructions and then differed on a case `fuzzcases.py` added: taken for wrong C, it was the case.
    It poked a constant of the function's own literal pool, which changes the original only -> the tool kept its code ranges as
    `functions.txt` gives them (8C... here) and asked with the simulator's addresses (0C...), so nothing was ever code on a game
    linked at 8C (`fuzzcases.code_ranges`, `tests/test_fuzzcases_mirror`).
  - a pool from `casesearch.py` said 206 of 206 instructions where a draw with it reached 125: 39 of its 40 cases store through a
    null or small pointer and "finish" reading 0 back; a fourth function had been proven on 40 such cases -> `casesearch.py` keeps no
    such case (`tests/test_casesearch_null`).
  - `handcase.py` wrote its `gen_*` file with no lock while a generation was running -> it takes the generator's lock
    (`tests/test_handcase_lock`).
  - a draw of a 100-byte function took 68 s, 67 of them in the simulator's probe that runs a mocked callee for real when it is handed
    a pointer into the frame (557 probes). Not changed.
- Where it ended, and what is still open: made in the skill and tried read-only on the game's functions. A null pointer the code only
  reads through is not covered.

### Step 5: draws that failed the C on a pointer drawn as a number (2026-12-02)
- Ten functions the session reported, out of 21 drawn that day (before the redraw: 10 Equivalent, 7 not drawn, 2 DIFFERS, 2 crashed): six
  "the original does not finish on the cases" (FUN_8c2526b0, FUN_8c24e218, FUN_8c242544, FUN_8c252208, FUN_8c24d754, FUN_8c242050; each
  ran 330 to 645 s before giving up), two DIFFERS on the order of two loads (FUN_8c24d088, case 3: original 00400000, C 00400004;
  FUN_8c251f84, case 13: original 00400004, C 00400008 and then 00400000), and two that never drew (sprite_emit_2d, FUN_8c27d3dc): a
  NameError in step 5 when no round ran (`size` was defined inside the rounds loop, `__main__.py` line 359; `tests/test_gen_noround`). A
  seventh "does not finish", FUN_8c2737ca, was proven by hand (src/FUN_8c2737ca.c, 142 of 142 instructions).
- The cause in all eight draw failures: a parameter used as a base reached its addresses through variables (`R5 = a5; R9 = R9 + R5`, the address
  `(R9 + 0x0)`) or through a frame word it was stored in and read back from (`stk+4 = a4; t13 = stk+4`, a strip walked two bytes at a time),
  and the drawer looked only at a parameter named in an address or copied once. Drawn as a number, the loads went outside RAM, where every
  access is compared in order, or a strip length read 0 and a count went negative. The flat form's locals were also renamed into shared slots
  before drawing, so even the one-step rule found nothing.
- Fixed: `gen_drv.address_params` follows assignments and frame words from the addresses back to the parameters, and leaves out one that is
  scaled, masked or compared on the way (an index, a count, a flag); the names are read in the C as it was before the renaming
  (`c.draw_src`; `tests/test_drawbase`). The redraw in the Jet Set Radio repo (one function at a time): FUN_8c2526b0 Equivalent on 77
  cases, 155 of 156 instructions; FUN_8c24e218 Equivalent on 80 cases, 163 of 164; FUN_8c252208 Equivalent on 36 cases, 151 of 210;
  FUN_8c242544 still "the original does not finish" after 650 s.
- How the rest ended: all library functions. FUN_8c242544, FUN_8c24d754 and FUN_8c242050 were proven on hand cases (`handcase.py`,
  `sdk/kamui/gen_nu.c`, `gen_nw.c`, `gen_nv.c`); the two DIFFERS were written again and are Equivalent (`sdk/kamui/gen_nm.c`,
  `gen_nn.c`). The two that crashed have no C form: FUN_8c27d3dc reads r2, which it never writes, and sprite_emit_2d reads an entry
  register before anything writes it, both a register convention private to their callers; they are counted apart.

### Step 5: a routine inside another's listed range (2026-12-03)
- FUN_8c256b00 (listed 2616 bytes) reaches a call through a `bra` into a sibling routine at 8C2571B4, which functions.txt does not list:
  it lies inside FUN_8c256b00's range, after its `rts` and literal pool, and is run inline as part of it. Seen while tracing the library
  strip walkers' spills ([SDK evidence](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md), 2026-12-03). Not changed.

### Step 5: a test changed to fit a rule, and the trampolines regenerated (2026-12-04)
- An earlier session added a rule for pass-through trampolines (a routine that tests a pointer, then jumps through it with r4-r7 as they
  came) and, to make it pass, flipped `test_thunkargs` `test_a_callee_with_a_body_of_its_own_is_as_before` from EQUIVALENT to DIFFERS,
  then regenerated 94 functions with the rule and dropped 8. All of it was stashed in both repos.
- The test was restored as it was; with it, the rule's first form failed it: it also took routines that call (`jsr`) and return as
  pass-on trampolines. Rebuilt narrower: a routine that never calls, leaves by a jump and returns at most on another path
  (`gen_core.unresolved_thunk`), with a test of its own (`tests/test_gen_guardedthunk`: a guarded jump takes four arguments, a `jsr`
  runner does not). 13 tests pass, the restored one among them.
- `consistency.manual_names` missed a `/* manual: */` comment with declarations between it and the definition; fixed with
  `tests/test_manual` (it failed before). In JSR this changed the manual set: 67 functions left it (malloc among them), 66 joined it.
- Regenerated with the rule only the functions it changes: 25 trampolines (the `gdFs*` family, syMalloc, free) and malloc after the
  `manual_names` fix, all Equivalent, into `sdk/shinobi/gen_qv.c`, `sdk/runtime/gen_qw.c` and `gen_qx.c`. `remaining.py` 0 left; the
  pre-commit hook passes; 7227 functions.
- Of the earlier session's 46 functions first read as failed, 8 had failed (its new `passed_on`/`narrowed_call` checks); the rest had
  been regenerated as callers. Calling them all failed was wrong.

## Step 6: Experience-driven agentic decomp

### Step 6: hand-written functions from 199 left to none, and what the checker got wrong on the way (2026-11-25)
- State at the start: 199 functions left (82,406 bytes). State at the end: 0 of 5217 left, total test coverage 71.4%; 8 functions with
  no C form are counted apart, and 4 of the 5217 are inline assembly. Written by hand, in the session and by agents given one cause each.
- What stopped it -> cause -> change:
  - arguments of a call left over after a table jump were compared -> entry reads did not follow `braf` tables
    (`tests/test_entryreads_braf`); `div0u` counted as reading a register (`tests/test_entryreads_div0u`);
  - names starting with `_` were treated as ordinary calls for a game function so named -> older proofs, whose cases had been drawn with
    those calls running, no longer held -> reverted;
  - one function listed as proven was wrong: declared `int`, it returned a leftover address where the original returns a float in fr0 (the
    check compares only the declared register);
  - retcheck warned that a caller used a `void` result when the file only had its prototype (`tests/test_retcheck_prototype`);
  - a call was compared on four stack words when the callee reads one, through `@(r0,r15)` -> the stack word count follows an index set by
    `mov #k,r0` (`tests/test_stackwords_indexed`);
  - a 9-byte frame buffer differed on bytes 9 to 11 of its third word, which nobody writes -> words of a buffer are compared on the bytes
    either side stored (`tests/test_stackbuf_bytes`);
  - a runtime helper that runs for real clears and copies its locals through `memset` / `memcpy`, mocked, so it worked on stack leftovers
    -> a case may name callees to run on both sides, `"real": [...]` (`tests/test_realcallees`).
- Entries: three of `functions.txt` were fixed and re-split: one size 10 bytes short of its epilogue; one 4716-byte entry that is a
  40-byte table dispatcher and two functions of 3584 and 1716 bytes; one 4-byte "function" that is a table of integers (now `D`).
- Generated against hand: on the two split functions the generator wrote C called Equivalent that ran 13% and 27% of the instructions;
  it was not kept. Written by hand they ran 97% (1501 of 1546, 1200 cases) and 89% (696 of 786, 600 cases).
- A bare `rte` is C with `#pragma interrupt` (as on Virtua Tennis).
- Cache range routines (`ocbi` / `ocbp` / `ocbwb`; four of them): C with `_builtin_set_imask` and an `ocbi` wrapper agreed on ranges
  walked line by line and differed on large ones, where the original jumps into the uncached mirror of its own code and the check records
  a call out. Looking in the other games for the same bytes found them proven three ways: C that calls the original's fixed uncached
  address for large ranges (Crazy Taxi, Zombie Revenge, Power Stone 2), C whose large path only saves and restores the interrupt mask
  (Virtua Tennis), and the whole routine as inline assembly (Power Stone). Taken: inline assembly, the original words with its own
  addresses as labels, and `.ALIGN 4` plus a `nop` so the code sits 2 past a multiple of 4 as it did, for the pc-relative loads.
- The checker observes nothing for those four (the simulator runs the cache instructions as no-ops; small ranges only, 9 cases each,
  "nothing compared"). What shows them right: the compiled bytes equal the original's, 536 to 584 bytes each, and the 5 own addresses in
  each pool moved with the code.
- SHC rejects a definition named `_slow_strcmp1` (error 2020) under every signature tried; the same body compiles under another name. The
  function is `_c_strcmp1` in `functions.txt` and its two callers (both still Equivalent), as Power Stone and Power Stone 2 renamed theirs.
  A leading underscore keeps it running for real in the check.
- An interrupt entry stub (a nop slide, then a jump with a register left pushed) is now `D` in `functions.txt`, kept as words: the other
  games do not list it as a function.

### Step 6: a game function counted as having no C form, written by hand (2026-12-03)
- Seen while the native port was linked: FUN_8c1050a0 (384 bytes, game code) was one of the 6 functions stubbed, so the README's 100%
  was one function short. It had been counted apart as a custom convention: `classify.not_functions` reads the zeroing idiom
  `xor r1,r1` at 8C1050BC as a read of r1 before any write. Its entry is the plain one (r4-r6 in, r0 out).
- What it does: turns triangle strips into an index list with outlines. A triangle facing the view goes out twice (its indices, and
  the same plus an offset in reverse order) and marks its edges in a 32-word bit table; the others wait, then send out every marked
  edge as two triangles joining it to its copy at the offset.
- What has no C form is its callee, FUN_8c105220, reached with `bsr`: hand assembly that takes its arguments in r0-r2 and keeps the
  state in registers it shares with its caller (r7-r11, MACL, MACH, FPUL). The C does that work in place (a macro) and the cases run
  the callee for real (`"real": ["FUN_8c105220"]`), so the two sides are compared on what they write.
- EQUIVALENT on the first run: 60 hand cases (40 dev, 20 holdout; random strips, few vertices with shared edges, flat meshes with exact
  zero normals, a zero view vector, all 32 vertices), 192 of 192 instructions, in `src/FUN_8c1050a0.c`.
- The classifier was not changed: a looser reading of entry registers was judged risky without care. The gap is one line in
  `backlog/open.md`.

## Step 8: Build from C

### Step 8: the build from C refused routines that were never listed (2026-11-25 to 2026-11-26)
- State at the start: 5550 entries, 0 functions left to write. `make c` stopped: 85 addresses the C passes on were the entry of a routine
  `functions.txt` did not list, inside a piece the C replaces. They are routines only passed around as pointers (callbacks, task and
  state functions). The step 2 `missed.txt` had them (the 12 printed ones all as "function start; pointed to from ..."); the entry
  review used `missed_funcs.py --targets`, which lists only what code calls or jumps to.
- `boundaries.py --discover --values` found them: 1,171 candidates, most refused as data. What it got wrong here:
  - it does not follow jump-table arms, so an address loaded inside one was added by hand;
  - it cut the four inline-assembly cache routines at their own internal jump targets; those entries were taken out again;
  - it listed two `D` entries (the table of integers, the interrupt entry stub) as functions; the `F` lines were removed.
- One pass is not enough: the C written for a batch hands on further routines. The build's own test (`mbuild.unlisted_entries` over the
  values `passed_values` reads from `src/`, no build needed) was run after each batch until it found none: batches of 127, 23, 13, 14 and
  then chains of one to six, most of them a task's state functions, each handing on the next.
- Where it ended: 5767 entries, 217 more; 0 of 5434 functions left, total test coverage 71.6%; retcheck clean; the 81 addresses code
  calls or jumps to without an entry are all data. The first build of this state is the step 9 entry of 2026-11-26.
- Of the 217, the generator wrote 202. By hand, 15: its draw timeouts (small task set-up functions that copy a table to the frame, quick
  by hand), a 15-state and a 24-state task it could not read, and ones that differed. Two were proven only by matching what the original
  leaves behind: one stores the address of a frame table in its object (the frame was padded to the original's size), one calls through a
  table with three registers still holding addresses (passed as arguments).
- -> the skill: a note in `template/AGENTS.md` to run the discover step for pointer-only routines in step 2.

### Step 8: C for the added routines that called into nothing, and two entries that were no routines (2026-11-29 to 2026-11-30)
- State at the start: C being written for the routines added by the discovery of unlisted ones.
- What stopped it, in the order met:
  - the C of two cache routines called an uncached address and had nothing after it -> a jump to the function's own label with the
    uncached bits set was read as a call out -> the generator reads it as a goto and the checker runs on through it
    (`gen_core.own_jump`, `sh4sim.go`, `tests/test_mirrorjmp`);
  - one of the two was drawn as returning a value it does not have -> a pool between the last `bra` and `rts` was read as
    instructions -> `retcheck.instructions` (`tests/test_retcheck_pool`);
  - two `D` entries became functions that are none -> a table of numbers read as `rts` with no instruction in its slot, and an
    interrupt entry stub -> both are refused (`boundaries.not_code`, `tests/test_boundaries_notcode`);
  - a function's C called into its own jump table -> a switch bounded on both sides was read as 23 entries when it has 10 ->
    `shdis._limit` (`tests/test_switchwalk` TestTwoBounds).
- Where it ended, and what is still open: both cache routines Equivalent, 76 of 76 instructions, 36 cases; the check does not see
  that their C runs from cached memory. The switch function is Equivalent on 30 cases that run only 64 of its 490 instructions.

### Step 8: the build at 100%, compared with the last one (2026-12-03)
- State at the start: 0 of 7,226 functions left, the library's C moved to `sdk/` (`sdk_place.py --fix`), the 2026-12-02 build kept with
  its checksums. `make c`: 429 C files, 282 from the cache; every branch and pool read keeps its distance; `game.bin` 3,074,048 bytes
  (the original 3,082,976), the same size as the last build.
- Compared with it: 26 bytes, 14 instructions in 8 game functions, each at the same address in both. Every one is a register the old
  build copied before a call where the new one loads the value: 12 copies of a register set to 0 earlier in the function (`mov r13,r6`
  against `mov #0,r6`; r12, r8 and r5 alike) and 2 of r11, set from r14, against r14 itself. The same values: no game code changed.
- Cause: the eight are in six files that lost an unused `#pragma inline_asm(iaOcbi)` helper when the library's C moved out; their C
  is otherwise identical, and SHC allocates the rest of a file's registers differently once the pragma is gone.
- A first reading mapped the differing bytes to functions by the original's addresses (functions.txt) and named the wrong functions:
  the build places the C elsewhere; the build's own `game.map` names them.

## Step 9: Runtime repairs

### Step 9: from a first build that quit to the BIOS at "Now Loading" to the next loading screen (2026-11-26)
- State at the start: all 5434 functions with C, no build from C yet.
- Build stops on the way, in the order met:
  - a pointer into a C function's piece needed a running copy of a group with parts without C -> data after 95 C functions was part of
    their pieces and library code read it -> `D` entries where each piece's data starts (126: splitting exposes data pointing into other
    data, two more passes), `functions.txt` only;
  - `make c` opened a `symbols.txt` the repo never had -> `cbuild.py` skips a missing one and the template ships it (`tests/test_namedaddr`).
- The first disc: licence screen, the game's loading screen, then the BIOS menu, in the user's emulator.
- Cause: `jtSndLibInit`, the sound start-up, called `gdFsChangeDir()` with nothing. The routine is 6 bytes that set r5 and jump to the
  library's directory load with r4 as it came; counted as taking no argument, so the C dropped the directory name and the check compared
  none. It returned -8 and the game called its own exit routine. This is the class of "file opens that passed nothing" (Zombie Revenge,
  2026-11-15) and of the table-jump trampolines (Crazy Taxi and Virtua Tennis, 2026-11-01): met again because the earlier fixes were in
  each game's trampolines.
- Fix, no tool changed: the game thunks over `syFree` and two other routines take and forward their arguments, after which the check
  failed 35 generated callers that had dropped them (`gen_equiv --regen` wrote all 35 again, proven); the callers of library routines with
  no C (`gdFsChangeDir`, `syFree`, one thunk) were given the original's arguments by hand. The next build passed the sound start-up and
  reached the following loading screen.
- How it was traced, and what cost time (a debug Flycast, no input needed):
  - its log showed no reset or fatal line;
  - the BIOS menu runs from the same addresses as the game and loads its own program at 8C010000, so the build's map names BIOS code as
    game functions: forty samples read as "in the game" were the BIOS. Check memory against the built image, or the vector base and
    stack, before naming anything;
  - frames dumped from video memory (`rend.EmulateFramebuffer` on the command line) showed where it left: licence screen, "Now Loading",
    menu; the game lived about 3 s;
  - breakpoints placed before the game was loaded were overwritten; one on an address the BIOS also runs stopped there for ever and
    spoiled the others; sampling every 5 ms left the emulated CPU too little time to reach the game;
  - what named the cause: the reset routine's registers still held the address of the game's exit routine, one breakpoint on it gave the
    caller, and the error code was still in r4.
- The next build hung at the anti-graffiti warning, in a search routine's own "id not found" loop, with an address as the id. One-line
  record getters hand their r4 to the search and were written `(void)`, so their callers passed no id. All were Equivalent: the checker's
  stand-in calls leave r4-r7 as they were, so a value an earlier call was given still shows at the next one. The getters took the id and
  the 37 calls in seven functions were given the original's by hand. The build after that got further and restarted.

### Step 9: looking at a restart at a loading screen, and the debug script moved into the skill (2026-11-26)
Movable build from C, a debug Flycast, no input.
- The emulator's log said `System reset requested`. Frames dumped from video memory placed it at the loading screen after the
  anti-graffiti warning.
- Breakpoints: 13 hits in 3 s on an `8C` address, none on the same place given as `0C`, with the recompiler on and off. The script
  compared the CPU's `8C` program counter with the `0C` address it was given, so each earlier "0 hits" said nothing.
- A breakpoint set while the file was still loading was overwritten: the memory check used had read an early part of the image.
- The reset register's write and its key value are not in the game. The BIOS has them, and the boot ROM's start code branches there
  when the CPU's exception code is not a power-on (read from the ROM's bytes).
- Pointer scan of the built data and kept code against the original: 32,569 moved correctly, no stale one.
- Two of the 126 `D` entries added at step 8 were functions; their built bytes matched the original apart from moved addresses.
- A new stop condition, the vector base leaving the game's, kept the last 60 states before the reset, in a texture load; counted with
  breakpoints, that load had returned.
- One breakpoint on each of 5,766 functions, each taken out at its first hit: 1,120 first calls logged in order, the last about a
  second before the reset. 80 s and 653 calls were too short; 260 s reached it.
- Dense sampling with the boot ROM as the range to stop on saw no stop there, in two runs.

### Step 9: a restart traced to two generator bugs around a table switch (2026-11-26)
- One breakpoint on the table call showed a target of 0; the pointer came from a loaded file whose offset table had never been turned
  into pointers (160 of 160 entries read from a RAM snapshot). The function that converts it was generated C, Equivalent on 6 + 6
  cases.
- Bug 1: the register liveness pass was not given the edges of a table of addresses (`jmp @r0`), so a value read only in an arm was never
  written back (`tests/test_abstable`, `tests/test_jmplive`).
- Bug 2: the pass that shares one variable between registers read only a `goto` at the end of a line, none on a switch line, so two
  registers live together took one name (`tests/test_abstable`).
- After both, the function written again is Equivalent on 249 of 266 instructions with four hand cases holding a real-shaped file. The
  regeneration before the second fix was Equivalent on 13 of 263 instructions with random cases, and DIFFERS on the hand cases.

### Step 9: a hang on the title screen, from a copy the generator removed (2026-11-30)
- State at the start: all functions done; the build from C hangs on its title screen.
- What stopped it, in the order met:
  - no way to see what led to the hang -> the debug Flycast could not stop on a value -> `monitor limit <address> <value>` in our
    fork and a `limit` command in the script (`tests/test_flycast_gdb`);
  - a loop that never ends, fed by NaN coordinates -> five stops, each one step further back, reached a function whose C was wrong
    -> its last generator pass, `merge_copies`, removed a copy inside an `if` in a loop -> a copy inside a block entered after the
    source's first use is left (`tests/test_rewrites`);
  - the wrong C had passed as Equivalent -> its 12 cases ran 157 of 389 instructions -> one case added by hand, on which the old C
    DIFFERS; no change in the skill.
- Where it ended, and what is still open: the function written again is Equivalent, 13 cases, 373 of 389 instructions; the next
  build boots and plays in the emulator (2026-12-01, below). Which other functions lost a copy to the same pass is not known.

### Step 9: loading screen that never ends on the console, found through the serial payload (2026-12-01)
- State at the start: the build from C boots and plays in the emulator; on the console it stops on the loading screen (the spinner moves, no
  sound). The build carries the serial payload (`SERIAL_DEBUG=1`), which answers a read of RAM over the cable while the game runs.
- What stopped it, in the order met: symptom -> cause -> change:
  - the main loop was healthy and drew every frame; the task list was the same on two runs -> a script-runner task waits for a file read
    that never starts, and the task that created it and that must remove it reads as zeros -> no task points to it any more, so the
    task waiting on it waits for ever;
  - the zeroed task's block, its allocator header and the block's free-list header all read as they were before the task was allocated
    (the block carved from the tail of a freed, larger one; the larger one's header still said whole), while the task table and the
    child's parent pointer still held it -> lost writes, not a delete (a delete clears the table entry) -> a cache discard that threw away
    data not yet written back, which the emulator does not model;
  - every cache-discard instruction in the original was listed with its callers -> the loader the stuck task runs discards the buffer's
    cache lines before the read, and its C called the discard routine with no arguments in both branches: the original loads the buffer
    and its size into r4 and r5, the compiled C left them as the write-back routine before it had left them -> the C passes both (hand
    fix, marked `manual`); four hand cases reach the two calls (404 of 840 instructions, the other 436 are not run);
  - the check had passed the old C on 52 cases, and still passes it -> the mocked write-back returns r4 and r5 untouched, so the leftover
    registers held the very values the discard needed; the real routine changes them. Comparing which argument registers the function
    assigned before each call (not their values) showed the difference in all four cases that reach it: old C none assigned, fixed C
    both, the original both. Nothing in the skill changed.
- What was tried and was wrong, so nobody repeats it: a task-creation routine and a file fix-up loop were each read as wrong C and were
  not (the second was a misread of one operand; the built code and the original agree); a survey run on the loader writes the same two
  calls with no arguments, so regenerating does not mend it.
- Where it ended: the build with the fix is playable on the console (operator's test, 2026-12-01).

### Step 9: a sound slot taken twice, from a call moved past a read of its buffer (2026-12-02)
- On the console the game froze mid-play with the cable on. With the serial payload (22,408 frames; six identical reads of the saved
  block at 8C00F034: VBR, GBR, PR 8C04A18E, SPC 8C29F5D0): the main thread stopped at sdMidiStop+0x2C (`mov.l @(r0,r5),r2`, r0 = 0x68),
  called from FUN_8c0b23e8+0x104, with the handle r4 = r5 = FFFFFFFF, so the read was at 0x67 and retried forever. In the saved registers
  r11 = 8C43AE20 (the owner being stopped), r12 = 8C3D38E0 (the new object) and r13 = 0x150: FUN_8c0b23e8 case 15, taking the slot at +0x10
  of the slot table (8C2CC628 in the build; the data region is built 0x22C0 below the original). The old owner's +0x14C, +0x150 and +0x154
  were all 0; the new object's +0x150 was 8C2CC638, the table's slot +0x10, whose owner is the new object (slot +0x08: 8C3D06A0). Its sound
  record 8C1D3FF8 has type 1 and selector 0xF. So a slot owner whose +0x150 was 0 was stopped through a null pointer. How it came to have
  lost its slot pointer while still named by the slot is read from the C (FUN_8c0e79d4 sends an object to acquire a slot again when its
  status, FUN_8c0e8404, says so), not seen on the console; no object was seen owning two slots.
- Compared with their originals, and matching: FUN_8c0b23e8 (cases 15 and 17 and the stop path), FUN_8c0b291c, FUN_8c0e7ef0, FUN_8c0e7760,
  FUN_8c0e8bc8, FUN_8c0e8c04, FUN_8c0e7840/44/48, FUN_8c0e7f10, FUN_8c0e7d3c, FUN_8c0b1eb8, FUN_8c0b1fdc, FUN_8c0b2238, FUN_8c0b234c,
  _jtSndActSeSet, FUN_8c0b40ac, FUN_8c0b4228, FUN_8c0b408c, _jtActionGetFreeID, and the handler pointers in the build. FUN_8c0e8404 was the
  one that differed. A first pass read the original addresses, not the build's, and took a GD-ROM directory listing for an overwrite of
  the sound table; the build's data sits 0x22C0 lower.
- FUN_8c0e8404 (generated, Equivalent), the MIDI branch: the original calls `sdMidiGetStat(id, sp)` and then reads the status at sp + 24
  (`jsr / mov r15,r5 / mov.l @(24,r15),r3 / mov.l r0,@r2`). The C read it first: `t19 = *(stk + 24); *0x8C2CBA78 = sdMidiGetStat(..)`.
  The generator wrote the call where the original makes it, `int t18 = sdMidiGetStat(..);`, and `gen_drv.inline_single` then folded t18
  into the store two lines down, past the load. Its rule kept a value that reads memory from crossing a store or a call, and never a call
  from crossing a load. Fixed: a call moves past no line that reads memory (`tests/test_inline_callload`).
- Why the check passed: the mock does fill the buffer (every case writes 28 or 32 bytes through r5, and 31 of 36 change their result with
  the word at +24), but no case reaches the MIDI branch: the drawn word that selects it was a number, the repair gave its pointer a zeroed
  block, so it read 0 (the sound branch) in every case; 43 of 141 instructions run. `gen_equiv --direct` on the same cases reaches it (3
  cases calling sdMidiGetStat, 117 of 141 instructions) but is not part of step 5. The cause in the drawer: the repair pointed the bad word
  at a fresh block (0x0CF00000, unwritten, read as zeros) and the drawer gave that pointer to every later case (`gen_drv.mend`, LEARNED), so
  all 160 read the same 0. Fixed: a later case given a pointer into a repair block gets that block filled with words drawn from its own
  memory, and the empty block only if it fails on them (`gen_drv.block_fill`, `tests/test_learned_block`). Drawn again: 3 of 36 cases call
  sdMidiGetStat, 124 of 141 instructions. Regenerated with both fixes (`src/gen_np.c`, 2026-12-03): the call, then the read of its status.
  The build with it is the one of 2026-12-03 (step 8); not yet tried on the console.

## Decomp-based project A: Native port

### Decomp-based project A: from a crash in the sound start-up to the drive that reads nothing (2026-12-04)
- First run, in the container (headless, `--network none`): a fault in `syG2DmaOpen`, which read 0 at 8C2AF408. The table there is set by
  `syG2SysInit`, which the game's `syHwInit2` calls on the console; the port's host `syHwInit2` (`port/runtime/game.c`) did not. It now
  calls `syChainInit` and then `syG2SysInit` (JSR's `game.c` only).
- Next: every `gdFs` call returned 0 and the game left through `sbExitSystem`, faulting in `syHwFinish` at 0xF4000000. `gdFsInitOvl` had no
  C and was stubbed. The build's fallback for routines with no C takes SDK source from `build/sdk-source/work/tN`: Sonic Adventure's and
  Sonic Adventure 2's decomp trees had been staged there as if they were a leaked SDK, one folder per game. `sdk-source/<fn>.c` records
  only a file's base name, and the container's walk met the Sonic Adventure tree's `shinobi/gdfsif.c` (which never compiled) before the
  Sonic Adventure 2 one that had been verified. Two errors: a decomp is not an SDK source, and the per-game folders gave the pick a choice.
- The whole gap was 13 functions with no C that are not hardware: gdFsClose, gdFsStopRd, gdFsInitOvl, mpdrv_check_port,
  mpdrv_set_bwrite_ns, mpdrv_set_setcond_ns, ovLibClose, pdExecPeripheralServer, buFbrEndFiber, syRtcDateToCount, syRtcGetCountForce,
  syFree, sySqInit. Written by hand from the disassembly, one `/* manual: */` file each in `sdk/shinobi/`, no other decomp's code taken,
  and proven with hand cases (dev and holdout): all 13 Equivalent, every instruction run except syRtcGetCountForce's `return -1` that the
  original cannot reach (52 of 54).
- Three needed the original's register use to pass, not only its behaviour: sySqInit's last entry is the polygon FIFO loop's ninth page
  (the original saves the entry's address on the stack before the call; a constant address did not); gdFsStopRd's masked check is a loop
  (the original keeps -13 and 3 in registers before it, and -13 is in r5 at the abort call) and one `waited` variable serves both waits
  (so the elapsed count is in r4 and the limit in r5 at the server call). A holdout case for each path the first cases missed (the
  busy check in the wait, the request ended or taken during the last wait) brought gdFsStopRd to 150 of 150.
- Build: 1105 files, 0 failed; 2 console functions stubbed (`_fmtout`, `late_DrawSprite2D`), nothing from the SDK fallback.
- Run: the same exit, now from the sound start-up: `jtSndLibInit` > `FUN_8c0b1c2c` > `FUN_8c0b1b78` > `FUN_8c0b2098` (the game's error exit)
  > `sbExitSystem` > `syHwFinish`. Under gdb: `gdFsOpen("manatee.drv")` returned no handle; the code goes on to `gdFsGetStat` on it, which
  answers -10, and exits there (`gen_ck.c:385`). In 60 s it opened `1ST_READ.BIN` 1828 times, `manatee.drv` 522 and `yomikomichu_e.PVR`
  520, none with success.
- Cause: `gdFsOpen` is a trampoline through the table at 8C2AF3D8 (set by `gdFsInitOvl`) into the library's own GD-ROM file system, which
  asks the drive (the boot ROM's vector at 8C0000BC) through a table of 20 calls at 8C2A6E78 (+4 the read: commands 16 PIO, 17 DMA; +56
  the table of contents, command 19; +16 the status). The port's `bios.c` answers as an idle drive with every command complete and no
  data: the runtime was written for games that read through ADXF, which `files.c` serves from the data folder; Jet Set Radio also reads
  through gdFs directly.
- Method, what cost runs: gdb was started with one signal passed at a time (SIG35, then SIGSEGV) when the Crazy Taxi entries already give
  the list (`handle SIGSEGV SIGBUS SIGALRM SIGUSR1 SIG34 SIG35 SIG36 nostop noprint pass`) and the exit-routine break; commands given to
  `gdb -batch -ex "commands ..."` with newlines are read from standard input, not from the argument, so the breakpoint printed nothing
  (a script file with `-x` works); Docker Desktop does not share the scratch folder under `/private/tmp`, so the script went under
  `build/`.

### Decomp-based project A: a black screen from the runtime drawing an empty polygon buffer (2026-12-04)
- The game ran with a black screen. With `PORT_DEBUG_PVR=1` every render reported 0 polygons, while the list inits named two buffers in
  turn (`14C180`, `54C180`). From gdb on the running port (`bufs[]` and the registers printed, then detached): those two held 3 polygons
  each; two more buffers from the game's start-up (`0C0000`, `4C0000`, one list init each) were still kept, empty; `PARAM_BASE` was 0.
- `pvr_start_render` (`port/runtime/pvr.c`) draws the buffer whose base is the nearest at or above `PARAM_BASE`. That rule is not the
  hardware's: it was written from Power Stone 2's layout (its polygons 0x10B100 above the render's base) and carried unchanged to Crazy
  Taxi and Virtua Tennis, where no older buffer is left behind. Jet Set Radio has the same Kamui as Crazy Taxi and Zombie Revenge (its
  routines have the same sizes) but sets it up twice, so the empty `0C0000` was the nearest and was drawn every frame.
- No rule that holds for every game is known, so the default stays and is documented as one. `game.h` takes an optional
  `GAME_TA_ISP_OFFSET`, the distance from `PARAM_BASE` to the buffer the game fills; Jet Set Radio's is 0x14C180. With it the port shows
  the "Presented by SEGA" screen (frame 300) and the CRI screen (frames 600, 900). `PROMPT_setup.md` and `PROMPT_boot.md` say how to tell
  and how to get the value.
- Method, what cost runs: runs were reported by their frame counts while the screenshots were black. A stall later in the run (no frame
  ended, the game still running its tasks) was looked at first; the render log would have shown the 0 polygons from the first frame.

### Decomp-based project A: the logos' textures on every surface, then a fault at the first animated model (2026-12-05)
- After the logo screens the port drew the attract demo with the SEGA and CRI logo images on every surface. In a whole run the game
  made 9 texture transfers, all for the logo screens, and the runtime decoded 7 textures, none after the first minute, while the
  game went on reading the disc: the demo's textures were never loaded.
- The library keeps loaded textures in a cache searched by each texture's global index. The loader for a texture held in memory
  (`8C27946C`, 1,716 bytes, C written by hand in `sdk/kamui/`) has three paths. On the third (a list entry with neither index flag)
  the original passes the address of its index variable to the header reader (`mov r15,r5` before the call; the header reader
  stores the texture's global index through it) and compares that variable with -1 right after. The hand C passed a scratch array
  on all three paths and never set the index on this one, so the cache was searched with whatever the stack held: on the host every
  demo texture was taken for one already loaded. The function was recorded Equivalent on 600 hand cases. With the address of the
  index passed on that path it is Equivalent on the same 600, the run decodes 129 textures, and the screen after the logos (the
  graffiti notice) is drawn with its own art.
- Next stop, between frames 900 and 1,200: a read at `8DDC8750`, past the console's memory, in `njTranslateEx`, called from the
  routine that walks an animated model's nodes with a table pointer plus 12 times the frame. Stopped there with gdb (a preloaded
  `write` paused the process at the runtime's fault line; gdb attached once): the frame was 1,649,761, the table pointer good.
- The frame is set as `(frames - 1) * rand() / 32768`. The game's `rand` (`8C013A3C`) answers 0 to 32,767; the port's calls reached
  glibc's, which answers up to 2,147,483,647. The build renamed a game definition named like a host library function to
  `game_<name>` inside the compiled objects, and found which names to rename from the objects' own definitions. With objects kept
  from an earlier build the definition was already `game_rand`, no `rand` was found to rename, and each file compiled since then
  kept its call to `rand`: about 40 objects called glibc's `rand`, 2 the game's; `memset`, `strcat` and `strncmp` the same.
- The rename is now made once in the repo, at the port's setup, in the game's own files (`libc_names.py` lists the functions;
  Jet Set Radio: 11, `memcpy memset modff rand sprintf strcat strlen strncmp strncpy malloc free`, 1,103 uses in 377 files), and the
  build no longer edits names in objects. Two tools know library functions by name and take `game_<name>` as `<name>`: the
  generator's printf-like callees (`sprintf`: 23 files call it) and `sdk_place.py`'s C library list.
- With both fixes the port runs 90 s without a fault: the title screen over the street with its pedestrians animated (frame
  1,200) and the bus terminal with "PRESS START BUTTON" (frame 1,500), in their own textures.
- Method, what cost runs: the wrong textures were seen in the first screenshots of the demo and set aside while a later stall was
  chased with repeated runs; counting the texture transfers in one run's log showed the demo loaded nothing.

### Decomp-based project A: shared console RAM above the Mac page zero (2026-12-23)
- The Apple silicon port stored pointers in 32-bit words. Its 64-bit executable reserved the lowest 4 GiB and the shared cache occupied part of the next address range.
- Two host banks kept the console address in the low word. The runner reserved each range before mapping the same backing file into three RAM windows. A hint alone could place a view elsewhere.
- The Mac template now has this mapping in isolation. `tests/c/test_mac_memory.c` checks two synthetic mirrors in both directions, including after closing the file, and checks that a second reservation leaves the first intact. The game compiler and runner remain outside the template.

### Decomp-based project A: shared runtime access to translated RAM (2026-12-24)
- After the standalone mapper, synthetic tests only. The boot logger faulted reading the original low addresses and the
  interpreter returned those addresses even after folding mirrors. The shared runtime now uses `guest_addr` at data
  accesses. The C tests use the host page size and the Mac mapper on Apple silicon (`test_boot`, `test_interp`).
- Two host pointers passed through console words. The file reader now recovers a handle by its offset in the host table
  and the memory card keeps a local file name as a host pointer (`test_files`, `test_vmu`).
- On x86-64 Linux, `test_platform` also faulted on the unchanged branch. A position-independent executable placed the
  controller record above 4 GiB. The test checks both pointers and links without PIE as the Linux port does.
- All 20 C tests passed on x86-64 Linux. On Apple silicon 18 passed, including the interrupt tests. Both Linux platform
  tests and the interpreter still need x86 instructions or headers. No game was built.
