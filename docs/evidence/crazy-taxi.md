# Crazy Taxi

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

### Europe, MK-51035 V1.000: the run and what it showed (2026-10-05)
- Run: 2026-10-05 (v0.4) and later sessions, on macOS (Docker)
- Executable: linked at 0x0C010000 (most Katana games use 0x8C010000: imported at the wrong base,
  Ghidra found 1,113 functions instead of 2,389); SDK by banners: R9 closest (19 of 29 known
  modules, against 11 for R10.1); SDKs used: R10.1 (Kochise, and a second copy in another layout:
  same results), later R9
- Functions: 2,389; named: 429 at kick-off (385 SDK R10.1, 30 from a names table since dropped, the
  rest wrappers); an R9 table named 112 more SDK functions (SDK coverage 42% to 53%); build: MATCH
- Port: Crazy Taxi Classic 6.0 for Android (`libgl2jni.so`, arm64) kept its symbols: 310 functions
  and 29 globals paired, 257 new names (functions named 20% to 31%)
- Text map: 2,513 strings, 1,144 with every pointer found; 16 image files flagged (5 languages);
  textures: 1 standard texture on the disc (the art is in the game's own formats)
- Missed functions: 644 candidates, about half backed by a pointer
- C units: a Naomi-library file (3 functions) and the heap/event list (9 of 12) matching; SHC 5.1
  Release 04 (R1.42J), 08 (R9) and 11 (R10.1) compiled identically on everything compared
- What broke or surprised -> what changed:
  - Wrong import base -> `linkbase.py`
  - A unit swallowed a 16-byte leaf the split did not have, build 16 bytes short -> `units.py`
    refuses units whose ends are not file boundaries; `missed_funcs.py`
  - Library code (`nl*`) padded with nops to 16/32 bytes -> `-align16` in the unit header
  - Register allocation decided by how C is written -> the idioms tables in `matching-c.md`
  - Constant data had nowhere to go -> `@data` and `D` lines
  - Functions reached only through a function-pointer table were merged into a neighbour ->
    `missed_funcs.py` flags pointers into a body
  - Two signature names on game code were wrong (a state entry, an angle helper) and spread as
    port seeds -> `validate.py` lists short signature names with no family nearby
  - Port work: PLT stubs hid callers (`Query.java callers`), relocations pair whole pointer tables,
    32-bit Dreamcast constants line up structs (+4 per widened pointer) -> `port-symbols.md`
  - SHC runtime routines (`__modls`, `__bfslu`, `__quick_*_mvn`) never named: typed as data in the
    library map -> `map_names.py`
  - Code placed in the boot block's filler gave a black screen once gameplay started -> the
    "Changing the game" note in the template
  - 2026-10-08, the four early-SDK tables: +7 unique matches, 4 applied; 3 collided with
    confident names on tiny functions and were left out: `vmsio_init` on a 12-byte helicopter
    init, `nwSetWindowClip` on a 22-byte function that is the NAOMI library's
    `nlObjPutUseViewMatrix`, `ADXERR_EntryErrFunc` on a 10-byte `njSetConstantAttr` -> the
    suspect-name rule in step 4 holds; cheat leads for the USA release carried to the Europe
    build by locating each variable in the code (two different shifts, two leads unconfirmed)
  - A menu handler reached only from a handler table started right after another function's
    mid-body literal pool, which neither rts nor padding seeding caught -> `seed_funcs.py`
    also seeds right after a pool (+47 candidates here, +71 on VF3)
  - 2026-10-08, a mode reading from the port's names was wrong (`MainMode` 1 taken for the arcade
    game; it is the normal one, the traffic centre 500 ahead of the car, not on it) and a mod bug
    (all traffic gone until retry) stayed unexplained by reading alone -> `live.py`: both settled
    in one session against the running game (RetroArch + Flycast), the bug as cars spawned and
    removed in the same frame

- SDK release (2026-10-08, `sdk_scan.py` against 16 tables): no full match and none possible. The
  libraries no release has carry a `zr` suffix (`Shinobi 1.62zr`, `bu 1.47zr`, `kd 1.48zr`,
  `pd 1.50zr`, `syHw 1.07zr`, `syInt 1.50rz`, Aug 17-30 1999) plus `KAMUI 1.11.0.1`, `mwRna 1.26`
  and the Oct 1999 `libintr`/`libspr`: Sega-internal library builds between R9 and R10, never in a
  shipped SDK. The rest is R9's (1999-04 to 1999-08), so R9's compiler (SHC 5.1 Release 08) is the
  matching-C toolchain to try before R10.1's Release 11
- SDK names past the tables (2026-10-12, `sdk_masked.py`): 52.1% to 82.1% of the library
  functions (534 to 1,061 of 1,293; the count grew by the starts it found), build MATCH. One run
  on the pre-pass repo, three rounds, about 15 minutes over 16 tables and the Shinobi listings
  (27 usable of 73). By pass: listings 228 (statics with their source names: `search_fat_dir`,
  `read_dir`, `DECtoBCD`), position 240, masked match 58, twins by link order 7. 271 starts the
  split had missed (stubs reached only through function tables, gaps after a pool). 14 wrong
  signature names on tiny thunks replaced (`vmsfs_ismount` -> `buIsReady`, `mwRnaSetSfreq` on
  an `ADXRNA_` stub)
- What broke or surprised -> what changed:
  - Equal spans between two anchors in R8E and 1.42J had every function inside shifted by 2
    bytes (another version of the module): position alone named the wrong offsets -> the
    stretch's masked code is scored (wrong layout 0.82, right one 0.998); a fixed cut lost good
    stretches (many score 0.84-0.97) -> proposals carry their score, disagreements go to the
    best by a 0.05 margin, a stretch under 0.6 proposes nothing
  - `thunk_FUN_` entries counted as names and blocked their neighbours -> treated as unnamed
  - Left: Kamui statics (its dump has no listings) and the libraries no release has
- NAOMI library (2026-10-12): the game's `nl*` layer (0x0C0739C0-0x0C089F26, 91 KB, between the
  game code and data) is the NAOMI SDK's library; Virtua Tennis carries the same block byte for
  byte (237 functions, 39 KB identical once masked) while the two games share no game code. The
  NAOMI SDK 001002's libraries named 87 more (block marked as a `range` in `sdk.txt`), its 21
  sample programs (`t.map` + `t.mot` S-records) 73 more: named functions 1,547 to 1,708 of
  2,779. Virtua Tennis: 1,159 to 1,375. Two of the libraries Crazy Taxi's banners listed as in no
  release (`libintr`, `libspr`) are NAOMI libraries
- What broke or surprised -> what changed:
  - Sample programs came as S-records, not ELF -> `sdk_masked.py` reads `<name>.mot` beside a map
- Virtua Tennis game naming (2026-10-12, its own repo): three things the run hit ->
  - Ghidra decompiled every float instruction as two branches on FPSCR's PR/SZ bits (unknown at
    entry) -> `Query.java` sets both to 0 at every function entry, in memory: float code reads as
    plain single precision. Set over every address instead, it broke functions that switch SZ with
    `fschg` mid-way: entries only
  - A 21 KB function (`playerControl`) no pass found: it sat in a 21 KB gap after its neighbour's
    analysed end, and `missed_funcs.py` skipped gaps over 2 KB as data -> big gaps now count a
    pointed-to address that looks like an entry (after an rts, or a prologue). Crazy Taxi: 437 to
    454 candidates, Virtua Tennis: 694 to 838
  - Library names the tables missed came from the sibling decomp by hand -> `sibling_names.py`;
    on Virtua Tennis's earlier list it proposes 4 names (`nlObjPutLoadTexture`, `nlSetIntrFunction`,
    `nlSetIntrPriority`, `nlSynchFunction`) and lists 10 twin groups (the second copies of the heap
    and event functions, ADX twins)
- Crazy Taxi live RAM capture (2026-10-12): RetroArch's Flycast core has no memory map
  (`READ_CORE_MEMORY` answers -1), and `READ_CORE_RAM` answers up to 3,000 bytes (a 3,500-byte
  reply never comes); writes went through a 1 s timeout each first -> `live.py` reads in 2 KB
  pieces, writes in 256-byte ones, and goes straight to the RAM view once the core has shown it
  has no map. A 16 MB dump takes about 90 s paused. `Query.java`: a Ghidra project can lack
  starts `functions.txt` has (2,389 vs 2,824 here): `dec` there now says to use `mkdec`, and a
  query that throws no longer loses the output of the ones before it

## Step 2: Signature-driven baseline

### Step 2 again: what the tools of the checker backlog list on this game (2026-12-01)
- State at the start: all functions done, the tools updated from the skill; nothing was applied, built or proven.
- What the discovery of unlisted routines gave: 1,415 candidates, 5 accepted by the plan. Read one by one: 1 routine (a library start
  routine a jump reaches), the start-up stub (code, no C form), 2 tables of pointers that are the sources of block copies, and the body
  of a loop whose entry branch and test are two entries. So 3 of the 5 are no functions.
  - why the tables passed: each ends in a word that decodes as a `bra`, to an address that is itself a candidate of the same run,
    refused as data; a candidate counts as a function for that check whether or not it is accepted. Not changed: judging only by
    accepted candidates would lose routines that jump to each other.
  - none of the 5 comes from the rule for routines behind tables: of the 416 addresses the game's jump tables lead to, none saves pr.
- The other new lists: 3 short entries that are second entry points of the function after them; 16 calls of a listed function by its
  address; 13 entries named like runtime routines.
- Where it ended, and what is still open: the plan is read before it is applied. An entry that is no function and gets listed is found
  afterwards, by `remaining.py` ("Likely not functions"); the loop body is not, `checksizes.py --merge` names it.

## Step 5: Incremental script-generated decomp

### The Equivalent tier: `src/extrand.c` (2026-10-12)
- The bar for game code changed from byte-matching to behaviour: `scripts/tools/sim/sh4sim.py` (an SH-4
  interpreter, stdlib) runs a function from a case, `scripts/tools/sim/equiv.py` compiles a C file and
  runs each function twice per case (original bytes, compiled C), comparing calls out (target,
  r4-r7, fr4-fr11), memory writes and the return register taken from the C prototype
- First run: `extRand` (no byte match: its mask lands in r2, the original's in r3, after 22
  wordings) is Equivalent on 6 seeds; `extRandomSeed` and `extRandom` too. Two planted bugs (the
  seed's 0x3039 as 0x3038, the scale 1/32768 as 1/32767) were caught as a different write and a
  different return value
- What broke -> what changed: the C's call to its own `extRand` went to the C copy's address, and
  `extRandom` left a pointer in r0 -> calls and writes into the file's own names are mapped back
  to the game's addresses; only the prototype's return register is compared. Docker cannot mount
  macOS's /private/tmp: run the check inside the repo (its `build/equiv/`)

### Equivalent C past 40%: where the cheap gains end (with Virtua Tennis, 2026-10-17)
- Run: CT 33.6% -> 40.7% and VT 12.7% -> 26.7% in one day, from four sources in order of yield:
  hand-written SDK C (CT, ~500 functions), `gen_equiv` on straight-line code (CT ~500, VT 367 in
  one run), `port_equiv.py` CT -> VT (+87 functions, 65 renames), then the dry tail below
- The dead zone: once the straight-line functions are generated and the shared SDK is ported, what
  is left is not small. CT after the last run: 81 candidates the generator cannot read; VT: 215.
  Skip reasons, VT / CT: backward branch (loops) 207 / 81, unconditional forward `bra` 129 / 90,
  address-of-local 168 / 76, stack-argument push 81 / 47, dirty register 53 / 43, indirect call
  35 / 33, `stc` 28 / 21. The generator's extra support for `mul.l`/`muls.w`/`mulu.w` bought 1 CT
  function and 6 VT ones: those instructions sit behind loops and jumps, not on their own
- Dead ends, so other games skip them:
  - Porting the other way (VT -> CT) after CT -> VT: 17 matches, 2 renames that broke callers, 1
    DIFFERS; net negative, reverted. Once the shared library is ported one way there is nothing left
  - `_divls`/`_modls`/`_divlu`/`_modlu` as C `/` and `%`: the helpers take operands in r0/r1 and the
    build's `-division=cpu` turns a constant divide into shifts, so the C does not make the call
    `equiv.py` compares; not Equivalent (see `src/sound.c` in CT)
  - Float early returns (`nlCot`, `nlSec`): the generator's void variant drops the returned value
  - `sdk-doc` (Katana SDK Sources/Documentation/KATANAStudy samples): PC-side window/animation
    helpers and ELFs of the Apr-May 1998 release (GDC 0.51, GDFS 0.49); no overlap with 1999-2000
    games, stripped, MSVC maps. Nothing to hash
- Next levers, not built: loops (emit loop-carried variables for do-while/counted loops), forward
  `bra` over else-blocks, name resolution of "N identical candidates" by callers and callees, the
  exact SHC flags for a byte-matching library build
- What changed: the skill's `gen_equiv` is the tool for the straight-line tail; expect a quarter to a
  third of a game's functions from it and `port_equiv.py`, then hand work or loop support

### gen_equiv reads branches and loops (2026-10-18)
- Run: `python3 tools/5-generated/gen_equiv 200` on a copy of the CT repo (working tree with the corrected function sizes), functions of up to
  200 bytes not yet covered. Before: the generator wrote C for 2 of them (the straight-line leftovers). After: **113 functions
  Equivalent** on `equiv.py` (44 with loops, 55 with `if`/`else`/early returns, 14 straight-line that earlier skips had hidden);
  38 of the 113 are 129-200 bytes (`classify.py` without names stops at 128, so the old run never looked at them)
- Why they were blocked: the generator ran the code top to bottom, so a forward `bra` that was not the else-jump of an `if`
  ("bra inner", 44 of the skips), any backward branch ("backward" 27, "bra back" 8) and a `return` inside a block ("rts in
  block" 12) stopped it, and a literal pool in the middle of a function was read as code. It now follows execution through a
  control-flow graph (`gen_cfg.py`): each branch becomes an `if`/`else` up to its nearest common successor, a loop becomes
  `while` / `do-while` / `for (;;)` with the registers that carry a value from pass to pass as C variables (found by a trial
  pass with a marker on each candidate: only the ones the next pass reads need a variable)
- What the tests needed: a loop runs as often as its bound says, so the cases for a loop function use small values, and
  every case is first run on the original: a case where it does not finish, or reads an unaligned pointer, is dropped (at
  least 12 must stay). Memory behind a pointer argument is filled, since the addresses a loop or a loaded pointer reaches
  cannot be worked out from the arguments
- Known-equivalent check (`gen_equiv --known`, 128 bytes or less): C is written again for functions already proven by hand
  or by an earlier run, and tested. Old generator 539 of 631 candidates, new one 758 of 844 (+225, no change in the straight-line
  output). Six the old one passed were first missing in the new run: `kmiWriteRegister` (a bug of this change, a large
  constant printed as a subtraction: fixed) and `FUN_0c02f14c` (passes on its own; dropped with a neighbour's compile error);
  `nlLog`, `FUN_0c07e880` and `nlsndCheckPackFreeError` (the size in functions.txt cuts the function off; the old reader
  stopped at the first `rts` and ignored the rest: the new one says "runs off the code"); `syCfgGetLanguage` (the old C
  stopped after an early return in a block and still passed 22 cases, which never took the other path: luck; the new reader
  refuses it, address of a local). So the old "Equivalent" of those four is not worth much: rerun `equiv.py` on them once the
  sizes are corrected
- Still skipped (CT, 200 bytes): address-of-local, indirect call (56), jump table, stack arguments, calls to the compiler's
  `_divls`/`_modls`/`_quick_odd_mvn` helpers (49: the generator cannot say what they take), a loop that changes a stack local,
  an address that the argument values alone do not give (array index with `<<`/casts)

### From 50% to 62%, and Virtua Tennis 29% to 48% (2026-10-19)

What moved the numbers, in order of size:

- **Callee argument counts (gen_equiv).** The generator took a call's arguments from the registers set at the call, so two calls to
  one function often disagreed (leftover registers) and the function was skipped ("proto conflict"). It now reads the callee's own
  code for the argument registers it uses before writing them (`callee_arity`). Crazy Taxi: 50 more functions; Virtua Tennis: 546.
- **Library source with a missing header.** The Shinobi backup library source needs a private header (`sg_bup2.h`) that no SDK
  folder holds. Seven names were missing; a reconstruction in the repo's `sdk-headers/` (the file handle's layout read from the
  game's own `vmsfs_fopen`) made the library compile, and the byte comparison keeps only what matches. `tools/1-2-baseline/sdk_source.py` also
  stubs any other missing header, and `sdk-patches.txt` (file, old text, new text) edits the staged source: the game was built with
  the library's `USE_STATIC` off, which took 366 verified functions to 396. About 40 functions of that file differ in code, not in
  values: probably another version of the library.
- **Many hand-checked functions are already counted.** SDK-source verification overlaps hand-written C: 104 newly verified
  functions moved the Crazy Taxi count by 27.
- **Wrong sizes in functions.txt**: `checksizes.py` fixed 410 (the code after a literal pool); a second heuristic flagged
  functions the simulator handles fine and was dropped (26 of its candidates were already proven).

Mistakes worth not repeating:

- In a test case, a float register (`"fr4"`) and a mocked float result (`"fr0"`) are the bit pattern as hex in reading order
  (`40A00000` is 5.0). Memory pokes are bytes (`0000A040`). Writing the register value as the memory bytes gives a denormal, and the
  case still passes, only weakly.
- `equiv.py` records every function it passes in `tests/equivalent.txt`, also for a scratch file. A generator run that is killed
  leaves names with no C behind them, and the count inflates (Virtua Tennis showed 44.5% instead of 29.2%). `gen_equiv` now puts
  the evidence files back after each round; `tools/5-generated/audit_equivalent.py` finds (and `--fix` removes) such entries, and the pre-commit hook runs it.
- Two `gen_equiv` runs on Virtua Tennis stalled in a later round and a third did not; the cause was never found. An alarm-signal
  time limit (`READ_LIMIT`, `BUILD_LIMIT`) cannot interrupt a hang in compiled code, so it may not catch such a stall. `GEN_TRACE=1`
  prints the function being processed, which names the culprit if it happens again.

### How good "Equivalent" is: instruction coverage (2026-10-19)

- **Measured.** `equiv.py` now reports, per function, how many of the original's instructions the cases ran (the listed bytes without literal
  pools and without the padding after the last return). Over the whole of Crazy Taxi: hand-written C 98.1% (949 of 998 functions
  completely covered, 20 under 80%); generated C 68.9% (346 of 599 completely covered, 182 under 80%).
- **Why generated C was low.** Random inputs cannot get through a chain of guards (a flag that must be 1, then the next flag, then the
  next): the first cases stopped at the first guard. `FUN_0c05a5e0`, nine such guards in a row, ran 27 of 151 instructions.
- **What fixed the cases.** `gen_equiv` now draws many candidate cases, runs the original in the simulator on each, and grows the set:
  it takes a case that reaches a lot of code, sets one of the memory words the original read last (or a register, or a call result) to a
  value the code compares against, and keeps the new case if it runs an instruction no case has run. `FUN_0c05a5e0` went from 27 to 124
  of 151 instructions with the same C. `gen_equiv --retest` does this for functions already generated.
- **What it found.** The new cases showed generated C that was wrong on a branch the old cases never reached: `FUN_0c02f02a`,
  `setObjGroupExec`, `FUN_0c15c8dc`, `FUN_0c0217b4`, `Drv_Execute` and `ADXT_DiscardSmpl` (the run was interrupted, so the list is
  partial). Those functions keep their old cases until the C is fixed.
- **Not finished.** The re-draw over all generated batches never completed (it was interrupted twice and has no way to skip batches already
  done), so the totals above are the pre-re-draw ones.
- **What changed in the skill.** The run is organised as six steps (setup, baseline, asset mapping, optional boosts, script-generated decomp,
  agentic decomp) with the same titles in the README, `SKILL.md` and the repo's `AGENTS.md`; generated C is the lower tier and reported
  apart; sibling decomps and ports are an offer the user names, never a search; `roadmap.md` was retired into
  `docs/agentic-decomp.md`.
- **Retry rounds barely pay; untried functions do.** `gen_equiv` used to run five rounds (the first, then retries of the failures
  with other code shapes). Over two Crazy Taxi runs the first round passed 98 of 131 candidates and the retry rounds 4 more, at as
  much time again. The generator now runs the first round only. A function it fails is left alone until something changes around
  it: a proven neighbour in the address space fixes its start and end (the sizes tools `checksizes.py` check), and a proven caller
  shows its argument types, return use and what it expects the function to do. Work the functions that have no attempt yet first.

### Finding functions, slow draws, hand cases (with Virtua Tennis, 2026-10-31)

- **A table of words is not a function.** Crazy Taxi `0c089f4c` (52 bytes of pointer words and small numbers) began with a word that decodes as `bt` and was accepted by `boundaries.py`, listed, drawn and never proven. `boundaries.py` now rejects a candidate with a conditional branch that leaves it backwards (and no longer crashes when the target is before the executable). Test: `tests/findfuncs`. Existing entries it flags (6 in CT, 6 in VT, 8 in ZR) are `_tail` pieces and shared-tail SDK entries: pieces of a function that starts earlier.
- **A "Timeout" in the draw is not always a runaway loop.** The build limit is `max(60, size/8)` s times `GEN_TIME_FACTOR`, and with 10 parallel jobs 11 Virtua Tennis functions (464 to 1766 bytes) ran out of the 60 s. Run again with `GEN_TIME_FACTOR=10 --jobs 3`: 10 of the 11 were proven (the biggest, 1766 bytes, took 1628 s). Try the factor before writing hand cases. `gen_equiv NAME` skips a function whose C already exists in `src/` (it counts as defined); `--known` selects the already-proven ones, it is not "force".
- **Hand cases (handcase.py, equiv.py): register values are big-endian hex ("r4": "0C600000"), memory bytes in `poke` are little-endian.** Writing a register little-endian turned a size of 16 into 0x10000000 and the original ran past 2,000,000 instructions (FUN_8c08a936, FUN_8c0de3cc). Fixed-count loops need no cases; a loop whose count comes from memory or a register needs the count set small; a wait-for-flag loop needs the flag set so it passes at once.
- **`ldc sr` and `rte` in the simulator.** `sh4sim.py` stopped on any change of SR.BL ("not modelled"). The simulator has no exceptions, so BL is now kept as a bit (it reads back through `stc sr`); a change of SR.RB still stops. `rte` is modelled as `rts` plus SR = SSR (SPC and SSR start as the return address and entry SR). Tests: `tests/srblock`, `tests/rte`. An interrupt handler is written in C with `#pragma interrupt(f)`.
- **The generator reads the current SR where the original restores the saved one.** Virtua Tennis `FUN_8c0f8100` (stc sr at the start, ldc of that value at the end) came out as `set_cr(get_cr() & ...)`, which leaves BL set. Written by hand with a `saved` variable it is proven (src/gen_zk.c). Open: fix the generator to keep the value read at the `stc`.
- **Two functions are interrupt handlers, one a stub:** Virtua Tennis `8c1fc77c`, `8c1fc7d0` (push r0/r4/r5/pr, call 0xAC004000, `rte`), `8c1fc7cc` (a bare `rte`, proven), `8c1643a0` (a `bra` with a `bsr` in its delay slot, 4 bytes, not a function a compiler writes).

## Step 7: Code size reduction

### Step 8 after the argument fix: what regenerating cost (2026-10-23)
- The regeneration: once the generator counted pass-through arguments, 453 functions were regenerated with `shrink.py --regen`, which
  keeps the new C at any size. The earlier shrinking of those functions was discarded and nothing in the log said so. Of the 370 with a
  known earlier size, 346 came out bigger, +49,640 bytes in all (PutCourse 5,000 -> 24,908). The build went from fitting with
  16 bytes spare (and a boot crash) to 36,900 over. Re-shrinking brought PutCourse back to 5,044. Regenerate only what is wrong, or keep
  the old C where the new is not smaller, and write the size cost in the log when the pass is run.
- What the log says is not what the build says: two builds measured 10,248 and then 7,204 bytes over, a real gain of 3,044, while the
  shrink log summed to 22,460 over the same functions (14%); the earlier build had 68%. Only a link measures; a sum of per-function
  sizes does not (pools and merged units change the total).
- The shrink list held 853 of its 1,439 remaining functions outside the game range (library, SDK, runtime), which the build keeps from
  the original. Filter a list to the range the build replaces before a run.
- A current C that cannot be measured is not "not smaller": the size check put it under the prototypes of the new generation, where
  a callee declared float and tested with `!` does not compile ("Scalar required for !"). Measured under its unit's own
  declarations it compiles. The log now says "not measurable", and the recheck's failing case (kept in state/results.jsonl all along)
  goes into the log with the new C in build/shrink-failed/.
- The proof cache key hashes the source of equiv.py and sh4sim.py, so any edit to the checker voids every pass. A saved copy of the
  old checker (state/proof-key-equiv.py) keeps the keys of functions the change cannot affect.
- Open generator limits (tests in tests/gen_equiv fail by design, OPEN): words pushed for a call whose cleanup is merged with the
  frame teardown in one `add` before the epilogue are read as spills and dropped (replayChangeControl, adxt_stat_decinfo,
  mwSbOpenPort; the generator writes `printfn()` with no arguments); phantom parameters on regenerated functions with no known cause
  (Drv_StartGetOn, kmiInitPAL, ShallWeHaveSomeRelaxation); compiler helpers with their own convention are refused (_fmtout).
- One function sat at 98% CPU in the generator with no limit (probably SetTotalRecords): the shrink has no time limit per function.
- Dead ends added: shrinking library functions to fit the game block (no effect on it); estimating the fit from the log (wrong twice,
  by 12,000 bytes once).
- What the original compiler did that the build does not (Crazy Taxi, 2026-10-23): calls between functions of the same source file are
  `bsr` (2 bytes, no pool word). Of the original's 734 `bsr` calls between game functions, 674 have caller and callee in different
  units of the build from C (units are made from the generator's batch files, not from the original source files), so they are
  `mov.l` + `jsr` + a pool word, about 6 bytes more each: roughly 4 KB of the 7,204 bytes over. 22 are in the same unit and still
  long; 36 are still short. The lever is the unit step (group by the original files), not the shrink, which measures each function
  alone where every call is long. Read from the build's units.json and the original's reachable code; not tried.
- Dead end (Crazy Taxi, 2026-10-23): a mnemonic histogram of the original against the build over the game range showed 36% more `mul.l`
  (3,967 against 2,913), but most of it was data words that decode as instructions (the original has 37,000 data words in that range,
  the build 9,800). Counted per function over the code only: 210 against 258 `mul.l` in the 97 functions that differ, concentrated
  in two (gdc_CourseObjGroupSet 7 -> 31, gdc_CourseAdvLoadReq 33 -> 47), at most about 300 bytes. Count per function, not over a range.
- From a matching decomp (Tokyo Bus Guide, `docs/lessons_learned.md`), C shapes that change SHC's output: a nested `if (a) { if (b) break; }
  else if (c) break;` leaves the first `break`'s jump as dead bytes; two independent `if`s with `continue` after the first, or the two
  conditions joined with `&&`, remove them. A pointer-walk loop with a separate trailing counter is SHC's strength reduction of one
  indexed loop, and the plain indexed loop compiles differently. `T buf[N] = {0}` puts N bytes of zeros in the constant section. Not
  tried on Crazy Taxi: the generated loops are `for (;;)` with `break`, so they are candidates for extra forms in the shrink.
- Hitachi's inter-module optimizer (`OPTLNKSH.EXE`, Ver. 1.1 Release05, in SDK r10.1 beside `lnk.exe`; Sega's note in the r1.55j
  SDK, `dc_sdk/optlnksh.txt`), measured on Crazy Taxi's game block (2026-10-23): compile the C with `-goptimize` (the code does not
  change; it writes one `.iop` per source under `shciop/`), link with `optlnksh -optimize=<items>` instead of `lnk`. One link of the
  same 414 objects at one address: plain 404,888 bytes; `branch` 403,540 (-1,348); `same_code` -20; `branch,same_code` -1,368;
  `branch,same_code,register,string_unify` 397,148 (-7,740); `safe` -7,716. The default (`-optimize`) also deletes symbols and does
  not link this build. Running it under wibo: `optlnksh` starts `OPTSH.EXE` and `lnk.exe` itself and only finds them in its own
  folder (a Unix or Windows PATH does not help), and the SHC driver rejects a path with a `-` in it. Messages: the same as the plain
  link (no new kinds). Not yet in the build: the layout is decided from module sizes before the link; the optimized bytes are not
  the bytes the checker proved (calls between C modules may skip register saves); asm objects are not optimized.
- With the optimizer in the build (Crazy Taxi, 2026-10-23, `cbuild.py fit`): fits. Part 1 (fill block) 58,256 of 58,328 bytes,
  part 2 (old game code) 340,860 of 342,336, nothing in the overflow, the image the original size; outside the game code 524 bytes
  differ (the pointer words). It took filling each part by its own measured ratio (part 1 shrinks 1.3%, part 2 1.5%: one ratio for
  both overfilled part 1 by 236 bytes). The optimizer prints ** 1170 ADDRESS SPACE DUPLICATE from its first, unoptimized pass,
  where parts filled for the optimized sizes overlap; the result is judged from the final map and the ELF segments. Once the
  optimizer crashed (PROGRAM ERROR(1704)) and wrote an empty map. Boot not tested yet.
- Boot test of the fitting optimized build (Crazy Taxi, 2026-10-23): the loading message, then black. Found with Flycast's GDB server
  (`cpc/scripts/flycast_gdb.py`: PC samples and memory reads): the CPU loops in the build's table pieces at 0C013A44-0C013E0C with
  interrupts masked; the SDK's `vmsfs_c_progress` had jumped to the game's VMU callback `BupProgressCallback`, placed at 0C013150, and
  that memory is zero at run time. The game clears 0C010100-0C014000 (the boot block, copied to 0C004000 and run there; docs/engine.md
  says so), and the layout's fill block started at 0C011C28, inside it: everything placed in 0C011C28-0C014000 is wiped. The usable
  fill is 0C014000-0C020000 (49,152 bytes, not 58,328). Not the optimizer: the callback's code is the same in the plain and the
  optimized links.
- Release flags (Katana SDK r9, `shinobi/sample/dc.inc`, the sample makefile games started from): debugging on `-size -debug`,
  debugging off `-speed -nodebug`; the SDK's own libraries are built `-optimize=1 ... -size` (which is why they reproduce byte
  for byte with the build's flags). A release game was probably compiled for speed, so C compiled with `-size` can come out smaller
  than the original without leaving anything out (Crazy Taxi `replayChangeControl` hand-written: 2,244 bytes against the original's
  2,818, equivalent on 45 cases covering 591 of 1,118 instructions).
- Dead end (Crazy Taxi, 2026-10-23): the flat form's self-copies of a frame slot (`*(unsigned int *)((int)stk + 60) = *(int *)((int)stk
  + 60);`, 2,147 in game functions, 600 in PutCourse) cost nothing: SHC drops them (PutCourse 5,044 -> 5,032 bytes without them).

- Directed cases poked the function's own constants (Crazy Taxi, 2026-10-24): a compared value traced back to a load from the
  function's literal pool (`mova` + `fmov.s`, `mov.l @(disp,pc)`) was treated as an input and poked (Psg_Execute -6.0 at 0C06DF74
  set to 1.0; 3 of 22 new cases there, 10 of 24 for PutCourse_CheckPiece). That changes the original only, since the C keeps its own
  copy of the constant, so a right C differs. `directed.apply` now refuses a source inside the function's range (tests/directed).
- A structure passed by value (Crazy Taxi, 2026-10-24): SHC puts it in the caller's outgoing stack area (copied there with
  `_quick_mvn` / `_quick_odd_mvn`), never in r4-r7. The checker counted it as an integer register (it compared r4, a leftover)
  and missed its stack words; it now counts it by its words (tests/structargs). The generator got both sides wrong: the
  caller copied the structure into its own frame and passed a register instead (`ptfn(0x5, a5)`), and the callee was given r4-r7
  as parameters it never reads. Fixed (2026-10-24): a block copy whose destination is the stack pointer, followed by a call at the
  same depth, passes `*(StkN *)(source)` by value; a function that reads only the caller's stack words takes one `StkN s`; the
  StkN typedefs head the file (cases `structargfn`, `stackreadfn` in tests/gen_equiv). Hand fixes: gdc_CourseStartLoadReq,
  kmiInitPAL, kmiInitNTSC, kmiSetVideoTimings(KmVideoTimings: 252 bytes), Start_Proposal(int, int, NLpoint3).
- Dead end (Crazy Taxi, 2026-10-24): tools/sim/equiv.py is not safe to run several at once in one repo. Three in parallel (xargs -P 3)
  crashed on a missing build/equiv/<stem>.map and reported whole files "not compiled" (179 functions in one), files that pass when
  run alone. One run at a time; a full recheck of 1,220 files is a long job, not a quick one.
- Structure sizes on SH (Crazy Taxi, 2026-10-24): the checker first counted every field as 4 bytes, so `AngleR { short x, y, z; }`
  (Model_Put_Sprite3D's angle) came out 3 stack words instead of 2 and every caller was compared on a leftover word. It now sizes
  fields by type (char 1, short 2, int/float/pointer 4, double 8), aligns each to its size, rounds the structure to its largest
  alignment and then to words; an unknown field type counts as a word (tests/structargs: shorts, { char; short } = 1 word).
- Drawing time (Virtua Tennis, 2026-10-24): 117 of 799 functions timed out drawing cases (60 s each). The two loops that run the
  original on candidates (pick, grow in gen_drv.py) ran every candidate and up to 250 stale growth tries, at up to 1.3 s a run for a
  function whose runs hit the step cap. Now one deadline per function (GEN_DRAW_SECONDS, default 40) covers every attempt: the
  candidates stop at it once 12 have ended (what a function with a loop needs) and the growth stops at it, so the function keeps
  the cases found (tests/drawbudget). Of the 117, 49 also had a size in functions.txt shorter than their code (a branch past the
  listed end, tools/1-2-baseline/checksizes.py flags it): the simulator never saw them return, every run went to the cap. The size
  is data, corrected per function in that run; the splitter that writes the sizes is not fixed yet.
  Rerun of the timeouts (2026-10-24): the deadline did not hold. 22 of the first 43 drawn still timed out. 13 were short sizes the
  per-function correction had missed (vmsfs_init: 194 listed, 250 real; its own tail after the mid-body pool was called as another
  function 16,644 times): `checksizes.py --extend` lists 719 such entries in Virtua Tennis, so the whole list is applied (`--write`)
  in step 2 before any draw, never per function. 7 were wait loops on a word a callee sets (rankDispLoad waits for
  `*0x8C34A1F0 == 1` around fileLoadPoll): random cases end 2 or 3 of 40 at 2 s a run, and the rule "stop once 12 have ended"
  never fired, so every candidate ran (about 400 a function, 3 attempts) until the 60 s alarm. Now the deadline stops the drawing
  however few ended, later attempts are skipped and the rest goes to directed.rescue (read sequences for such words), and the
  deadline is two thirds of the function's limit, max(60, size/8) s times GEN_TIME_FACTOR, so a slow function that ends keeps the
  longer time Crazy Taxi gave its slow draws (GEN_TIME_FACTOR 5 to 15 on kmiStartRenderTextureEntry, exec_KyakuMain). A longer
  limit alone never converted a wait loop (Crazy Taxi kmRenderTexture, ExecArrow, kyakuTaskExec timed out at 12x and 15x).
  Open: a loop that waits for a callee to return a value (emotFaceReset, entryPickRandomChara until -1): past the case's 48
  scripted results every call returns 0, so it never ends; rescue flips pokes and reads, not call results.
- Phantom parameters (Crazy Taxi, 2026-10-24): the flat form took every r4-r7 and fr4-fr11 the function mentions as a parameter,
  and the liveness behind it counted every call as reading r4-r7 and fr4-fr11. A function that sets its callee's argument
  registers itself (Start_Fog, gdc_SpriteFreeMenu, hudDrawTime) got a4-a7, and its callers were compared on leftover registers.
  Now only registers live at entry are parameters, and a call reads the arguments its callee takes (its code's arity or its
  proven definition; the block copy and division helpers their own registers; an unknown callee still all of them). Case
  `phantomfn` in tests/gen_equiv runs in both forms: the flat form wrote (int a4, int a5, int a6), now (void).
- Report stages (Virtua Tennis, 2026-10-24): tools/5-generated/remaining.py counted a function at the first step it had not passed,
  but a reason the generator gives for not reading a function is in its own words ("cannot read: arg gap"), so the rule's
  fall-through put every one under "Written C with errors": 172 functions (118,072 bytes), none of them with C. The stage rule is now
  a function (stage) whose fall-through is "Not written C"; only C the generator wrote and could not finish is past that step
  (tests/remaining).
- Lost register saves (Crazy Taxi, 2026-10-24): the build from C froze after loading the save. The optimizing link
  (optlnksh -optimize=...,register,...) drops a function's saves of r8-r14 when it believes it sees every caller; the original's
  pointer tables (task callbacks, interrupt hooks) are rewritten after the link (relocasm.py), so it does not see those callers.
  vmuExit as compiled saves r14 (MOV.L R14,@-R15 ... MOV.L @R15+,R14), as linked it does not. 609 functions, windowEnterStep and
  SetScreen on the path after the load among them. The checker never saw it: sh4sim leaves every stack store and the final r8-r14
  out of the comparison, and r15_balanced is read by no tool. Now OPTIMIZE has no register item: every function keeps the saves the
  compiler wrote (the compiler's assembly of all 239 build units against the linked game, 1,224 functions). Ruled out on the way, with the
  real save run in the simulator: buAnalyzeBackupFileImage, buCalcCRC (11,312 bytes) and SetTotalRecords give the same memory in
  the original and the build. Flycast GDB software breakpoints never fired (0 hits, placed before or after the game loads, both
  address forms, dynarec on or off): not a tool to rely on here.
- A local buffer handed to a call was never compared (Virtua Tennis, 2026-10-26): a call argument pointing into the stack was
  compared as "the stack" and stack writes are not effects, so cursorBoxPut's whole output (four vertices built at sp+588 for
  nlDispStripTexOfsTrnsl) was checked on nothing; C that took one word of its 3-float position (passed on the stack) passed 9 of 9
  cases, 331 of 331 instructions. Now sh4sim records, at each call, the words after an argument that points into the frame up to
  the caller's stack that the body stored (pushes left out), and equiv compares them by offset: the frame layout, the saved
  registers and a self-copy of an unset word still agree (tests/stackbuf). The buffer is the run of words the body stored from
  the pointer on, without a gap, since the last call, compared up to the shorter run: a fixed window reached the next local,
  which the C keeps elsewhere (shadowVolBuildPoint: after the vector it passes, the next vector in the C, the callee's output
  slot in the original). The one-word C now differs on the position's second
  word. No recheck of earlier passes: the checker as it was is kept in state/proof-key-frozen/ and its passes still count
  (tests/proofkey); about a third of the proven functions (899 of 2,974 in VT) pass a frame address to a call.

## Step 8: Build from C

### From proven C to a build from C (2026-10-22 to 2026-10-23)
- Start: all 3,321 functions that can be C proven Equivalent. Room for the game block: the old game code (342,336 bytes) and the
  fill in the file before it (58,328): 400,664. The libraries, data and SDK stay where they are; 181 pointer words follow the code.
- Measuring: a function's size as the distance to the next symbol left out its literal pool (the compiler puts a file's pool after
  its last function), so the first fit estimate ("fits with 8.5 KB spare") was 27 KB optimistic. The real number came from linking:
  421,966 bytes of code and 24,884 of constants. Only a link measures a build.
- What closed the gap, largest first: frame arrays without a zero initialiser (the copy from a zero constant cost 24.9 KB of data and
  5.5 KB of code over 268 functions); one literal pool per unit of merged generated files and short calls inside a unit (1.6 KB);
  the byte mover `_slow_mvn` as a struct copy instead of a load and a store per byte (864 bytes in one function); a value the
  original loaded once held in a local instead of reloaded at each of 57 uses (764 bytes in one function); the 8 functions that do
  need a zeroed frame zeroed by a loop (1,680 bytes of constants); 45 small functions shrunk with the pool counted (332 bytes).
  Result: fits with 16 bytes spare; the image has the original size; outside the game code only the pointer words differ.
- Dead ends (so the next game skips them): trying every generator switch on the biggest functions (no gain on any); holding
  repeated values where stores may change them (3 of 4 not equivalent); bigger units (worse: callers and callees end up far apart);
  the order of declarations (no effect on the frame); leaving out code a static scan calls unreferenced (it cannot show a function
  is never reached: the build has to stay the whole game). Shrinking the biggest functions again after earlier passes found nothing:
  the gains came from small functions and from patterns.
- What the build exposed: merging files under one old-style declaration changed call arguments in 19 functions (units now merge only
  files whose declarations agree). Calls that drop arguments the callee reads: the generator counted arguments from a scan that stops
  at the first return and does not see a register passed on to a call through a pointer; 460 game functions call with fewer
  arguments than the callee takes, and the check compared only the arguments the C declares, so they proved. Two of them crashed the
  boot (an interrupt registered without its callback; the VMU file system's callbacks registered without theirs).
- Debugging on the running game: Flycast's GDB server ignores breakpoints in this build (with and without the dynarec). Sampling the
  program counter, and comparing memory with the original disc at the same moment, found both crashes.

## Step 9: Runtime repairs

### Step 9: from a disc that fits to one that plays (2026-10-24)

- The fitting build froze before the SEGA logo, then at the memory card window, then twisted the cab driver's arms. Three causes,
  none a wrong C statement: each a belief of the pipeline that the hardware does not share, invisible to equiv.py by construction.
- Pool reads: generated C read float constants from the original's literal pools by address (`*(float *)0xC057A4C`, 500.0 in
  Init_SEGA_LOGO's pool); the build from C puts other code there. 399 reads in 162 files; `codeconsts.py --write` puts the values
  in. The checker runs the C against the original image, where the address does hold the constant. Also 5 function pointers and 101
  of those reads sat on lines starting with `*(`, which cbuild.py skipped as comment lines (tests/cbuild).
- Mid-function calls: Exec_LCD was cut at 210 bytes in functions.txt, over five functions and half of Exec_LCDLogoDemo, and its C
  called Exec_LCDLogoDemo+140; the build made a second copy of that function with an entry label there, where the original has
  r11-r14, PR and a stack argument pushed: six pops nobody pushed, a return into garbage, the freeze (the first frame with LCD
  access on). Three such cuts (Exec_LCD 32 bytes, Put_TotalDrum 166 with its pool mid-body, Put_Remain_Time_Gauge 170), four calls,
  one unlisted function (breathMove+232, a real entry). cbuild.py now refuses a call into a C function's middle (tests/cbuild).
- Result types: fcvHermiteAngle ends `ftrc fr1,fpul; sts fpul,r0` (an int angle in r0) and was declared float, returning the
  leftover fr0; its caller read r0: every curve-driven joint angle was garbage. CheckColliPoleEdge the same (0/1/2 in r0). The
  checker compares only the declared register. `retcheck.py` reads each function's ending and refuses a mismatch (tests/retcheck);
  on the repo it then found nlUnitNormalVectorCW/CCW (0/1 in r0, declared float, callers drop the value).
- Method, every time static: the frame it stops in (from what is on screen), its call graph from the original, the built image
  against the original (addresses inside the old code that no symbol owns; second copies; endings), then one function. About one
  session for the three. Flycast GDB breakpoints had never fired here (above), and no debugger was needed.
- State: BOOTS TO MENU and PLAYABLE ticked, STABLE `[?]` not tested yet; the operator plays on.

### Step 9: plays in the emulator, black screen on the console (2026-10-25)

- Symptom: the build from C boots, shows the 50/60 Hz picker and plays in Flycast (real BIOS, region Europe); on a PAL
  Dreamcast through GDEMU the screen stays black after the BIOS licence screen. The original disc and a mod built on it play
  there, so the fault was in the build. Confirmed the same evening: with the fix below the build boots on the console
  (operator's test, 2026-10-25). Earlier that day the arrow fix (1) had been confirmed in the emulator the same way.
- Found: dropped arguments, four shapes, all invisible to equiv.py as it was. (1) A fifth argument the caller pushes on the
  stack (`mov.l rX,@-r15` before `jsr`, `add #4,r15` after): seven calls of getNearLineIndex through casts naming four
  arguments (navi_GetRouteTbl, navi_GetRouteDataB, getNearLinkedLine); the nearest road line was measured from a stack
  leftover and the destination arrow sent the player down wrong streets. Confirmed fixed in the emulator by the operator.
  (2) A float passed through: TOANG2 forwards fr5 to nlArcTan2(y, x), the generated form took one float. (3) A prototype the
  generator wrote as variadic `(int, ...)` for a plain function: kmiSetTAEnvironment got 2 of its 6 arguments, kmSetBorderColor
  reads its colour from the stack. Fixed; they did not change the console's behaviour. (4) A pass-through trampoline:
  nlInitLibraryDC is `bra nlInitLibrary0` with r4, r5 (the display flags 0x80), r6 untouched; the generated C was
  `int nlInitLibraryDC(void) { return nlInitLibrary0(); }` and InitSys called it with one argument. nlInitLibrary0 then read a
  leftover r5: `*0xC2AEDB8 = table[r5 & 0xF]` came out -1 on the console (0 in the emulator), kmSetDisplayMode refused the mode
  and never wrote the PAL sync timings or the display registers. The emulator draws whatever it is given; a TV gets no signal.
  This one matched the symptom exactly, and the disc with it boots on the console.
- Why the checker missed each: a call is compared on the arity the calling file declares (a cast, `extern f();`, `(int, ...)`),
  the stack words only when that prototype names them; a trampoline that leaves r4-r7 untouched matches a void C that also
  leaves them untouched, and the drop shows only at its caller, compared on the callee's declared (void) arity. equiv.py now
  compares every call on the callee's definition (registers and stack words, a variadic prototype included; tests/equiv). The new
  rule over-reports a true variadic callee whose definition over-declares register parameters (mwRnaErrCallFunc,
  ADXERR_CallErrFunc read only their stack word; their callers now DIFFER on leftover r4/r5): open.
- Found (Virtua Tennis, 2026-11-01): the same class through TABLE-JUMP trampolines. gdFsEntryErrFuncAll and gdFsOpenRange are
  `mov #off,r0; mov.l @(r0,r14),r0; jmp @r0` through the file system's table, so the scan cannot name a target and gave null
  (unknown). `_combine_def` then took the function's own generated definition, a `(void)`, as its arity: callers were generated
  without their arguments (sysInit registered a leftover r4 instead of the drive-error callback 0x8C010DC8 and omitted r5 = 0;
  ADXSTM_OpenRange opened a file range from leftover r4/r5) and the proof compared them on none, at 202 of 203 instructions.
  Seen by reading the built image (r4 = 12 at the call), not by the checks. The 20 null entries of the scan held 18 small
  trampolines; a read of the original's r4-r7 before each of their 22 call sites against the C's argument counts found these two
  (the rest passed). Fixed: an unresolved pass-through stays unknown (`"pass-through"` in arity_scan.json, nulls rescanned),
  tests/arity. With it, `gen_equiv --regen sysInit ADXSTM_OpenRange` writes both calls with their arguments itself (`gdFsEntryErrFuncAll(0x8C010DC8, 0)`, `gdFsOpenRange(a4, a5, ...)`) and proves them, 37 s: no hand edit left. Not covered yet: calls through function
  pointers, callers still assembly pieces, nlObjPut_vtxcolbridge (no C call found). Whether this was the cause of the console
  restart loop (mainExitToBios through the drive-error counter) is open.
- Found (Virtua Tennis, 2026-11-01, static + Flycast GDB samples): the movable build left the BSS block at an alignment of its own. Code
  units are padded to their original address modulo 32; the BSS block (one section, `ALIGN=4`, `_bss`) was not, so it moved by
  `0x6C85C` (28 mod 32) and 290 of the 641 objects that were 32-byte aligned lost it, among them the Maple driver's buffer
  (`mpdrv_init_ex`: original `8C472080`, built `8C4DE8DC`). The game started, cleared video memory, enabled interrupts, and the pc
  was in `mpdrv_frame_send` with that buffer in r0 at the last sample before each reset (about every 4.5 s in the sampled run). Every
  check that compared code or pointers passed: the code was identical, every pointer pointed at the right object; only an alignment
  that no check looked at was wrong. Fixed in `mbuild.py`: `bss_pad` (a pad before the `_bss` label from the first link's start of the
  block, linked again), `tests/mbuild` (bsspad). What to check after a build: `_bss - <image end>` is a multiple of 32 (the map), and
  every `_A_` symbol whose original address is 32-byte aligned keeps that; results of the first build with it: see the game's docs.
- Method that found a boot hang the proofs could not (Virtua Tennis, 2026-11-01): A/B builds with the original asm. Every function that has C is in a list; `asm-functions.txt` names the ones the build takes from the original assembly instead of their C (`cbuild.game_set()` subtracts them). Halve the list, build with one half on the original asm, observe one thing (does it pass the screen the all-C build hangs on), build the MIRROR too (one result cannot show a second cause), keep each informative build's executable and map, name builds by what they contain, write the exact function lists down, halve the half that holds the cause. 1,964 functions: the first two builds (A, B) placed the hang in the first half, two more (C, D) in the second quarter of it, and showed the menu textures and models as a separate bug in the other half. The equivalence cases, the audits of the relinked code and a whole-run simulator comparison had all said "no difference"; the builds located it in minutes each. Do this early when a build from C misbehaves and the checks are clean.
- Narrowing the A/B further with the scene path (Virtua Tennis, 2026-11-01): of the 491 functions of the hang quarter only 5 are called directly by the start-up scene entries; a build with just those 5 on the original asm passed the screen (build E), so the cause was among them. Then fadeScreenStart alone on asm still hung (build F). Max-coverage hand cases (poked memory, answers for the calls) took the 5 to 100% of their instructions except 9 and all pass, so the simulator sees no difference there: the check cannot see calls whose arguments the original leaves in leftover registers (`ambEventStart`), nor stack arguments read from a function's own unwritten frame. Tool gap found on the way (tools/sim/sh4sim.py, not fixed here): after a deep callee returns, the written-register mask is cleared, so a `poke_arg` on a call whose r4/r5 were set before a struct-copy helper is skipped on the compiled C side only and gives a false DIFFERS.
- A register read after a call took the incoming argument (Virtua Tennis FUN_8c08535e, 2026-11-01): the loop seed was r5 as `set_event` leaves it (the returned event, `mov r0,r5` at its end); the generator took a register absent from its state after a call for the function's own argument and wrote `t38 = a5`, giving the function a parameter the original never reads (arity scan: 0). The check could not see it: the simulator treats r4-r7 after a call as undefined on both sides. Fix in gen_core `gi()`: an r4-r7 read after a call on the path is an uninitialised local (as r8-r14 already were), no argument. Test: tests/gen_equiv `leftoverfn` (fails on the old generator: `leftoverfn(int a4, int a5)`).
- Closing the round at 100% (0 functions, 0 bytes left): the strict checker found two more of the class and two false alarms.
  technicalBonusExec passed a 6-byte angle by value (copied onto the stack by _quick_odd_mvn before each Model_Put_Sprite3D
  call) and its casts dropped it; its first call also read the struct through r2, set in the delay slot of a `bt/s` that runs
  on both paths and that the generator lost (open in gen_equiv). mwRnaCreate and ADXF_AddPartition differed only on a stack
  word nobody stored: the original calls a printf-style error reporter with its arguments in registers and the reporter reads a
  stack word, a leftover on both sides. The simulator now records which outgoing stack words the caller stored since its last
  call (stackchg) and equiv.py compares only those, the way chg already did for registers (tests/equiv `leftover`); a variadic
  prototype is raised only to the parameters the definition's body reads (`varused`). 44 pass-through trampolines (mostly the
  ADX streaming wrappers) and 14 of their callers were regenerated with the current generator, which already counted
  pass-through arguments: the repo's C predated that fix.
- Method that found (4) when static reading had run dry: run the original and the build in the GDB Flycast to the same function
  entry (a software breakpoint placed a few seconds after start fires; one placed before the game loads does not, see 2026-10-24),
  dump RAM, diff outside the executable, drop the words that are the same function at its moved address. The Kamui state
  differed (display size 640x512 against 320x240, the SPG timing words zero in the build), and the input that differed led to
  the call. The in-house simulator cannot reach that point (no BIOS, no interrupts); the whole-game run it can do agreed on
  every hardware access up to sys_init, which is before the fault.
- Ruled out on the way, each by a byte check: the disc patcher (the original executable round-trips with all three tracks
  identical), the pointer-word rewrite (the P1/P2 prefix is kept, no 8C/AC pointer into the game code exists outside it), the
  boot stub (kept as original bytes, every PC-relative target inside it), the 48 KB of C placed in the executable's 0xFFFD filler
  (the original never writes there up to attract mode), stack depth (within 16 bytes at the first frame).

## Decomp-based project A: Native port

### Decomp-based project A: a native port whose play frames lacked the world (2026-11-18)
- The port: the game's C built for x32 through LLVM IR, RAM mapped at the console's addresses, an SH-4 interpreter for the 157
  functions with no C, the disc read from the .gdi, and the PowerVR emulated on the host (the polygon stream and the textures in
  video memory) and drawn with OpenGL. Title, menus and driver select drew correctly; play showed the HUD and some terrain, and the
  road and buildings were black or missing.
- **Three causes, each found by looking inside the running program:**
  1. *A hardware register the host left at 0.* `nlInitLibrary0` reads SB_SBREV (`0xA05F689C`); at 8 or more it records the graphics
     configuration (vertex buffer, list sizes) before the graphics system starts. At 0 it takes the other path silently, the first
     4 MB texture pool is used up at boot and play runs out of texture memory (road and buildings get the dummy texture). Found by
     reading the same words in Flycast and in the port at the same screen: pool counters (`0C177FCC`, `0C177FE0`), the configuration
     block (`0C2AECD0`) and a guard flag (`0C2AED40`). With the register at 0x0B the port's pools match Flycast's (622,752 and
     620,672 bytes free in the attract demo, against 622,784 and 620,640). The SDK's mode set then also waits on the scanline counter
     (`0xA05F810C`), which the host has to move.
  2. *Argument order with a structure by value.* `technicalBonusExec` called `Model_Put_Sprite3D` through hand-written casts that
     put the model pointer before the 6-byte angle; the definition takes the angle before the model. The SH-4 puts every value in
     the same register or stack word in either order, so the Equivalent check could not see it; on x86-64 the order picks the
     register, the model pointer arrived as the angle (0), and `nlObjPut` read address 4 about 40 s into play. Found from the crash
     (host backtrace, resolved to function names). The casts now follow the definition and two stale declarations were corrected; the
     function is still EQUIVALENT and the build still MATCH. Of the twelve definitions that take a structure by value, nine are
     declared with another parameter list in some caller; only this one is reached in play.
  3. *Matrix register pairs loaded in the wrong order.* The C of `nlPopMatrix` and `nlLoadMatrix8` had been generated before the
     simulator's pair order was corrected (a pair move keeps the singles' order: the first register of the pair at the lower address,
     as `tools/sim/sh4sim.py` says, "hardware and Flycast"). The port runs those two as C and `nlPushMatrix` (no C) in the interpreter,
     so a pushed matrix was popped with each pair swapped: `nlProjectScreen3D` returned a screen x of -2,231,000 for a piece 1,600
     units away, and `PutCourse_CheckPiece` rejected every course piece (about 34 asked per frame). Found with gdb on the port
     binary, stopped in play at `camUpdate` (MainMode 1, SubMode 1): the camera was sane; the task list was complete; `PutCourse`
     found its section and asked for the pieces; each piece's projected value was garbage; a conditional watchpoint on the current
     matrix caught `nlPopMatrix` loading it pair-swapped. The two functions were regenerated (36 cases each, build MATCH). Play
     frames went from about a tenth filled to full: the taxi, its driver, the road.
- Findings about the decomp on the way:
  - `nlPow` was listed as two entries: the first's branches land inside the second, which holds the rest of the same function after
    a literal pool. Merged into one entry (build MATCH); it is a float function.
  - Twenty-four functions in `src/` call a code address that is not a function's start. The ones the game reaches in play: `0C0784A0`
    (inside `nlRotateAxe`, reached through `nlRotateV`, 31,150 calls in one run) and `0C07AE10` (16 bytes into
    `nlObjPutSetLightDirectionV`, once).
  - 118 functions take fewer arguments than their callers pass; completing the arguments of every call in 184 source files in a
    build copy changed no frame, so they are not what hid the world.
- Ruled out as the cause of the missing world: taking the ten ground-collision functions, and the course-loading (63), car (38) and
  course/area/grid (66) functions, from the original code instead of their C changed nothing in play.
- Still open: the HUD is not drawn in play. Its translucent polygons do reach the emulation's buffer (131 opaque polygons grow to
  192, 61 of them translucent, once the second block of 36,224 bytes is parsed); whether that buffer is the one rendered is not
  established. The play camera looks down more steeply than the real game, and nothing presses the accelerator in the hands-free
  test, so movement is untested.

### Decomp-based project A: the port built the Virtua Tennis way, from boot to play (2026-11-19)
- The port: Virtua Tennis's runtime (`port/runtime/`), its addresses moved to Crazy Taxi's, the SDK's C placed in `sdk/<library>/`,
  the hardware drivers marked in `sdk.txt` (`hardware` lines) and left to the runtime. 1,588 files compile, 50 console functions are
  stubbed (47 hardware), no function without C is called. It runs on an x86-64 Linux host (SDL 3, Mesa) and in the build container.
- Reached: the boot, the save screen, the title, the attract demo, the menus, driver select with textures and models, music, and the
  start of play. Play itself once `nlFloor` was fixed (below).
- What stopped it, in order, and what fixed each:
  - "AICADRV ERR" at boot: `nlsndInit` counts reads of the sound driver's ready word; the emulated sound CPU runs in real time and
    the count ran out first -> the runtime answers that read once the driver has had its time.
  - a fault in `ConvertSwitch` after "Now Loading": the pad record's device-name pointer was 0 -> it points at the product name.
  - a fault in `SetColliObj` at the start of play: the build placed data names from `symbols.txt` only, and the collision lists
    named in `globals.txt` got storage of their own that the code clearing them at their address never reached -> the build reads
    `globals.txt` too (`native_build.py` `read_symbols`, with a test).
  - one file that did not compile: the calling-convention pass copied a definition's pointer type the caller's file does not
    have -> such a pointer becomes `void *` (`sh4abi.py`, with a test).
  - Japanese text: the boot ROM's settings copy (`syBtCfgSet`) was a no-op, so the language byte stayed 0 -> it writes English.
  - "LOAD failed" at the save screen: `buIsReady`, `buIsFormat`, `vmsio_isready` and `vmsio_ismount` ran the SDK's C against a
    card driver the port does not have -> the runtime answers them. A save still writes no file.
  - lines between the pieces of the title's logo: texture smoothing wrapped at piece edges -> a draw whose coordinates stay inside
    its texture is clamped.
- The nose dive, found: while the game holds the taxi at its start point before the drop, `carGroundCheck` puts it back at
  height 1530 each frame, `GetCollision2D` finds no surface under it (its flag at 0x0C26E494 is -1; the buffer it
  returns then still holds an earlier lookup, which read at first as ground at 1500), the wheels hang, and
  `carWheelCollision` adds about 45 to the pitch every frame until the cap (8448, 46 degrees). On the console the drop is
  imperceptible: the ground found there is at the taxi's height. The hang came about 210 frames into the race, when the pitch
  reached the cap.
- The nose dive's cause: `nlFloor`'s C (`sdk/naomi/gen_ai.c`) returned `(float)(0xFFFFFFFF - (int)|x|)` for a negative number
  with a fraction: the constant is unsigned in C, so -1.587 came out as about 4.29e9 instead of -2.0, and `GetCollision2D`
  (`(int)nlFloor(x / cell)`) looked in a cell far outside the grid wherever x < 0. The console never runs it (its SDK stays
  the original bytes), so only the port fell. The C is the generator's (batch gen_ai) and lacks the `(int)` the generator has
  put before such a conversion since 2026-11-07 (`0cdc3ac`: a constant above 0x7FFFFFFF converted to float goes through
  `(int)`): it was generated before that fix and not regenerated. The generator needs no change. It was proven Equivalent all
  the same: its 36 cases ran 22 of its 28 instructions, none a negative fraction, and the checker records the coverage without
  acting on it. Fixed to `-1 - (int)|x|`; eight negative fractions added to its cases (now 28 of 28 instructions, Equivalent).
  With it the operator played the race.
- Stray triangles over the world and the HUD in play (the operator's report), found in the renderer (`draw.c`), not in the game:
  - The near clip was ruled out first. The library's kernel (`displaypolygondata_sidx`, its strip routines and
    `nl_objasm_clip_send_vtx_sidx`) clips meshes whose bounding sphere crosses the near plane, at the fourth row of the matrix
    against -0.3, and gives a clipped corner 1/W = 3.33 (the context's word 8); the runtime clips at W = 0.3 and gives the
    same 1/W. The projection matrix in race RAM (`0x8C2B34A8`) has a W row of -z and a fourth row of +z, so both test the
    same value for every model.
  - The frame itself, read from the running game: the renderer's polygon records (`bufs` in `pvr.c`, at its symbol's host
    address from `nm`) through `/proc/<pid>/mem`, with the console RAM, eight times in a race, no ptrace stop. Clipped
    corners land up to 15 million pixels off the screen, but where those triangles cross the screen their exact depth is
    W 9.5 or farther: correct.
  - The same frame redrawn without the game, through `draw.c` alone, each polygon in a colour that is its number: far
    translucent polygons (W 3,900-5,700) came out on top of the road (W 10) in the screen's corners. Two polygons were
    enough to show it, and one triangle was enough to fail: at pixels near its on-screen corner (47, 383) it wrote W 1e-6,
    the nearest possible, where its own depth is about W 5,700.
  - The cause: the vertex shader gave OpenGL each vertex at its W and passed 1/W to the pixel without perspective. For this
    far triangle, which crosses the screen's edge, the 1/W that reached some of its pixels made it the nearest thing on the
    screen. The fix: positions go to OpenGL with W 1, so the cut is plain 2D, and 1/W and every attribute over W are
    interpolated linearly and divided per pixel, as the PowerVR does. The first C unit test of the runtime
    (`tests/c/test_draw.c`, `make -C tests/c` in the port image) fails on the old shader and passes on the new: three
    triangles from the race frame and one plain one, every pixel inside drawn, none outside, depth within 0.01%. In the game:
    the operator saw the triangles gone (the build container on the Mac).
  - A first theory (OpenGL losing precision on corners millions of pixels away) was wrong: the test drew those triangles
    exactly. The first version of the test only checked the pixels that were drawn; it now also counts the ones that
    should be and are not.
- The runtime's watchdog no longer ends the program after 12 s without a frame: it logs where the game is stuck and leaves
  it running, so a frozen game can be read (`/proc/<pid>/mem`) instead of disappearing with its state. A run ends when the
  operator ends it.
- How the debugging went wrong, and the method that worked (a session cost the operator a drive through the menus each time):
  - **The operator drives, the program reports.** Do not script the menus or guess their timing; do not force the game's
    mode words to skip screens (that reached screens that are not on the normal path, and a skipped driver select left the
    driver unloaded). The operator plays to the point; everything else is automatic.
  - **The game says where it is.** A debug log in the runtime (`PORT_BOOT_LOG`, after the Power Stone port's): each change of
    main mode and sub-mode, with the frame. A watcher follows it in the container's log and acts on the mode it needs (the
    race: main mode 1, sub-mode 1). Guessed triggers (a word taken for a frame counter, a fixed delay) missed every time.
  - **One session, everything from it.** At the trigger, one gdb attach collects all that run can show: the record of the
    object under study in full, the words each candidate function changes in it (a copy before the call, a
    FinishBreakpoint after), the calls of the functions they lean on with their arguments and results and one call stack,
    the renderer's state; then it detaches by itself, at a count or a time limit. Asking one question per session, the
    operator drove a dozen times.
  - **Attach without killing the game.** The runtime routes console-address calls through SIGSEGV: gdb must be told to
    pass the signals before it attaches (`gdb -batch -ex "handle SIGSEGV SIGBUS SIGALRM SIGUSR1 SIG34 SIG35 SIG36 nostop
    noprint pass" -ex "attach PID" -x script`). With `gdb -p PID` and `handle` after, every session ended seconds later.
  - **Find the process by its command line** (`pgrep -f "^build/native/game --data"`): its name is `exe` in one container
    and `game` in another; a pattern that also matches the shell running it picks the shell.
  - **Test the capture on a run of one's own first** (at the title: the attach, the reads, the detach, the game still
    running after), before the operator drives.
  - **Keep the log past the container**: the game's output to a file (`build/native/play_session.log`), or the reason a
    session ended goes with `docker run --rm`.
  - **Do not start a second copy of the play script over the operator's session** (it removes the container by name), and
    do not build while asked only to debug.
  - **Read the original first**: a freeze in the attract demo looked like the hang and was the original's own loading
    pause; an address taken for a missed translation was already the game's. A wrong lead cost runs each time.
  - Under gdb every console-address call is a signal, so attach late to a running program rather than starting it under
    gdb, and keep breakpoint conditions off hot paths. gdb's hardware watchpoints crashed gdb itself here (an internal error).
  - **Read without stopping**: `/proc/<pid>/mem` reads the console RAM and the runtime's own data (at the addresses `nm`
    gives) while the game runs; no attach, nothing to lose. A run captured that way can then be replayed offline: a
    frame's polygons redrawn through the renderer alone found the stray triangles with no further runs.
  - **A proof is only as wide as its cases**: a pass with coverage below all instructions (`nlFloor`, 22 of 28) left the
    branch with the bug unrun. And a test of drawn pixels missed pixels never drawn.
  - **Every runtime change comes with a test**, C for the runtime's C (`tests/c/`, one `test_<file>.c` per file, built
    against the template's file and run in the port image), as Python tests cover the tools.

### Decomp-based project A: stalls, the save file, the pause screen and the street objects (2026-11-20)
- Stalls in the race (frames given up again and again, more than half the play time): the list-end mask of each stalled frame
  lacked the translucent list. The opaque modifier list (the cars' shadows) went 32 bytes out of step and its end was read as
  data. The NAOMI library closes a shadow volume by flushing both store queues again at the next address without storing to
  them: on the SH-4 a queue keeps its 32 bytes after a flush, so the last triangle goes out once more. The runtime had the
  queue area as plain memory and sent what lay there. -> `hw.c` models the two queues and what each keeps (a word not stored
  since the last flush is the queue's); `tests/c/test_hw.c`. Found by recording the stalls from `/proc/<pid>/mem` (the Kamui
  frame words every 10 ms, the RAM at each stall) and parsing the recorded lists offline with the runtime's own parser.
- The pause screen black past its left edge: the race is drawn into a 512x512 texture; the runtime sized that render from the
  region array's tiles, whose entries 37-38 held other words with the last-entry bit, so 96 pixels wide. -> the size comes
  from the clip registers; `tests/c/test_pvr.c`.
- No save file ("Load failed" after "press A to create a new file"): `SaveBackupData` passed its save record to
  `buMakeBackupFileImage` unfilled. The generated C kept the record's five fields in locals: the frame pass took the slots for
  locals because the address passed on was given a short reach (the pass now defaults to the whole frame, after Zombie Revenge,
  and this function predated it). Regenerated with the current generator. It had been proven Equivalent: the checker compared
  only the words stored right from a passed frame address since the last call, and the fields lie 0x44 on, after the record's
  `memmove`. -> sh4sim runs the real callee on a copy of the memory at each mocked call with a frame address and records the
  frame words it reads before writing them; equiv compares those where either side stored them (`tests/test_equiv_reach.py`).
  The new check fails the old C on its first case (the callee reads the icon pointer at +0x44: original `0C0EEC83`, C a leftover).
- Street objects (boxes, signs) tumbling and bouncing without being hit, never at rest (the port only: the Dreamcast build
  links the SDK's original `nlOuterProduct`, the port compiles its C). Found by recording every object at 120 consecutive
  frames, then running `SetObjFly` from a recorded state three ways: the original in sh4sim, the C compiled for the Dreamcast
  in sh4sim, the native build's function called under gdb in a headless copy loaded with the recorded RAM (the game's stack
  set first: the C is built for x32). `GetCollision2D` agreed on all 576 points; `SetObjFly`'s spin did not. The cause:
  `nlOuterProduct`'s C wrote `out[2]` before reading `b[1]` and `b[2]`, and `SetObjFly` calls it with the result over its
  second operand. Every proof case had its own output. -> reads first, as the original; equiv runs each case again with an
  output pointer set to each input pointer (`alias_variants`, same test file). The old C fails on the first variant.
- Both checker changes alter what a pass means: earlier passes are not carried over, so a game's Equivalent functions are
  checked again on the next run of equiv.
- Method notes:
  - Record against a trigger the game sets, never against a guessed moment: two RAM recordings missed (one covered a pause,
    one started at the race's end). A ring of the last 10 s of RAM, stopped on the operator's word, caught the moment at once.
  - gdb's `call` into the native game runs on the host stack: set `$rsp` into the game's stack first (x32 code faults otherwise),
    pass SIGSEGV through, and never print an optimised-out local from a `dprintf` inside the call (gdb abandons the call, and
    the cut-short run looks like the game leaving a loop).
  - The port's `--fast` does not switch the exact FPU path (`port_fast_fpu`); set it directly to compare with the simulator.
