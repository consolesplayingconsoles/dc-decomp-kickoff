# Power Stone 2

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Step 3: Asset mapping

### The `recordparts` rule: a skeleton stored in the model file (2026-11-22)
A fighter's file is a container (a table of (offset, size) pairs, then segments); its model segments carry a 60-byte record table, one record per
bone (a part's offset, the parent index, the bone's three floats), found from two header words. The same skeleton, bone for bone, is kept in the
executable in the predecessor game (where `fileparts` reads it), so the tables are stored where each game's loader finds them. `recordparts`
reads them from the model file. Tested on synthetic containers (`tests/test_recordparts.py`).

## Step 7: Code size reduction

### Step 8: a C image 376 KB over the limit, and what brought it down (2026-11-23 to 2026-11-24)
- State at the start: every check of the build from C passes except the fit: the image ends 376,256 bytes past the `fixed` address. The C was
  generated with the skill at v2.0 and never shrunk. The rule held throughout: the whole game from C, no function left as original assembly, no
  buffer or heap made smaller; only smaller C.
- The measure first: `sizes.py` compiled every file under one scratch name, so with several workers half the files failed and their functions had no
  size. Each compile now has its own name and removes its files (`tests/test_sizes_stem`).
- `trimdata 1` (data copies cut to the runs the C reads): 376,256 to 290,208 over.
- The shrink passes on the generated C (`shrink.py --passes`): about 1% of the excess per batch; 200 functions in 28 units gave about 1 KB. On C of
  this age the passes do not find their shapes: the waste is in the structure, not in the statements.
- Hand versions of the 19 heaviest functions: 290,208 to 193,184 over. Their generated C compiled to 2 to 8 times the original (13,216 bytes for a
  1,686-byte function; 7,050 for 1,554, by hand 1,514). The same causes came back in nearly all of them, in this order of bytes:
  - a block that several paths reach, written once per path: the body of the next `case` copied into the arm that falls into it, a tail shared by
    all the arms of a switch copied into each, an exit call written at every place that jumps to it (up to 12 copies of one block);
  - arms that differ only in constants, written out in full;
  - a result threaded through every exit of a function whose callers never read it;
  - a signed remainder by a power of two written as its five-line sign sequence (28 times in one function, 752 bytes);
  - one `register` temporary per intermediate value (200 in one function), and fields of one global block each read by absolute address where the
    original keeps the block's address in a register;
  - a tail jump to another listed function written as that function's body.
- Coverage, the lesson of the hand work: the checker calls a function Equivalent whatever its cases ran. Several of the 19 had case files that ran
  0 instructions of the function; one such "Equivalent" C had a wrong store index that no case had reached. The first hand draft passed at 12% of
  the instructions with two errors in it (an inverted compare, a float constant read wrong); cases reaching 98% found both. Rule added to the
  skill and each game's `AGENTS.md`: hand-written C and the output of a shrink pass are accepted only at 70-80% of the function's instructions or
  more. It is not asked of C the generator writes again. To get there: `fuzzcases.py` at its default 300 rounds kept nothing on any of them; 3,000
  rounds over several seeds took most from under 20% to 60-90%; the last branches (an exact compare constant, one call result in a sequence) took
  hand-written cases. `casesearch.py` was the best tool on one function and far behind on the others.
- A device region is compared on the order of its reads: moving two reads of an object into locals made the compiler load them in another order and
  the proof failed, on C that computed the same values.
- From the hand work to the generator (each with its test, written first, tried in a scratch copy before the game's tree):
  - a block reached by several paths is written once, with a budget and a check that undoes the sharing when it is not safe
    (`tests/test_gen_fallthrough`, `tests/test_gen_sharebudget`);
  - the last passes run on what the generator writes (`tests/test_gen_lastpasses`); the signed remainder is folded (`tests/test_rewrites_smod`);
    an unread result is dropped (`tests/test_rewrites_voidret`); calls through a cast get a prototype (`tests/test_rewrites_castcalls`); the frame is kept as locals only when that is smaller (`GEN_FRAME=gate`, `tests/test_gen_framegate`);
  - a tail jump passes the argument registers the named callee reads (`tests/test_gen_tailpass`); a register set in a delay slot counts as set
    (`tests/test_gen_slotargs`); a leftover argument register is passed as it stands (`tests/test_gen_leftover`); a comment among the frame's
    declarations no longer breaks them (`tests/test_frame`);
  - `boundaries.py --discover` lists entries the listed code jumps into (`tests/test_boundaries_discover`): four more hidden functions here.
- Writing functions again with that generator (`shrink.py NAME ...`: kept only when smaller and still proven):
  - 59 functions, 32,814 bytes by the tool's measure; with the hidden functions the build went from 193,184 to 152,992 over;
  - a scan for repeated blocks (windows of 8 lines, temporaries renamed) found them in 4,163 functions, estimated at 133 KB for exact repeats and
    171 KB counting repeats that differ in constants. The 882 with the highest estimate, run unattended in 8.5 hours as one process at the lowest
    priority: 644 smaller, 68,306 bytes, a little over half of their excess over the original. Each batch of 25 gave less than the one before
    (6,892 bytes for the first, under 500 for the last);
  - functions with no repeated block, by excess over the original: the first 25 gave 3,192 bytes, the next 18 about 400. Stopped there.
- Also found on the way: a function whose proven C called a variable-argument routine 18 times without the arguments the original puts on the
  stack; the C was corrected.
- What cost time and is not a tool matter: a pass under trial was run over the whole tree and had to be taken out again; "100 functions" was read as
  the units that hold them (thousands of functions). A trial runs in a scratch copy, and a count of functions bounds the run.
- Open when this was written: about 81 KB still over. Not handled by the generator: a `case` that falls into the next as a real fall-through,
  arms that differ only in constants (about 38 KB by the scan), loops. About 7% of the functions cannot be measured alone because a call's argument
  count disagrees with the unit's prototype. The unread-result pass inside `shrink.py` loses prototypes and is kept out of its pass list. Two
  functions have a wrong size in `functions.txt`; one is too slow to prove and was skipped; one still differs.

### Step 8: what a day of studies and passes gave against 79 KB, and what was measured wrong (2026-11-24)
- State at the start: two builds confirmed the estimate of the entry above, 79,328 and then 79,008 bytes over the limit.
- Measured wrong for most of the day: the layout keeps everything past the game's own code (the drawing library, the SDK, the runtime, the data)
  as the original bytes, so C for those functions is never in the console image. The repo files that C under `src/` beside the game's, and in
  32 generated files the two are mixed (175 library functions; the build drops them from its own copy before compiling). Every tool that walks
  `src/` (the size table, the shrink candidates, the regeneration queue) took them for game code: 121 KB of the 449 KB of excess counted was
  library, a pass's gain was counted where it could not help (1,000 of 1,700 bytes), and four hand rewrites were started on library functions.
  The 175 were moved to the library folders with `sdk_place.py`, adapted there to that repo's tree. A size or shrink tool should take its
  functions from what the console build compiles, not from the folder.
- Library code hiding in the game's own range: none. Every game function of 24 bytes or more, addresses masked, against all functions of seven
  games by other studios: 2 matches of 28 bytes. Against the SDK's compiled libraries, all releases: 1,854 of the 3,384 kept functions are the
  libraries' own bytes (1,556 exact, 298 after the linker's changes), none below the line. The sibling name comparison, never run on this repo,
  proposed 146 names, all in the library.
- A stricter checker and old passes: six functions that stood as Equivalent failed on a call's arguments when their files were checked again (a
  kept proof key had held their old passes); regenerated, they pass. Two library drawing functions fail on the order of reads from a device
  region: two dead words the original's paired float loads take along, seen only when a case points the vertices there.
- Passes built from the studies below, each with its test, and what they gave on this game:
  - `fold_imask` (`tests/test_rewrites_imask`): 148 bytes in a trial of 5 units;
  - `early_returns` (`tests/test_rewrites_earlyret`): 248 bytes in 86 functions, 59 of them not smaller: 3 bytes a function, not the 20 the
    library sample suggested;
  - the loop exit that stays in the enclosing loop (`tests/test_gen_loopexitjoin`): one function 1,048 to 488 bytes; it changed 1 of the 60
    functions with the most copies;
  - `order_registers` (`tests/test_rewrites_regorder`): 18 functions, 1,700 bytes over 134 units, all of it in about ten large functions
    (300 bytes each); 277 other functions it reordered did not change size;
  - `drop_unused_locals` (`tests/test_rewrites_unused`): 4,633 such declarations in 714 game functions, 124 bytes in a trial of 20 units once
    the order pass had run (it had already put them last).
- Tried and taken out: a call through a pointer passes seven words of the frame in case its target reads stack arguments (30 bytes a call, 600
  of one function's 996 excess bytes). Passing only what a function whose address is kept as data reads did not help: over 2,000 functions have
  their address stored, hundreds of them read stack words, so the answer stayed seven.
- Measured by small compiles: two arms that end in the same calls compile to the same bytes as the calls written once (54 and 54); a copied
  tail in an if chain costs 4 bytes over a real fall-through and a flag costs 12 more, so a repeated straight tail is not waste and the count
  of repeated blocks overstated the gain. The compiler writes a `bsr` for a callee in the same file; the original has 5,943 of them and the
  generated files do not follow the original's (one original file's 20 functions sat in 12). Putting them together was not measured: the files
  declare one callee with different argument counts, and a function's size moves with the literal pool the file shares.
- The one large gain was by hand again: a function the author had lifted line by line from code compiled without optimisation, 34 copies of one
  loop differing in a table offset and two constants, 9,064 bytes of C for 3,394 original. Written as one loop: 370 bytes, 293 cases, 1,554 of
  1,560 instructions. It sat in a hand-written file, which the shrink passes and the regeneration skip.
- Process: merging the skill's tools into a repo with the older flat tool folder left one relative path to a folder that repo does not have, and
  a build stopped there; a function queued twice was written to two files; scratch files of stopped runs were committed (the generator now
  removes its own, `tests/test_scratch`).

### Step 8: fourteen passes as one stack, and hand rewrites from the repeats list (2026-11-24 to 2026-11-25)
- The fourteen stack passes (`rt_fold` to `const_prop`) run as one stack (`shrink.py --passes ... --stack`: the list is composed into one
  rewrite, measured and proved once per function) over the 156 units holding game functions of 1,000 bytes or more: 68 functions smaller and
  proved, 6,898 bytes. A pass run alone on the same units had gained little; the gain came from the composition.
- `repeats.py` (shape-masked runs of 10 repeated instructions per function) picked the functions for hand rewrites, one agent each, with the
  prompts `PROMPT_handshrink.md` and `PROMPT_install.md`. Two shapes paid: a loop written out (the same block with an index-driven constant),
  and switch arms that share one block with per-case constants. A list of different calls or constructors did not: six functions stopped at
  the first look with no gain.
- 29 functions installed from proof folders, 21,644 bytes smaller in total (four fixed functions grew by 310 bytes). Largest: FUN_0c0bedb2
  3,410 to 1,020; FUN_0c11d032 2,856 to 954; FUN_0c12a3b8 3,050 to 1,886; FUN_0c0c5f44 2,620 to 1,164; FUN_0c068acc 2,334 to 1,352. Smallest
  gains: FUN_0c067a58 1,576 to 1,292 and FUN_0c17244a 3,832 to 3,578. Each ended EQUIVALENT with every instruction run or the 70-80% bar.
- The rewrite is the second proof of the old C. Six of the old functions differed from the original on the new cases: a stack word a call
  pushed that the C dropped (FUN_0c0122e4, FUN_0c012cb8, FUN_0c013848), a float result returned unset (FUN_0c054058), a result 1 ulp off from
  the original's rounding order (FUN_0c12a3b8), a tail call missing its fourth parameter (FUN_0c155b7c).
- The checker compared stack words only up to the callee's prototype: a call missing the sixth word of a callee declared with five proved
  EQUIVALENT until the prototype said six. It now also compares the words the original pushes for each call (`sim/equiv.py`, `sim/sh4sim.py`,
  `tests/test_stackwords_past_prototype`: the simulator marks which stack stores are pushes for a call, not a prologue's register saves). Run
  over 14 functions that call a printf-style routine, five more differed: FUN_0c1210e8, FUN_0c0185ea, FUN_0c02568a, FUN_0c013f2e,
  FUN_0c01ac62, each passing fewer words than the original pushed, and fixed.
- The generator's call lift (`callee_takes_stack_address`, `tests/test_stackvariadic`): a callee that takes the address of its pushed words
  reads a variable number of them, so every word pushed for it is an argument. It had cut the list to the words the callee loads directly.
  A word the function stored in its frame before the pushes and passed by pointer (FUN_0c03e46a, the seventh word of a printf call) is an
  argument too (`tests/test_frameword_variadic`): the function now regenerates and proves.
- The function that decides a callee takes its stack address ran the disassembler at the skill's path (`tools/sim/shdis.py`); in a repo
  with a flat tools folder it found nothing and always answered no, so the fix above did nothing there until the path was the repo's.
- The last five functions without C (two library display routines whose C differed on the order of vertex reads, three small runtime and
  entry functions) were written and proved: 100.0% of the functions that can be C, by `progress.py`. A fuzz run that raised the coverage of a
  kept function then exposed one more difference (FUN_0c0a4b38 pushes the address of a field before a call that never reads it), fixed.
- A second batch of 13 hand rewrites, from the same list and one agent each (FUN_0c111164, FUN_0c057402, FUN_0c0c9884, FUN_0c0506e8,
  FUN_0c0fa966, FUN_0c10b270, FUN_0c07fea4, FUN_0c130e70, FUN_0c04fe1c, FUN_0c0502ca, FUN_0c055368, FUN_0c0556c8, FUN_0c0fb9aa): 6,834 bytes
  smaller, about 530 a function. Four of them were loops of 11 to 12 blocks (FUN_0c0506e8 1,136 to 278; FUN_0c04fe1c 1,020 to 306; FUN_0c055368
  778 to 220; FUN_0c0556c8 788 to 224). `repeats.py` did not list two of the 13 (FUN_0c10b270, FUN_0c130e70) and both paid: the measure misses
  a block written twice with a different tail and a switch whose arms differ only in constants. None of the 13 old C functions differed from
  the original.
- Install: a hand version is spliced in as the one definition, never as the whole unit: the passes had changed other functions of the same
  unit since the proof copy was made, and a whole-unit copy would have put their old C back.
- Effect on the image: the disc build went from 69,600 to 34,112 bytes over the fixed layout (35,488 bytes taken off) with the passes, the
  29 rewrites and the fixes; the second batch of 13 took another 6,834 off by the size table.

### Step 8: the image fits (2026-11-25)
- Two disc builds on the way: 34,112 bytes over the fixed layout, then 3,264, then a fit with 4,448 bytes spare below 0C900000
  (`game.bin` 3,221,201 bytes against 3,097,497 original; 6,408 C functions in 2,294 files).
- Hand rewrites in rounds, several functions to an agent, installed only when the total was worth a build: rounds of 13, 21 and 12
  functions saved about 4.2 KB, 8,260 and 6,442 bytes. Picked by two measures: the most excess over the original, and the share of
  repeated instructions. A loop written out went far below its original (FUN_0c0b562a 4,014 to 1,196; FUN_0c108d12 3,696 to 1,862;
  FUN_0c10f674 2,172 to 960; FUN_0c04644c 648 to 126). FUN_0c0b562a was listed at 4,000 bytes because its span holds seven other
  functions; its own code is 1,380.
- The fourteen passes run as one stack paid on small functions too: 34 functions and 1,132 bytes over 25 units, then 175 functions and
  3,782 bytes in a copy of the repo while installs went on in the real one, then 79 functions and 1,390 bytes in place. The units the
  repo had not changed since the copy was made (140) were copied back as files, with no second proof; splicing function by function was
  needed only for the units changed in between.
- The second proof of a function kept finding differences: strings never copied because the runtime copy was called with no source or
  destination, a square root cast to return an integer, wrong values written by a state machine, debug prints without their arguments.
- A case's mocked answer larger than the callee's buffer (32 bytes into a 12-byte vector) made the original itself crash, which read as
  a difference until the answer was cut to the buffer's size.

## Step 8: Build from C

### Step 8: the first disc build from C of a decomp made elsewhere (2026-11-22 to 2026-11-23)
- State at the start: made with the skill at v2.0 by its author, never built from C. USA, T-1211N V1.000; executable 3,097,497 bytes, linked at
  0x0C010000; 9,789 functions, 9,763 Equivalent; `build.sh` MATCH. Only the build-step tools (`8-build`, the simulator and checker,
  `boundaries.py`, `movecheck.py`, `rename.py`) were taken from the skill's v3; the rest stayed as the author had it. Each stop was read from the
  build's own message, fixed in the skill with a test first, and copied back.
- Hidden functions, three rounds (`mbuild`: "the C passes on the entry of a routine functions.txt does not list"): 19 routines sat inside other
  functions' listed ranges or in a data tail, reached by `bra` tail jumps into code the analysis had merged into the function before.
  `boundaries.py` refused them: its walk of the holder followed the tail `bra`, took the candidate for a label of the holder, and left the holder's
  size over it. Now a `bra` to another entry or to a candidate of the same run is a tail jump (`tests/test_boundaries_cut`). Three holders were cut
  (1,948 to 1,650, 804 to 312, 1,064 to 486 bytes); one holder's C had inlined the code behind the tail `bra` and was regenerated; 18 of the 19 got
  proven C from `gen_equiv`, the 19th (start-up code that fills memory in a loop of over a million passes) timed out drawing its cases.
- `movecheck` check 2 (the padded image) reported three differences on code that behaved the same:
  - a table of addresses copied a byte at a time, each byte differing from the original's: four ascending byte writes to a word now compare as the
    word (`tests/test_movecheck_writes`);
  - a data section's end marker equal to the start of the next piece, a pad between them lengthening the section from 12 to 44 bytes: a piece after a
    data tail of more than 2 KB stays with it (`tests/test_movecheck_tail`);
  - the code rounding a BSS pointer up to 256 while the padded BSS moved by a non-multiple of 256: the shift is rounded up to 4 KB
    (`tests/test_movecheck_bss`).
  After them, all 1,660,709 writes of 20,000,000 steps are the original's.
- Result registers: `retcheck` warned of six functions declared `void` whose original returns in r0 and whose callers use it; their C was corrected.
  Five proved at once. The sixth is a wait loop whose cases all run to the step limit, and the checker compared r0 at the cut, an arbitrary value:
  a run cut at the step limit is no longer compared on r0 and fr0 (`tests/test_endlessout`).
- Names: 47 functions had been named in `functions.txt` after their C was generated, so 1,300 uses in 302 files still called the placeholder and
  the link had 336 undefined symbols (the proofs find a function by its address and passed). `rename.py --stale` puts the current names in
  (`tests/test_rename_stale`; it refuses when both names are defined in C, which found one function defined twice, under both names). Two runtime
  helpers named only in a hand-written file's `@runtime` lines were renamed in `functions.txt`.
- Smaller: `gen_equiv`'s per-worker memory cap is refused by macOS (the guard has `tests/test_capmemory`); the progress badge has equal margins
  (`tests/test_badge_margins`).
- Open when this was written: the link still stops on 14 C calls by placeholder name to addresses in the middle of other functions. The original
  has no word or direct branch that refers to them; at the one place read, it calls two named library functions where the C calls those
  placeholders. Not explained. Linking a running copy there is the Crazy Taxi mid-function freeze.

## Step 9: Runtime repairs

### Step 9: from a disc that stops at the licence screen to one that plays in the emulator (2026-11-25)
- State at the start: the disc built from C fits the fixed layout and stops at the licence screen.
- A crash in code the build keeps as original bytes: jump tables written in library assembly were left unmoved (33 words). `pointers.py` now takes a
  run of three or more words inside a function that point back into it for a table of addresses (rule `jumptable`, `tests/test_pointers`).
- A loop running past its table: two 16-bit constants side by side in a literal pool read together as an address in the moved range, and were moved.
  A word whose two halves are each read as a 16-bit value is now a pair of numbers (rule `halfpool`, `tests/test_pointers`): 3 words here.
- After them the disc boots to the start screen at 50 Hz and plays in Flycast.
- Function-table entries listed by hand as numbers in `words.txt`, written before the functions they point to were listed: 82 words, in tables whose
  other entries with the same values were moved. The lines were removed and the words are moved as addresses.
- The author's new names, brought in under the one commit: the generated assembly of an existing checkout still exported the old ones and the link
  had undefined symbols. Splitting the executable again from the new `functions.txt` gave every called name a definition.

### Step 9: a library call narrowed to its wrapper's one-parameter C (2026-12-02)
- Found while looking for the black screen after the SEGA licence on the console (it plays in Flycast): a scan of every C call into a routine the
  build keeps as original bytes, against the registers that routine reads (`gen_core.entry_reads_sure`), had 15 hits. In 14 the original leaves the
  register unset too, or the prototype is `()`. The one left: FUN_0c03ad28 (memory card mount) calls `buMountDisk(drive)`, and the original sets
  r5 = 0x0C3CC820 (the work buffer) and r6 = (word 12 << 9) + 32 (its size) too. buMountDisk hands r4-r6 to vmsfs_setwork, so the memory card file
  system got whatever r5 and r6 held. Whether it is the cause of the black screen is open.
- How it came about: step 5 wrote the call with its three arguments. buMountDisk has C, `int buMountDisk(int d)` calling `vmsfs_setwork(d)`,
  proven on four cases: a wrapper that leaves r5 and r6 as they came passes, since they still reach vmsfs_setwork. The step 8 shrink run's `narrow`
  pass (`rewrites.narrow_calls`) took that definition for the truth and cut the call to one argument. Where cases reach the call (the other save
  functions) the check failed it and the narrowing went back. None of FUN_0c03ad28's 36 cases reaches the call (51 of its 88 instructions run), so
  the check kept it. `narrow_unit` runs the same pass on every unit the generator and `survey.py` write, so regenerating narrows it again.
- Fixed: `narrow_calls` and `narrow_cast_calls` leave a callee whose original code reads, for certain, an argument register past the ones its
  definition declares (`tests/test_rewrites_narrow_reads`).
- The game's C, by hand: buMountDisk is `int buMountDisk(int d, int work, int size)` and passes all three to vmsfs_setwork (its prototype there
  now matches its definition), and FUN_0c03ad28 calls it with the three registers the original sets. Both Equivalent: buMountDisk on 4 cases,
  16 of 16 instructions; FUN_0c03ad28 on 36 cases, 51 of 88, none reaching the call, so the call itself is not checked. Not yet tried on the console.

### Step 9: a hang at fight start, from C built with `#pragma noregalloc` (2026-12-02)
- On the console the game hung at fight start ("two will survive!"). FUN_0c0bedb2 (the AI's target pick, hand C, Equivalent on 1,299 cases,
  1,465 of 1,465 instructions) carried `#pragma noregalloc(FUN_0c0bedb2)`, added with commit 84474bd ("Build the game from its C",
  2026-11-25); it was the only one in the game's src. Built so, it saved only pr (`add #-28,r15`) and wrote r12, r13 and r14; the bytes read
  from the console at 0C0EEC4C match build/mbuild/game.bin. The original has a 24-byte frame, saves only pr and never writes r8-r14. Its
  caller, the AI interpreter FUN_0c0bd4ac, keeps its table, state and record pointers in r9-r14; the registers saved at the interrupt showed
  r11 = 0C55B5C1 (odd) where the interpreter holds 0C490BFC, and the main thread sat on the store through r11. The CPU's exception registers
  could not be read from the payload ("address outside RAM"), so the repeated fault is read from the saved pc, not seen.
- How it was found, with the serial payload (payload v1, game running): `ping` twice (11,024 then 11,578 frames: interrupts alive); `where`
  three times, identical, at the vblank poll (FUN_0c02d446+0x2), which says nothing about the main thread; `read 0C33D874 0x300` for the
  interrupt stack, and in it the saved block found by the VBR 8C00F400 / GBR 0C8D6D60 pair at 0C33D98C, followed by PR 0C0F73EC, SPC
  0C0F73D4 and SSR 60000000; six reads of it, identical. SPC is FUN_0c0bd4ac+0x50 (`mov.l r4,@r11`) and PR is +0x68, after the `jsr @r2`
  through the handler table at 0C27B9FC (64 entries, all function starts; entry 16 is FUN_0c0bedb2, built at 0C0EEC4C). The script record at
  0C490734 had run flag 1, script pointer 0C284BBC and previous opcode 0x0010. The saved r9-r14 were 0C561154, 0C550D98, 0C55B5C1, 4,
  0C550C38, 3.
- Tried and ruled out: the pragma deleted with the old checker (DIFFERS on case 645); `noregalloc` with `#pragma regsave` added (the same
  DIFFERS); dropping the cases with a slot byte (0C472462) of 4 or more, 18 of 1,299 with 12 of them poking the stack. That last was
  rejected because the init loop FUN_0c0bbf8e leaves the byte at 4, so a slot of 4 is reachable; the hung game's slot was 2. Jet Set Radio
  has a `noregalloc` too (src/FUN_8c279f68.c, hand C), but its build uses the original piece for that function.
- What the check missed: it compared the calls, memory, result and SR, never the registers a function hands back. Now `sh4sim.run` lists
  those of r8-r14 and r15 that differ at return from their entry values (`kept_changed`), and `equiv.same` fails a C that disagrees with the
  original there ("kept registers"); C with `#pragma noregalloc` or `noregsave` is refused before it is compiled, and no tool writes either
  (`tests/test_equiv_saved`).
- The pragma had also kept the frame layout, and with it a match on cases the C cannot be held to: on case 645 the original leaves its index
  unset for a slot of 4 or more and reads the word the case poked there. `sh4sim.run` now lists the frame words a run read before anything
  stored them (`frame_unset`); a case whose original result changes when those words change is set aside as depending on the caller's stack
  and counted, not compared; a function with every case set aside fails (`equiv.caller_stack`, `tests/test_equiv_framestack`).
- With the pragma deleted and the new checker (run by the Jet Set Radio session): Equivalent on 1,275 cases, 1,463 of 1,464 instructions,
  24 cases set aside. The hand C still declares `volatile int idx;`. Not yet built or tried on the console.
