# Evidence: games the skill has been run on

One section per game: an entry for the run that started it, then an entry for each later step. The rest of the skill states rules without naming games; what each game showed,
and what changed in the skill because of it, lives here. A lesson that comes back on several games
belongs in the rules; one that stays with a single game is that game's quirk.

The skill's last step prints a run in this format: paste it here (or send it to the skill's repo
as an issue) to add a game.

## Entry format

```
### <Region>, <product number> <version>: the run and what it showed (<date>)
- Run: <date>, skill <version or commit>, on <OS / cloud workspace>
- Executable: <size> bytes, linked at <base>; SDK by banners: <release, n/m library builds>; SDKs used: <...>
- Functions: <n>; named: <n> (<n> SDK signatures, <n> sibling decomp); build: MATCH (also after setup.sh)
- Text map: <strings, with pointers>; file tables: <files with a table in the executable>; textures: <n decoded>
- Missed functions: <n candidates>
- C units: <matched units, functions>
- What broke or surprised -> what changed in the skill
```

Work after the run (a build, a port, a debugging session) is an entry of this shape in the game's section:

```
### Step <n>: <what was reached, or what blocked it> (<date or date range>)
- State at the start: <progress, what builds, what was never tried>
- What stopped it, in the order met: <symptom> -> <cause> -> <what changed in the skill, and its test>
- Where it ended, and what is still open
```

**For agents: keep this layout.**
- One `##` per game, named after the game alone. A new game gets a new `##` after the last one; the `Not tied to one game` section stays last.
- An entry is a `###` in its game's section, added after that game's last entry. Do not reorder, merge or reword the entries already there.
- A title does not repeat the game's name. It is `<what> (<qualifiers, ><date>)`: qualifiers such as `with Virtua Tennis` first, the date last, as
  `YYYY-MM-DD` or `YYYY-MM-DD to YYYY-MM-DD`. A run entry uses the first shape above, later work the second.
- No game's own data here: no function names, addresses to reuse, or notes. Those belong in that game's decomp. Counts, causes, what changed in the
  skill and which test covers it belong here.
- Other docs link to titles by their anchor (the README's table does). Renaming a title means updating those links in the same change.

## Crazy Taxi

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

### SDK headers as types (R10.1 headers, also tried on the Boku project, 2026-10-08)
- Run: 2026-10-08. 174 headers; what Ghidra's C parser tripped on, all handled by `sdk_headers.py`:
  form feeds between declarations (every Kamui API header), `(Void)` / `(VOID)` / `(KMVOID)` as an
  empty parameter list (a typedef of void is "not permitted" as a parameter), Shift-JIS comment
  bytes, `KMAPI` / `IN` / `OUT` / `CRIAPI` attribute macros, a missing `machine.h`, and headers
  that use a type a later header defines (second parse pass). One header still fails and should:
  `sg_sm.h` declares `smVcntInitG(OvLib ovl)` with a type no R10.1 header defines (`OVLIB` exists,
  `OvLib` does not), a bug in the SDK itself
- Parsed: 2,372 function prototypes, 423 structs. Applied: Boku 216 of 1,157 named functions,
  Crazy Taxi 143 of 546; the rest are library internals (`mw*`, `kmi*`, `vmsfs_*`, `mpdrv_*`,
  `sd*` internals) that no public header declares. Pool words pointing at prototyped functions
  typed (Boku 795), every pool word pointing at a function marked constant (7,303)
- Effect: `pPVar2 = (*PTR_pdGetPeripheral)(0x12)` now carries `PDS_PERIPHERAL *`; the decompiler
  does not fold the constant pool pointer into a direct call, so the call keeps its pointer name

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
  game's own `vmsfs_fopen`) made the library compile, and the byte comparison keeps only what matches. `tools/5-generated/sdk_source.py` also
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

### Finding functions, slow draws, hand cases (with Virtua Tennis, 2026-10-31)

- **A table of words is not a function.** Crazy Taxi `0c089f4c` (52 bytes of pointer words and small numbers) began with a word that decodes as `bt` and was accepted by `boundaries.py`, listed, drawn and never proven. `boundaries.py` now rejects a candidate with a conditional branch that leaves it backwards (and no longer crashes when the target is before the executable). Test: `tests/findfuncs`. Existing entries it flags (6 in CT, 6 in VT, 8 in ZR) are `_tail` pieces and shared-tail SDK entries: pieces of a function that starts earlier.
- **A "Timeout" in the draw is not always a runaway loop.** The build limit is `max(60, size/8)` s times `GEN_TIME_FACTOR`, and with 10 parallel jobs 11 Virtua Tennis functions (464 to 1766 bytes) ran out of the 60 s. Run again with `GEN_TIME_FACTOR=10 --jobs 3`: 10 of the 11 were proven (the biggest, 1766 bytes, took 1628 s). Try the factor before writing hand cases. `gen_equiv NAME` skips a function whose C already exists in `src/` (it counts as defined); `--known` selects the already-proven ones, it is not "force".
- **Hand cases (handcase.py, equiv.py): register values are big-endian hex ("r4": "0C600000"), memory bytes in `poke` are little-endian.** Writing a register little-endian turned a size of 16 into 0x10000000 and the original ran past 2,000,000 instructions (FUN_8c08a936, FUN_8c0de3cc). Fixed-count loops need no cases; a loop whose count comes from memory or a register needs the count set small; a wait-for-flag loop needs the flag set so it passes at once.
- **`ldc sr` and `rte` in the simulator.** `sh4sim.py` stopped on any change of SR.BL ("not modelled"). The simulator has no exceptions, so BL is now kept as a bit (it reads back through `stc sr`); a change of SR.RB still stops. `rte` is modelled as `rts` plus SR = SSR (SPC and SSR start as the return address and entry SR). Tests: `tests/srblock`, `tests/rte`. An interrupt handler is written in C with `#pragma interrupt(f)`.
- **The generator reads the current SR where the original restores the saved one.** Virtua Tennis `FUN_8c0f8100` (stc sr at the start, ldc of that value at the end) came out as `set_cr(get_cr() & ...)`, which leaves BL set. Written by hand with a `saved` variable it is proven (src/gen_zk.c). Open: fix the generator to keep the value read at the `stc`.
- **Two functions are interrupt handlers, one a stub:** Virtua Tennis `8c1fc77c`, `8c1fc7d0` (push r0/r4/r5/pr, call 0xAC004000, `rte`), `8c1fc7cc` (a bare `rte`, proven), `8c1643a0` (a `bra` with a `bsr` in its delay slot, 4 bytes, not a function a compiler writes).

### Step 10: a native port whose play frames lacked the world (2026-11-18)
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

### Step 10: the port built the Virtua Tennis way, from boot to play (2026-11-19)
- The port: Virtua Tennis's runtime (`port/runtime/`), its addresses moved to Crazy Taxi's, the SDK's C placed in `sdk/<library>/`,
  the hardware drivers marked in `sdk.txt` (`hardware` lines) and left to the runtime. 1,588 files compile, 50 console functions are
  stubbed (47 hardware), no function without C is called. It runs on Batocera (x86-64, SDL 3, Mesa) and in the build container.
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

### Step 10: stalls, the save file, the pause screen and the street objects (2026-11-20)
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

## Virtua Tennis

### USA, MK-51054 V1.001: the run and what it showed (2026-10-12)
- Run: 2026-10-12 (v0.5) and later sessions, on macOS (Docker), started beside Crazy Taxi for a combined mod
- Executable: 2,084,052 bytes, linked at 0x8C010000; SDK by banners: R10.1 (25 of 30 library builds match R10.1/R11b;
  ADXT 5.66 is R9 only)
- Functions: 3,232 at kick-off; named: 1,250 at kick-off (SDK tables, the masked SDK pass with the Shinobi listings, the
  NAOMI library block, Crazy Taxi's shared names); the NAOMI sample programs named 126 more; build: MATCH
- Shared code: the NAOMI library and C runtime are byte for byte the same as in Crazy Taxi: 31 Equivalent functions
  carried over with `port_equiv.py`, each re-checked on this game's bytes
- SDK source (2026-10-14): 280 functions reproduced by the Shinobi and Kamui source dumps. Unlike Crazy Taxi, Kamui
  partly matches here (34 functions), so the two games were linked from different Kamui revisions
- Model map: 1,644 textures through the executable's lists; the HUMAN, SSELE and WTC_MAIN texture lists not found.
  Audio map: 1,546 sounds, about 83 minutes
- What broke or surprised -> what changed:
  - Two identical copies of the overlay lock functions; the signature name landed on the copy the overlay code does not
    call -> each copy gets its own name (`ovLockCs_8c200114`)
  - `gdFsCreateHnG` has its literal pool in the middle: `functions.txt` listed 92 of its 112 bytes in both games, and the
    port missed it (the pool and filler differ between the games) -> sizes corrected, ported by hand
  - `pdExecPeripheralServer` was listed with a data table after its 12 bytes of code, which `classify.py` read as
    control-register instructions -> size corrected, a `D` line for the table
  - The committed list counted 29 functions whose C an earlier port had overwritten -> ported again; `port_equiv.py`
    keeps what a port file already holds, and drops the C and cases of a function that does not pass
  - Three library functions are different builds in the two games: `nlCosf` and `nlCosh` (each constant one bit
    apart) and `nlRenderTextureInit` (this game also sets a ready flag) -> each game's own build in its own file
    (`vtsdk_g.c` here, `sdk_f.c` in Crazy Taxi), outside the port files
  - Callees the port cannot map (reached by a branch, not a pool word) -> named the same in both games
    (`nlFogTableSet`, `nlSpriteLoadTextureOnce_Sub`)

### Steps 8 and 9: a build with no spare room (2026-10-30)
- No filler before the game code (Crazy Taxi's 49 KB absorbed its 1.12x C): the C must fit at about 1.0x of the original.
  Generated C is 1.15-1.20x here as in every game (the frame array of the flat form, not the SDK, not structure), so the layout
  shifts instead (`layout.txt` `shift <bytes> <end>`, `tools/8-build/shift.py`): the kept block, the SDK, the BSS and the heaps
  move up by 0x28000, every reference into them follows (C literals, kept words, SDK pools, defined names, the entry stub).
  Fits with 42 KB spare.
- What broke, in the order found -> what changed:
  - The kept block was built from C (the NAOMI library inside `game`) -> functions inside `keep` are not game functions
    (`layout.moving`). Nothing then defined them: 3,329 calls linked to address 0, the game never left the BIOS -> each kept
    function is defined at its address, and `cbuild.py` now stops on an undefined name.
  - Byte tables read as pointers in the kept data (`07 07 08 08 | 0b 0b 0c 0c`) -> skipped and listed.
  - Pointers to moved functions written `_name+H'80000000` (right for a game linked at 0C) wrapped to the 0C mirror in a game
    linked at 8C (main called at 0C102D3C) -> `relocptr.py` and `relocasm.py` add the mirror difference from `BASE`.
  - A bigger 1ST_READ.BIN moved by `disc_patch.py` to free sectors at LBA 45100 was never started by the boot code (data,
    sector headers and the directory record all correct) -> it grows in place when it is the last file.
  - Stuck at the licence screen: sysInit called the trampoline gdFsInit with none of its four arguments; gdFsInitG took a
    leftover file count and cleared 84-byte records across memory -> the dropped-arguments check of step 8, 13 functions
    regenerated, 4 calls fixed by hand.
  - White screen: code the analysis never made into functions, reached through the data block, built as table pieces whose
    pool loads land outside them (a jsr to 0009420B) -> `missed_funcs.py` (step 2, added after this repo passed it) lists 579
    such regions in the game code.
  - Stuck at the Sega screen: 11 more such functions, missed because `boundaries.py` read 8c candidates outside the file (no
    mirror) and 4 were named only by the C (a call to 8c0c4c84, floats at 8c089f00 with a function behind them) -> the
    candidates go through the mirror, `missed_funcs.py` also reads the C's numbers, and `audit.py` lists every table piece that
    holds code. The 464 functions listed after step 5 had never been drawn: built as original instructions, not C.
  - A `mova` to a float pool inside cameraExec made a 13 KB table piece, everything up to the next entry -> a number inside a
    function's listed bytes copies only its run of pool words (44 bytes).
- Ruled out on the way: a "578 KB overwrite" in a RAM dump was an artifact of bulk reads through the 8C mirror (read at 0C,
  as `gdbsnap.py` says); the Flycast GDB build boots with reios, not the real BIOS.

### The last few percent: what blocked the remaining functions (with Zombie Revenge, 2026-10-27 to 2026-10-28)

VT went from 95.5% to 97.5% of functions (148 to 76 left), ZR from 94.6% to 96.3% (221 to 150). Almost every blocker was a gap in a
tool, fixed with a test and ported to every decomp; only two functions were patched by hand, and both causes are now in the tools.

Findings, each with its test:
- Leftover registers compared (equiv compared_arity): a call was compared on the registers the caller's file declared, or all of
  r4-r7 with no prototype; a callee taking only a stack structure (vecSub(Stk5), camWorldToView(Stk4)) was compared on leftovers.
  Now a defined callee is compared on exactly its definition's registers. tests/structargs "leftovers", tests/equiv "extra".
- Words pushed below a structure copied to SP (gen_core do_call): the result pointer pushed in a jsr delay slot is word 0 of the
  callee's structure; it was taken for a spill and word 0 was never set. Integer pushes are now also stored in the frame (as float
  pushes were), and words pushed below a copy join the structure. 10 VT functions (effFootDust, screenSegVisible...).
  tests/gen_equiv retptrpushfn, retptrpush2fn.
- Plain-int stack words (bodyCreate(int a4..a12)): words pushed and copied to SP are passed from the frame, every word the definition
  takes, not only those its code reads directly; byte-mover copies of any size count as structures (three shorts, 6 bytes).
  tests/gen_equiv intstackmixfn, intstackshortfn.
- Phantom parameters (gen_drv): registers read up to below r7 plus two or more stack words are declared (int a4.., StkN s), not with
  phantom a5-a7 that callers were then compared on (sprPutAtAlpha, screenProject, cpuInFan). One stack word stays a8: a one-word
  structure goes in a register and padding it compares callers on their own locals. tests/gen_equiv phantomstkfn.
- A call to the function itself: its own definition is the prototype in the file and took more than the call set; the call goes
  through a cast now. tests/gen_equiv selfcallfn.
- Duplicate and C++ names (dupnames.py): a 6-byte stub with its target's name became thunk_<name>; callers follow to the copy their
  original calls (kmiWriteRegister: 11 ZR functions linked to the stub); a definition keeps the name (the stub runs into the body it
  was written for); C++ signatures (restart_t404(void)) become the name up to the bracket; of two entries at one address the one
  running into the next function is dropped. tests/dupnames.
- Stack addresses inside a buffer handed to a call are compared as the stack (nlSetBackColorZ). tests/stackbuf stackaddr.
- A register read and then only changed in place is an input of the routine's own convention (classify register_inputs): ZR's
  FUN_0c0f1ef4 and three neighbours keep a vertex buffer pointer in r12 (add #28,r12, stores through it, return with it 32 bytes on);
  `add #28,r12` had counted as a write, and the reader wrote C storing through an unset temp. Now in-place changes (add, sub, shifts,
  dt) are uses, zeroing idioms (xor r1,r1) still writes. Newly "no C form": 35 VT and 99 ZR routines (Ninja's nl_objasm_* and
  display*_nc_* senders, the compiler's copy helpers), none of them proven before. tests/regconv.
- Drawn cases that read outside RAM through the stack (a local table at a huge index, wrapped; or just past its top) are dropped:
  the original runs again with the stack 0x300 lower and an access that moved with it is no game input; hardware registers do not
  move, so the checker stays as strict. tests/wildstack. Likewise a case whose original reaches a mirror of main RAM (0D000000-
  0FFFFFFF, the simulator's stack aside) through a stray pointer: the simulator takes it for a device and compares those accesses in
  order, and the compiler reorders loads (cpuSglAimTable: 0E6E76C4 and 0E6E7610). 14 of its 36 drawn cases were of that kind.
  And a case whose original reaches outside RAM in a 16 MB region the function's code names no address in: a random word drawn as a
  pointer (selCursorInput read 103C3B4C, its C 1E29B898). A function naming any hardware address had every such access compared;
  now only the regions it names. 11 of 12 VT and 7 of 15 ZR functions failing on device accesses were proven at once.
- The label limit: SHC stops at about 512 labels in a function ("3018 overflow", with or without -optimize). The flat form drops
  gotos to the next label and labels nothing jumps to (cpuSglHitCheck 581 to 314), and a function still over 480 is written as a main
  function and parts sharing one int array of state (splitflat.py): cpuChasePlan split by force at 150 labels stayed Equivalent on
  its 108 cases; cpuSglAimTable (865 labels) compiles, returning r0 (not fr0), and is Equivalent on 127 cases, 4,994 of 8,252
  instructions after six directed passes (a pass takes seconds once the function compiles). tests/gen_equiv ifelsefn_flat, tests/splitflat.
- Liveness across a jmp to a constant inside the function: the flat form wrote a register back only where live, and a jmp's delay
  slot had no successor, so a load folded into a test was never written for the test after the jump (cpuChasePlan: cmp/eq #4, jmp,
  cmp/eq #2 on a stale R0). tests/jmplive.
- Directed cases: the second operand of a compare was flipped the wrong way (1.0 > Ball+48 got -1.0); a function that then differs in
  its return value alone is written again with the other return kinds, and step 5's own retry tries r0 and fr0, not only void.
  cpuSglHitCheck went from 28 to 1,208 instructions covered, and was wrong (returned nothing) until then. tests/directed, deferred.
- Reasons kept whole (ledger, compile errors, read refusals cut to 40-600 characters or one word) and differences that name the first
  differing call, write or access instead of cutting each list at 200 characters. tests/ledger, tests/diffmsg.
- Build: the object cache's key needs the file's name (SHC writes it into the object: u019.c, a copy of gen_xx.c, got gen_xx's object
  and the fit crashed), the headers a file includes, and the compiler. tests/ccache.

Passes that did not hold: a checker change makes cached passes recheck only when their file is checked again. 6 VT and 17 ZR
functions passed under the old checker and differed under the new one; written again with the current reader (--regen) all came back
Equivalent. Expect more of these as files are touched.

Method that worked on the hard ones:
- Directed cases (--direct) before trusting a pass on a big function: 1% coverage passes hid wrong C in three of them.
- Where the C and the original part ways: write the function in the flat form (a label per block of the original) and run a copy of
  the C that stores each label's address as it passes; the first block where the two lists differ is the wrong branch
  (cpuChasePlan, found in minutes).
- Cut points (the instructions every path passes) show whether a big function splits along its code; playerControl (21 KB) and
  cpuSglAimTable (18 KB) do not (one 18 KB region each, shared blocks), hence splitting the C instead.
- Costs that did not fit the estimates: reading playerControl ran 26+ minutes without finishing; drawing cpuSglAimTable took 106
  minutes against an alarm of 38 (the drawing alarm does not bound it as stated: open), its check 55 minutes. Long silent runs on an
  outlier tell little; read the code first.

Drawing timeouts on loops over drawn data (Zombie Revenge, 2026-10-28). Random memory gives a loop a count of 0 (dt wraps it to 2^32)
or garbage pointers, so every candidate runs to the step cap (0.35 s each, hundreds per function) and the 60 s alarm fires before a
case is kept. directed.repair mends a failing case at the source of the bad value (provenance / apply), in rounds: a dt counter at
the cap gets 2; a pointer that reached outside RAM gets a fresh zeroed block; a run ending on a branch to itself (the game's own stop
on data it rejects) gets the word the last tst / cmp/eq compared changed so the test goes the other way (unhang). gen_drv.mend calls
it at most 16 times per function and gives the words it set to the next candidates before their first run (without that reuse
FUN_0c05265c still timed out: 16 repairs, the rest at the cap). Tests: tests/repair (wrapped count + null pointers; deliberate hang).
- 10 unproven timeouts with a dt loop + FUN_0c05265c: 6 proven (FUN_0c05265c 34 B in 19 s, then FUN_0c0cac3a and FUN_0c0c9d34 after
  the hang rule, 3 more on the first run).
- Left: FUN_0c0be054 (the dt count is a stack local, computed: no drawn word to set), FUN_0c082cfa (the bad pointer is its own r4
  argument), FUN_0c062034 (finishes on the zero case in 30 steps: the time goes elsewhere), FUN_0c0cbafc, FUN_0c0b6aa8 (not read).

playerControl (Virtua Tennis, 21,482 B, 2026-10-28): the reader ran 26+ minutes without finishing on it; a profile put 54 of 60 s in
gen_cfg's dominator sets (a full set per instruction, about 10,000 of them, iterated to a fixpoint, post-dominators in the slow
order). Dominator trees (Cooper, Harvey, Kennedy) with a preorder-interval test give the same answers (tests/cfgdom, 300 random
functions against the set equations) and read it in 13 s. Step 5 then took 81 s: Equivalent on 61 of 9,031 instructions; five rounds of
--direct (about 35 s each) took it to 4,768 of 9,108 (52%), Equivalent every round, the sixth found nothing new. Also found: the step-5
alarm was an Exception, so the tools' own `except Exception` swallowed it and drawing ran on unbounded (cpuSglAimTable, 106 min against
38); Timeout is now a BaseException (tests/alarm).

Drawing timeouts on Virtua Tennis (2026-10-28), after the reader and alarm fixes: of 30 functions that were not drawn, emotKeysDefault
(10.8 KB) and resultSideDraw were drawn at once (all instructions run); playerPut, playerChooseSwing, selCursorInputC and sysVideoSelect
were drawn and differ (argument placement, a wrong pointer, an unaligned read on the C side). Repair rules added from two small ones:
- nlSetPaletteData (44 B): an argument shifted into an index (shll2 r4, a store at gPaletteData + r4), drawn as a pointer: index_source
  follows the address back through shifts and copies and sets the index to 0.
- emotFaceReset (176 B): the index is a call's answer reaching the address through add r0,r14; and no call answer was ever found on
  Virtua Tennis, because gen_drv.mend gave repair the range as 0C... while the code runs at 8C... (repair now takes the form from the
  trace, and mend sets the inline-call test). A call inside a loop has every answer from that call site set at once, and what a
  repair set in registers and call answers is reused by the next candidates (only memory words were before).
Both Equivalent. 15 small ones (150 to 2,252 B) still time out with these rules: each has a cause of its own, not one group.

A local's address pushed alone with register arguments (Virtua Tennis playerChooseSwing -> playerStartSwing, 2026-10-28): the reader
declared the call `(int, int, float, float, float, float, ...)` with the address as the unnamed argument, on the rule that SHC puts a
variadic argument on the stack. It does, but it also puts the last named argument there: compiled, `FMOV.S FR7,@-R15` went in the
delay slot above the pointer, so SP held fr7's value, the case filled the callee's buffer at the wrong place and fr6/fr7 of a later
vecDistXZf came out 0 (DIFFERS at call 5/55). A named int is no better: SHC puts it in the free r6. Written as plain ints instead (the
integer registers not set as 0, the address as the fifth int, which SHC passes at SP; tests/gen_equiv hiddenregfn): Equivalent, 497 of
1,026 instructions. Proven files still declaring that shape (VT vecSub(int, int, ...), vecMake(float, float, float, ...); 3 in Crazy
Taxi) passed the check with it: not rechecked.

A structure copied to SP gives fewer words than the callee takes (Virtua Tennis selCursorInputC -> windowFrameDraw, 2026-10-28): a
12-byte copy to SP, then mov.l r5,@(12,r15) stores a pointer just above it; windowFrameDraw's definition takes four stack words. The C
passed the copy alone (Stk3), so the callee's fourth word was whatever lay on the C's stack (8C185414 against the original's 8C343B54).
The reader now passes the remaining words from the frame above the copy, as many as the definition declares (its code may read fewer
directly; tests/gen_equiv copyframefn): Equivalent. Also found (playerPut, not fixed): the check fills memory through every call's
frame-pointing argument register, including ones a definition has only as placeholders (mtxGetWorldPos(int a4..a7, int a8) reads only
a8); the original's leftover r4 (sp+252) got the fill, the C's 0 did not, and the matrix read after differs.

The check's fills from mocked calls (Virtua Tennis playerPut, 2026-10-28): a case answers a call with words the callee "writes" through
an argument register (poke_arg) or through the word at SP (poke_stack, a structure returned by value). Four ways the fill landed on one
side of a check only, all found on playerPut (7,898 B), each now a rule in the simulator or the checker with a test:
1. through a register the definition only has as a placeholder (mtxGetWorldPos(int a4..a7, int a8) reads a7 and a8): fills go only
   through the registers whose parameters the definition's body reads (equiv.fill_regs; tests/equiv fill);
2. through a register holding a value, not an address (angDiff(0, ...)): only RAM / stack addresses get a fill (tests/fill value);
3. through the word at SP for a callee that takes no stack word and returns no structure (angDiff: the word at SP was the caller's own
   local, the address of the field it then read): no fill (equiv.no_stack_fill; tests/fill nostack); and for a callee with no
   definition, only when its code reads a stack word (nlScale(float, float, float); equiv.stack_fills);
4. through a word at SP that is a value (page 0 filled on the C's side): only RAM addresses (tests/fill stackvalue).
Found by running both sides of the failing case with a trace (the check's own runs, hooked) and following the first value that
differed back to the write that made it. playerPut then Equivalent. These change equiv.py and sh4sim.py, so every cached pass is
rechecked at its next check (deferred: nothing rechecked yet).

Two more from the same calls (Virtua Tennis, 2026-10-28), after the fill rules:
- Frame words above a copy to SP (the copyframe rule above) passed as an int went in a free r4 when no integer register was used
  (hudCallAdvDraw -> hudBarDrawAlt(Stk4, float, float): the caller's r4, stored at SP before a 12-byte copy, is the fourth stack word).
  Passed as a structure (Stk1), they always go on the stack: hudCallAdvDraw, hudCallGameDraw Equivalent.
- A fill through a register the caller did not set for the call (a leftover from an earlier one): the original's leftover r5 was an
  object pointer at circuitDrawMatchInfo -> sprSheetPut, the C's leftover pointer was in r6, the fill reached the object on one side.
  Fills now go only through registers set for the call, as the comparison already does (tests/fill leftover/set): Equivalent.
VT 98.8% (39 left) after the reruns of the 34 that differed: 17 proven.

More from the Virtua Tennis reruns (2026-10-28), each a rule with a test:
- A drawn case whose outcome depends on registers the function never set (callee-saved r8-r14, fr12-fr15 coming in): shopDrawCatPanel
  indexes with the caller's r10 for an a4 outside its compare chain; endingSceneDraw passes the caller's fr12 on a path that never sets
  it. No input the game makes, and the C has an uninitialised variable there. Drawing runs the original twice with other incoming values
  and drops the case when its calls (integer and float arguments), writes or result change (directed.unset_dependent; tests/unsetregs).
- A fill through a word at SP the caller did not store for the call (a leftover; endingSceneDraw: 8C125E09, odd, filled one byte into a
  table of the game's own data): fills go through the word at SP only when it was stored for the call and is aligned (tests/fill
  stackleft).
- Register liveness took a call to a block mover (_quick_odd_mvn) or a division helper as clobbering r0-r7: r6 set in one arm before a
  structure copy and passed after it was dead there, the flat form dropped the arm's store (stageSelNameDraw). They clobber r0-r3
  (tests/jmplive mover).
- A case that reads a caller-saved register after a call on a path that never sets it again (entryGridDrawCursors: a colour from r5
  after mathLerp, the check's answered call having left the caller's r5 in place): unset_dependent also scrambles r2-r7 / fr2-fr11
  after each answered call (r0/fr0, r1/fr1 carry results); such a case is dropped (tests/unsetregs aftercall/result). Five of the ten
  still differing then Equivalent.
- A negated difference: the reader wrote -(a - b) inline, SHC folds it to b - a (one fsub, no fneg): +0.0 where the original's fsub then
  fneg gives -0.0, passed to nlArcTan2 (vecAnglesTo). Compiled both ways to check: through a variable (t = a - b; t = -t, two statements
  so the temporary is not folded back) SHC keeps the fneg (tests/gen_equiv fnegsubfn). Equivalent.
- The after-call scramble now covers every call the original makes, also when the case gives no answers (tests/unsetregs "no answers"):
  entryGridDrawCursors Equivalent. VT 99.3%.

The biggest left on Virtua Tennis (entryCharaSelExec, 8,230 B, 2026-10-28), four causes in turn:
- Reading: gen_cfg.ijoin's search for the first common node of two arms called reach() for every pair (56 of 60 s of the read, over
  90 s in all). reach is now kept per node, and the first nodes come from one pass over the strongly connected components (the same
  answers as the pairwise rule on 1,500 random sets; tests/cfgdom reach). Read in 4 s.
- Drawing: every case spun in `for (i = 0; i < *(int *)0x8C287ADC; i++)` with a drawn count (cmp/ge, a backward bf). Repair now flips
  the ordered compares (cmp/ge, gt, hs, hi) from the loop's first pass: the count is set so the loop ends (tests/repair count).
- The long-cap retry (gen_drv.tests calling itself) reset the drawing deadline: 1,214 s against an alarm of 1,029 (tests/alarm retry).
- The unset-register check ran on the whole surviving pool (hundreds of a big function's cases, two runs each); it now stops at the 18
  holdout cases it needs.
Then Equivalent, drawn in 692 s. The same rules made entryPickRandomChara (150 B) Equivalent: a random index retried while the table
entry is 0 (no counter: repair takes the loop's own exit test), the index from nlRandom's float answer (followed through sts / ftrc to
the call's fr0, set to 0).
- rankNameEntryExec (4,938 B): "farg gap" at a call to fadeScreenStart(int a4..a7, int a8), fr6 set before it. The trim of argument
  registers to the callee's arity was skipped whenever words were pushed (they make r4-r7 positional), so a leftover float counted as
  an argument. Pushed words never make the float registers positional: floats are always trimmed to a known arity (tests/gen_equiv
  fivecallffn; hiddenregfn's expectation corrected: readstack1 takes no float, its fr4-fr7 were leftovers passed). Then Equivalent;
  directed rounds took it from 534 of 1,996 instructions to 1,988 of 2,014 (99%), Equivalent every round. The farg gap message now
  names the call (callee, float registers set, arity).

Virtua Tennis, the last fifteen (2026-10-28), what each shape needed:
- A return address overwritten by a stray store (_div64, kmyGenerateRegionArray, playerStartSwing, cpuBallPredict): a drawn index past
  the end of a local table writes onto the saved pr, the rts runs drawn data ("unknown instruction at 0C930100"). Repair finds the last
  mov store onto the slot pr was reloaded from (the prologue's sts.l is no mov store) and sets its index to 0 (directed.unclobber;
  tests/repair clobber). 3 of the 4 then Equivalent; _div64 still never finishes.
- A poll loop whose exit is a forward branch, closed by an unconditional one (vmsfs_c_dispatch): loop_exit now takes any conditional
  branch that went one way every time in the end of the run and whose other way leaves the loop (tests/repair poll). Helps
  colliObjResolve, kmiFLWCTRLStartDMAEntry, cpuPadHistory, sysVideoSelect through the same rule: Equivalent (coverage 31%, 40%, 13%, 72%).
- A state machine that dispatches on a field and goes round again (vmsfs_c_dispatch), a game loop (main) and a deliberate `bra .`
  after a test on a global the function itself set from a constant, decided by an earlier compare (kmyInitializeHardware): the exit
  branch goes both ways or its input is a constant the function stored, so no single flip ends them. They never end in the simulator
  because the environment never changes. Not fixed: needs a decision on "endless" cases (compared up to the step limit).
- directed.acceptable: a directed case is dropped like a drawn one when it reaches memory outside RAM or depends on registers never set.
  A directed round that finds a difference makes the check drop the function from tests/equivalent.txt; playerStartReactions was
  reported as proven for a while while it was not in the list. Re-checked: Equivalent again.

Functions that never end in the simulator (Virtua Tennis main, vmsfs_c_dispatch, kmyInitializeHardware, 2026-10-28). Crazy Taxi had
settled this with hand-written endless cases (bootMain, MainLoop, kmiInitializeDevice, gdc_CourseSetupAll, kmFlipFrameBuffer, the SJ*
traps, vmsfs_c_dispatch): both sides run to the step limit and the check compares what they did so far. VT's tool only produced those
for a function with no rts / jmp / braf at all. Now:
- A drawn case that runs to the cap is probed with directed.steady_state (the same pc and registers two cycles in a row, the same
  stores between): twelve such cases are returned as endless cases before the retry at 20,000,000 steps, which took minutes per run
  and made these time out. A long fixed count is not steady (its registers change every pass) and still gets the retry.
- Two steady cases past repair stop the repair (up to 31 s per case on main); the rest are probed for 20,000 steps.
- The check cuts an endless case's device accesses to the shorter run too, as it did the calls (equiv.cut_endless): compiled code
  makes fewer passes in the same steps.
- A loop whose only change per pass is a counter fails the steady test by design (it cannot be told from a long count). It is declared:
  endless.txt in the decomp's root, one name per line with the reason; main is listed (registers repeat every 107 steps, only a frame
  counter and a pointer derived from it change). These proofs are weaker than a finished run: the exit path is not exercised.

Virtua Tennis, down to three (2026-10-28), what each of the last six needed:
- cpuDblSignalPut: drawing evaluated a memory address as Python and stopped on C's `(a4 > 0x100) ? 1 : 0`. A balanced scan turns a
  parenthesised conditional with plain branches into a Python one (gen_drv._c_ternary; tests/addrexpr).
- circuitStatsCalc: two float words differed by 64 units in the last place. The original rounds ((float)i * g) * (float)f in that
  order; the C had folded the first product back into one expression, and SHC reassociates the chain. inline_single now keeps a float
  product that feeds another product as a statement of its own (tests/fmulchain).
- BupFailDialog: `--regen` after the endless handling (its cases are steady at the step limit).
- _div64: a mocked call's fill (poke_arg) is longer than the stack buffer it is given and runs onto the saved return address, so rts runs
  drawn data. Repair cuts that call's fill to the whole words before the slot (unclobber, tests/repair fillover). Not enough: the
  original still does not finish on the cases drawn after that.
- Repair now has a time budget per function (GEN_MEND_SECONDS, 12): on emotFaceMorph it spent 17 s a case. Still times out.
- cpuDblInit (1,548 B): functions.txt gives it one range, but the code pops its registers at 8c056a98 and, with no rts, runs on into a
  second prologue at 8c056aaa (push r14..r8, pr; add #-12,r15). The C's guard `(int)0x8C2FCC20 >= 0` uses a register constant from the
  first part, stale after the second part sets the register again (mov #1,r10 at 8c056ac2): the reader keeps a constant across that
  second prologue. Not fixed; a reader change inside one large function.

The last three on Virtua Tennis (2026-10-28), after which VT has no function left that can be C:
- _div64 (420 B): (1) repair looked for stores onto the saved return address; here a mocked call's fill (poke_arg) overran its buffer. It now
  cuts every overrunning fill of the run to the words before the slot, reading the pointer register after the call's delay slot (tests/repair
  fillover, which fails with the old read). (2) A function read in the flat form (labels and gotos) was never "loopy", so its values were
  drawn huge (0xFFFFFFFF into a 66-pass division): has_back_goto (tests/loopy). Still too few cases ended in the time given; a search over
  small values found 168 finishing vectors in 408 tries.
- emotFaceMorph (256 B): drawing timed out; a search with -1 among the call answers found 54 finishing vectors in 280.
- Both are proven with cases supplied by hand: cases-hand/<name>.json is the candidate pool for that function (gen_drv.hand_cases,
  tests/handcases), the original is run on each and the pick is by coverage, as Crazy Taxi did by hand.
- cpuDblInit (1,548 B): its code pops its registers at 8c056a98 and, with no rts, runs on into a second prologue at 8c056aaa. The structured
  reading wrote a loop guard `(int)0x8C2FCC20 >= 0` (a register constant) that is wrong. Read in the flat form (GEN_FORM=flat, as for
  cpuChasePlan) it is Equivalent. The structured reader's mistake on this function is not found or fixed; to write the function again
  use GEN_FORM=flat.
- Repair got a time budget per function (GEN_MEND_SECONDS, 12), and drawing skips repair for a declared-endless function.
State at the end: TOTAL TEST COVERAGE 71.9% (60.7% in the morning); the proofs of main, vmsfs_c_dispatch, kmyInitializeHardware and
BupFailDialog compare only up to the step limit; _div64 and emotFaceMorph rest on hand cases (158/197 and 116/116 instructions).

- Virtua Tennis build from C over budget (2026-10-30): `make c` reported 138,396 bytes over after the `keep` fix put the 900 KB data
  block (0C100E6C-0C1DCC88, 4,712 internal pointers, 319 into game code) back at its address; the earlier "fitting" build had moved
  it and silently dropped ~164 KB of game code reached only through it (CPU AI handlers not in functions.txt). A day of measured
  rewrites of the generated C (frame slots to locals, dead saves, boolean folds, struct-typed fields, hoisting, web renaming, fewer
  labels) moved the total by under 1% each; the shift idiom (19 instructions for one shad/shld) and the per-function frame pass
  gave ~10 KB. The cause that was there all day: VT's `layout.txt` `game` line spanned the whole executable, so the SDK range
  (0C1DCC88-0C20CCD4, 1,216 functions, +26.8 KB) and the NAOMI library and runtime (0C0EA1A0-0C100E6A, 360 functions, +18.8 KB)
  were compiled from our C at 1.3x; Crazy Taxi's `game` covers its own code only (342 KB) with a 49 KB `fill`, libraries outside, and
  fits. The user had asked to look at how Crazy Taxi was done; the comparison of the two layouts came last instead of first. ->
  Step 8 now says `game` is the game's own code only, with the library ranges of `sdk.txt` and the data blocks outside or as `keep`,
  and to compare the layout with a fitting game's before shrinking. Also found: 182 VT functions (128 KB) proven on rescue cases only
  (see Step 6 / tools/6-agentic), and a soundness hole in frame.py's passed-address window (fixed, tests/frame).

### Step 9: plays in the emulator, hangs on Start on the console (2026-11-06)

- Symptom: the build from C boots, shows the title and plays in Flycast. On the console pressing Start on the press-start screen
  freezes the game; waiting on the title for the demo and coming back also failed (black screen, the press-start screen never
  returns). The original disc plays there, so the fault was in the build. The Start hang is fixed (operator's test, 2026-11-06).
  The demo-timeout hang is not explained by the fix: open.
- **The debug overlay (the trick that found it).** Days of comparing the build with the original in Flycast (RAM and register
  state, hardware registers, DMA descriptors, the call set) found nothing, because the fault was in what the emulator does not
  model. What broke the deadlock was making the console say where it stops, with no debug cable: a layer
  (`mods/virtua-tennis/virtua-debug`, a patch over a copy of the decomp, the decomp itself untouched) that adds
  (1) a ring of one-byte breadcrumb ids, `dbgTrace(id)`, called at each step of the failing path (Start branch, file load, wait
  loop, loader phases), in memory the original leaves unused after its BSS (the build's BSS block covers it; cleared once in
  `sysInit`), and (2) a readout drawn by the game's own vblank callback, the one registered with `nlSetIntrFunction(1, ...)` and
  already run every frame, which writes six rows of hex straight into both video frame buffers: RGB565, 640x480 interlaced, 1280
  bytes a line, the visible one from FB_R_SOF1 (0xA05F8050), the other 0x400000 from it, only when FB_R_CTRL bit 0 is set and the
  offset is 0x100000 to 0x600000. A 4x6 hex font is computed in code (no tables, no string literals), so nothing depends on the
  game's scene, texture or text system, and it keeps drawing while the main thread is stuck in a loop that never draws. Rows: the
  interrupt count, the main-loop count and the frames since it last moved; the state machine's mode, sub-state and counter; the
  file loader's words; the ADX error count, the GD-ROM drive status, the last `ADXF_GetStat`; the trace count and the last 8 ids;
  the main-loop pass of each. A host build of the overlay against a fake VRAM (clang, `-std=c89`) was checked before the console
  run. One photo of the screen decided it: interrupts counting up and the main loop frozen (the CPU alive, the thread stuck), the
  last ids `32 63 31 62 63 60 30 1B` (wait loop over, file closed) and no `33` (the call after `sprStartLoad` returns): the hang
  was inside `sprStartLoad`. Later versions add one id per sprite texture (`A0`+n) and the SPC register (the interrupted PC) as a
  seventh row, so the next photo names the function. Rule of thumb: put one id after every call on the failing path and read the
  last one; the emulator cannot give this, the console can.
- **Cause: a library helper called without its register arguments (a fifth shape of the dropped-argument class above).**
  `sprStartLoad` ends with `bra sprStartInit`, which calls `logoBInit`. The original starts it with `r2 = 0x8C10E418` (source),
  `r1 = r15` (the frame), `r0 = 80`, `jsr _quick_mvn`: the block copy that puts an 80-byte sprite-rectangle template on the
  stack. The generated C was `_quick_mvn();`; the compiled call is `jsr @r3; nop`. `_quick_mvn` ran on whatever r0, r1, r2 held
  and the template, passed on to `sprInitRectF`, was never written. Flycast starts with zeroed memory and clean registers, so the
  leftovers were harmless there; the console's are whatever earlier code left. Fix (src/gen_e.c, one line): the struct copy the
  neighbouring functions use, `{ struct mv20 { int w[20]; }; *(struct mv20 *)(((int)stk + 12)) = *(struct mv20 *)(0x8C10E418); }`.
- Why the checks missed it: equiv.py compares a call on r4-r7, fr4-fr11 and the stack words, never r0-r2, and the proof excludes
  writes to the stack, so a missing copy into the frame is not an effect. The generator lifts `_quick_odd_mvn` and
  `_quick_evn_mvn` to struct copies and left `_quick_mvn` (a size in r0, any length) as a bare call. A scan of every function
  compiled from C for calls to the block-copy helpers without arguments found this one only. A second scan, the source address
  the original loads into r2 before each of 489 helper calls against the C, left 11 sites without it in the C: not confirmed
  (the function list merges functions there, `sndLoadStep` holds another function), open.
- Excluded before the overlay, so nobody repeats it (all on the original and the build, in Flycast, at the same moment): RAM and
  C-variable dumps at Start (identical but frame counters); every hardware register block (SH-4 CCR, BSC, DMAC, INTC, TMU; ASIC,
  maple, G1, G2, PVR, AICA: only time, frame parity and buffer addresses differ); the maple DMA descriptor lists; the
  render-to-texture surface descriptor and the PVR registers around `kmRenderTexture`; the 109 hardware-facing SDK functions
  called on the demo-timeout path (same set); a slow disc (300 polls of `ADXF_GetStat`); the kept SDK against the original (3,967
  of 3,976 changed halfwords are addresses or branch displacements, 1,607 of 1,613 address words point to the right new place, the
  other 6 are instruction pairs); the disc layout (`disc_patch.py` moves the first file's slot, no overlap).
- Found on the way, real, not on any failing path (open, build tool): `mbuild` cuts the SDK into units with a 32-byte zero pad
  in front of each. Two cuts fall where the original does not stop: `adxf_purge_all` (`rts` at 8C1F1904, its delay slot `add
  #4,r15` is the first word of the next piece, so the slot is the pad, opcode 0x0000, illegal on the console; its only caller
  `ADXF_InitCache_P2_` has no callers) and `vmsfs_c_fiber7` (`mov #7,r4` falls into `vmsfs_c_dispatch` across 16 zero halfwords).
  The unit builder should keep a piece with its delay slot and a falling-through piece with its successor.
- **Open: start the emulator with dirty state.** Flycast zeroes memory and registers, the console does not, and the class above
  (and any read of an uninitialised local or register) is invisible there. Two directions, neither done. (1) In `sh4sim.py` /
  `equiv.py`: run each case twice with different junk in r0-r3, the FPU registers and the stack below SP, and compare the original
  with the C; a difference is a hidden dependence, and this one would have been caught at proof time. (2) In Flycast through the
  GDB server: poison the registers and the stack at entry. Writing a pattern over all of RAM before the game loads made the
  ORIGINAL stop with an illegal instruction (0xA5 fill), so the regions must be chosen (only memory the game clears itself or
  never reads), and poisoning at entry does not reach a call in the middle of a function. Practical: the server answers no
  reply to a memory write over 0x400 bytes and wedges that instance (1 KB packets, all of RAM in 3 s); `Dynarec.Enabled=no` on
  the command line made no visible difference.
- -> the skill: the generator should lift `_quick_mvn` (r0 size, r1 destination, r2 source) to a struct copy or a loop as it does
  the other two; equiv.py should compare r0-r2 at calls to register-convention helpers; Step 9 should say that a console-only
  hang is found by an on-screen breadcrumb readout drawn from the vblank callback, not by more emulator comparison.

### The simulator against the console: hwverify (2026-11-22)
- Setup: a USB-serial board on the console's serial port (an SD-card adapter's plug), dcload-serial 1.0.7 built from
  KallistiOS's source, `scripts/dev/hwverify.py`: a function's own bytes and its cases run on the Dreamcast and in sh4sim, and
  the two answers are compared case by case. Callees are stubbed at their addresses and record their calls (target, r4-r7,
  the stack word) as sh4sim's mocked callees do; the words the original reads are poked first with what sim saw at the start.
- The loader: the stock dcload-serial starts a program with SR.BL set, so any exception is a manual reset to the boot ROM
  (SH7750 manual) and its own register screen never runs; after a crash the console was dead until the cable was replugged and
  the disc rebooted. Once BL was cleared, the handler's jump back into the loader left register bank 1 selected (its startup
  mask keeps RB), and the next program died before `main`. -> a loader build (1.0.7-cpc) with BL and RB cleared that sends the
  exception and its registers to the PC; hwverify reports `CONSOLE CRASH` with PC, PR and R0-R15.
- `nlUnitVector`, `nlVoidUnitVector` (fipr, fsrra): 66 of 72 cases differed. Unit vectors came out 1-2 ulps short of the
  exact result (-3 normalised: console `BF7FFFFF`, sim `BF800000`), and vectors with a denormal or NaN component came out NaN
  on the console where sim gave infinity. Three causes in sh4sim: fipr / ftrv / fsrra / fsca were computed exactly (the
  hardware runs them on one approximating multiplier block); a denormal operand was used as a tiny number (DN = 1 makes it a
  zero, so 0 * inf is NaN); and FPSCR 0x00040001, the games' value, was read as round to nearest -- RM = 1 is round to
  zero, and fadd / fmul / fdiv / fmac / fsqrt / float rounded to nearest whatever RM said. -> `sim/sh4fpu.py`, a port of
  skmp's bit-exact model (MIT, verified on a Dreamcast; the port matches the C header on 63,000 vectors); denormal operands
  are zeros with DN = 1; arithmetic is exact and rounded once as RM says (`tests/test_sh4fpu.py`, the console's words).
- Reads outside RAM: sim answers 0 for the boot ROM and anything unmapped; the console gives the real bytes. A case with no
  registers set walks a list from a null pointer (`FUN_8c08a978` reads 00000018) and the console loops for ever, without an
  exception, so the loader never gets control back. `courtUsaDrawNumber` indexed a table with a scripted call result and
  read 1738B170: the console returned 00001738 (open bus), sim 0. -> hwverify skips a case whose simulated run reads outside
  RAM (`NOT RUN`, the address named). The model is not changed: what those reads return depends on the bus.
- Gaps in the cases the console showed (not simulator bugs): many cases read 00000B5C / 00000B00 -- the game's globals
  through GBR, which the cases leave at 0; a local read before it is written (`panelMenuSprPutA` differed by 0x100 until
  hwverify zeroed the stack below the function, as sim's fresh stack page is).
- Open: `bodyLinePerp` takes another branch on the console (it calls 8C0F0700 first, three calls against sim's one);
  `FUN_8c01219e` hangs the console and reads nothing outside RAM.
- Method notes: the console is not a test bench -- a hang costs a replug and a reboot, so a change to the loader or the
  harness is checked on the PC first (the manual, a disassembly of what was built, the paths the change newly reaches) and a
  function that hung stays out of the next run until its cause is known.

## Zombie Revenge

### Europe, MK-51038 V1.000: the run and what it showed
- Run: skill `unstable` (`KICKOFF`); `status.txt` ticks builds from C, boots to menu, playable, stable
- Executable: 10299711 bytes, linked at 0C010000
- Functions: 5848, of which 5197 can be C and 160 have no C form; all 5197 are Equivalent C, total test coverage 68.5%
- Build: the movable build from the C (`make c`) plays
- What broke or surprised: "The last few percent" (with Virtua Tennis) and "Step 9 on Zombie Revenge", below

### Step 9: the game reboots after the loading screen, and how long it took to see it was not a crash (2026-11-11)
- Symptom: after player selection and the intro video the game shows loading, then the console restarts from the BIOS and boots the
  disc again, in a loop. Movable build from C, 3,595 C functions. The previous session did eight builds and kept no record.
- **It is not a crash.** Flycast prints its own log to stdout when it is started from a terminal instead of `open`:
  `"$APP/Contents/MacOS/Flycast" -config config:Debug.GDBEnabled=no <gdi> > flycast.out 2>&1`, nothing attached, nothing slowed. At the
  reboot it printed `SB/HOLLY: System reset requested` (hw/holly/sb.cpp). A CPU fault with SR.BL set would print `Fatal: SH4 exception
  when blocked`; it never did. So the console was told to reset, by the game's own code.
- The code path (read from the original and the C, not yet seen running): the load wait `FUN_0c0cbe74` (`ADXF_OpenAfs`,
  `ADXF_ReadNw32`, then polls `FUN_0c0cbf40` = `ADXF_GetStat`) calls `FUN_0c0e40ec(0,0x100A0,0)` and `FUN_0c010a30` when the status is
  4 (read error). `FUN_0c010a30` is the shutdown routine (`syCfgExit`, `gdFsFinish`, `syRtcFinish`, `pdExitPeripheral`, `syHwFinish`),
  ending in `syBtExit`, which jumps through the BIOS vector at 8C0000E0 with r4 = 1 or 3. The last samples before every reset were in
  `FUN_0c0cbf40`, with the handle valid and its status byte 2 (reading). The question that remains is why the read of that AFS file
  ends in an error on this disc. Not checked yet: the disc image (the new executable is 170,181 bytes bigger than the original, so
  `disc_patch.py` moves it into free sectors and repoints its directory entry; whether anything reads those sectors by position).
- Leads that cost time and were wrong, so nobody repeats them: a stack-argument mismatch in `kmiFBControl` (it is in the kept SDK,
  never built); built C writing to fixed addresses the relocated SDK now occupies (the build rewrites those literals to symbols,
  `A_0C23EB08` = 0C2685E8, a +0x29AE0 shift; the dump I read at the old addresses held code bytes, which proved nothing); a null
  ADXF handle (it is valid); `trapa #16` in `FUN_0c0cbf40` (no breakpoint on the exception vector ever hit).
- What the GDB server cannot do, learned the hard way: (1) a sampler that stops the CPU to read it makes the game crawl (8
  samples a second, the intro video "plays" frozen); (2) a RAM snapshot taken after the reset shows a machine the BIOS has already
  cleared; (3) Flycast keeps a client's breakpoints after the client dies, so the next hit stops the CPU with nobody to resume it (black
  screen); (4) killing a client between a stop and the continue leaves the CPU halted; (5) the reset itself is invisible to
  breakpoints that sit on the exception vector, `trapa` or `A0000000`. None of these would have been needed had the emulator's own log
  been read first.
- -> the skill: Step 9 should say: when the console restarts instead of hanging, run the emulator from a terminal with the debugger off
  and read its log before placing any breakpoint; a `System reset requested` line means the game asked for it, so look for `syBtExit`
  callers (`FUN_0c010a30` here) and the condition that reaches them, instead of looking for a fault.
- Found by looking for what the movable build does to the code rather than at the C (2026-11-11): `vmsfs_c_fiber7` (`mov #7,r4`, then the
  routine it sets up) is built as `mov #7,r4` + 32 zero bytes, 32 bytes before `vmsfs_c_dispatch`; the same class as the
  `adxf_purge_all` / `vmsfs_c_fiber7` entry above, still open then. Fixed in `movecheck.groups()` (scripts/tools/1-2-baseline): a function
  that ends without an rts/jmp/bra before its delay slot, or on a branch whose slot is the next piece's first word, stays with the next
  piece (a pool word at its end is skipped). Test `tests/movecheck`: fails on the old code, passes on the new; the four game repos carry
  the same file. NOT known to be the cause of the reboot above: no build has been made with it. A scan of the other copied functions
  found 40 that fall into a neighbour; the two checked by hand in the loading code (`FUN_0c0c82dc`, `FUN_0c0cc3c8`) are C-built tail jumps
  and were fine.
- **The likely cause, found statically (2026-11-11, not yet confirmed by a build):** the game's own heap runs from its header at
  0C52315C up to an end address kept as a plain word at 0C20B184, inside the C library's `FUN_0c20ad7c` (one 3,504-byte function:
  its literal area). Nothing in that function loads the word; the allocator (`FUN_0c0e2400`) loads its address from a pool. So
  `pointers.py` never made it a candidate, the split wrote it as two halfwords (`H'315C H'0C94`), and the movable build copied it
  unchanged: the heap start moved with the data (+0x29AE0, to 0C54CC3C), its end stayed at 0C94315C, and the heap is 170 KB
  smaller than the original. The chain that fits every observation: after player selection `FUN_0c0a5ac4` allocates 0x5020 bytes,
  the allocator fails ("memory allocation error !!" to the debug console), the buffer pointer at 0C249908 becomes (0 + 31) & -32
  = 0, the character file (0x13D or 0x13E, partition 1) is read to address 0, the drive errors, the file system reports -23 (a
  command answer -29 in state 6, `FUN_0c20f2c4`), the game's error callback `FUN_0c0cedda` calls the shutdown, and the console
  resets ("System reset requested"). Every pre-crash snapshot shows 0C249908 = 0.
- -> the skill: `pointers.py` rule `dataref`: a word inside a listed function whose address other code loads from a pool, holding a
  4-aligned address in the image, is an address. On Zombie Revenge it changes 3 decisions (this word and two self-pointing words at
  0C10BC48 and 0C10DB4C, stale in the same way); on Crazy Taxi and Virtua Tennis none. Test `tests/pointers`: fails on the old code.
  Lesson: the checks that came out clean compared the build with the original only for words some instruction loads; a data
  word inside a "function" that is only read by address was invisible to all of them.

### Where the skeletons stand, and a lead (2026-11-22)
Stopped after a first pass, not solved. What is known, so the next pass starts from it:
- Motions are the one entry of `MOT.AFS` (5,142,579 bytes at `0x80000`), the game's archive table calling it 319 entries (`0x013F0001`). The data is not compressed (zlib 60%) and reads as small signed 16-bit values (`0xC000` = -90 degrees): keyframed joint angles, no header or tag.
- No index was found for the 319 motions: not in the rest of the AFS (empty outside the one entry), and not in the executable (no ascending 319-entry offset table ending near the file size, no window of 319 sizes adding up to it).
- The lead: the executable's motion debug screen (`MOTION MAIN`, `MOTION SUB`, `KANSETSU`, `ANGLE X/Y/Z`, code around `0x0C0C1714` to `0x0C0C1C4C`, strings around `0x0C1E3B80`) reads a character record: the selected joint at +0x90, a joint array at +0x84. Its loader of the motion data and the character's bone tree are in the code that fills those fields. Reading that player is the way to the skeleton; a data-only search (tables, sizes, entropy) has been tried and gave nothing.
- The characters' parts are separate models in `POL.AFS` (entry 81 holds the playable characters); no bone tree is known for them.

### Step 9: file opens that passed nothing, through the file system's dispatchers (2026-11-15)
- The file-system layer opens files, reads sizes, changes directory and so on through seven small dispatchers (`FUN_0c210336` to
  `0c21045c`), each jumping through the table at `*(0C2393D0)` and passing r4-r7 on untouched. Never reading those registers
  themselves, they were counted as taking no arguments: their C passed nothing on and every C caller dropped its arguments (the file
  name, the 0, the info buffer, the sector range). ADX voice and music streams never opened.
- Fixed from the table's side: each offset names a driver function (`gdFs...G`) whose parameters say what every call passes. The five
  dispatchers that carry arguments take `a4`-`a7` and forward them, as the original's `jmp` does; the two ADX file opens and the
  program loader pass `(name, 0)`, `ADXSTM_OpenRange` its three, the three ADXSTM info reads `(a4, &info)`, `gdFsChangeDir`
  `(name, 0)`, and the disc-error handler is installed with the original's address. All Equivalent; the streams open.

## Boku Doraemon

### Japan, T-41802M V1.003: the run and what it showed (2026-10-05)
- Run: 2026-10-05 (v0.4) and 2026-10-06 (v0.5, on macOS and in Claude: same
  names)
- Executable: 978,148 bytes, linked at 0x8C010000; SDK by banners: no release has all 48 library
  builds (newest Shinobi 1.75, Oct 2000), closest R11b (26/48) then R10.1 (23/48); SDKs used:
  R10.1, R11b, 1.55J
- Functions: 3,034; named: 1,164 on 2026-10-08 (1,091 from nine SDK tables merged, 18 from a
  names table since dropped, the rest wrappers; 1,060 the day before with three tables,
  975 at v0.4 with R10.1 and that table); build: MATCH, also after setup.sh
- Text map: 2,155 strings (80 Shift-JIS, 1,962 with pointers); file tables: STORY.PAC (76 scenes,
  sector and length at 0x8C04B704), KAOGRA.PAC, STORYGRA.PAC; textures: 887 decoded, 222 not
- Missed functions: 860 candidates, plus 9 merged functions reached through tables
- C units: none yet
- Proof beyond the build: rewriting STORY.PAC's table let the story script grow past its slot
  (moved into the filler track, 10 KB bigger, a scene at 1.7x its budget); played through in
  Flycast and on GDEMU. The game's Catalan translation went from about 40% to 99% this way.
- What broke or surprised -> what changed:
  - The scene table was found by `file_tables.py`; tested blind on 6 other games: no false hits
    and no hits, so a missing row proves nothing
  - Per-release SDK tables named twin stubs (byte-identical code under unrelated names) by which
    release has which -> SDK tables are merged into one before applying
  - The cloud workspace dropped dotfiles and execute bits from the uploaded skill, and could not
    pull Docker images -> `template/gitignore` without the dot, `DC_LOCAL` for every script
  - 2026-10-08, four more SDK tables (R4, R1.42J samples, R1.42J, 2.00J): +122 SDK names on top
    of the 992 (measured in a scratch project): 86 from 2.00J (Sep 2000 libraries, the closest to
    this Oct 2000 game: Sofdec `MPS_`/`MPV_`, `mwRnv2`...) and 33 only from the R1.42J sample
    programs, whose Sofdec builds matched where no library did. Crazy Taxi: +7. More releases
    keep paying, each game by the one nearest its build date, and sample programs count

## Virtua Fighter 3tb

### US, MK-51001 V1.002: the run and what it showed (2026-10-07)
- Run: 2026-10-07, naming only (for another team's decomp; no repo kicked off), on macOS (Docker)
- Executable: 1,179,648 bytes, linked at 0x0C010000 (16,517 pointers; 11 at 0x8C010000); SDK by
  banners: none of the game's 6 library builds (Jan 1999, GDFS 0.53 of Aug 1998) is in any
  preserved release: it sits between Katana 0.40 and 1.0B2; SDKs used: 0.40 Release.4, 1.55J, R9,
  R10.1, R11b
- Functions: 1,906 at first (27% of the executable), 2,306 after seeding (32%); the other team's
  own baseline is 2,398 (37%): most of the executable is data
- Named (after seeding): 126 (97 SDK, of which 0.40 added 44; 22 from the Crazy Taxi decomp's
  NAOMI library names; 3 from a names table since dropped; 4 wrappers); before seeding, 97 of 116 signature names did not
  appear anywhere in that team's repo
- What broke or surprised -> what changed:
  - 1998 libraries use another banner form -> `banners.py` / `sdk_scan.py` read both; 0.40 added
  - A sister decomp (same developer's library) named what no SDK could -> "From another decomp's
    names" in `sdk-signatures.md`
  - The other team's best SDK matches came from an SDK sample program's ELF of the exact library
    version -> "sample programs" note
  - Analysis reached a quarter of the executable -> `seed_funcs.py` + `SeedFuncs.java`, coverage
    note in step 3
  - Tiny collisions (a video-player function name in a fighting game) -> suspect-name note in step 4
  - PC (Sega ALLS, 2023) version: a modern host engine around the arcade original, no symbols
  - More 1998-1999 SDK tables tried after that (R4: 1,035 signatures; R1.42J's 13 prebuilt
    samples with their link maps: 2,141; R1.42J's own libraries, unpacked from its InstallShield 3
    installer with `is3_extract.py`: 2,943): +0, +0 and +1 names. The game's libraries are in no
    preserved release; the tables stay for the next early game
  - Cheat codes (the Dreamcast-Talk CodeBreaker list, same release): 5 RAM variables named
    (both players' health, the round timer, the win counters), none of them in that team's repo
  - The 1998 Set 5.05 table from the Tower of Babel dev kit demo (below): +0, 1 ambiguous. VF3tb's
    Kamui is not Set 5's either

## Phantasy Star Online Ver. 2

### US, MK-51193 V1.004: the run and what it showed (2026-10-07)
- Run: 2026-10-07, stopped at step 1
- The boot file (157 KB, Shinobi 1.757) has none of the game's text: a core that loads the game's
  code at runtime (the disc holds 129 `.BIN` and 516 `.REL` files); the big `2_DP.BIN` (2.8 MB,
  SDK R9 exact) is the bundled Dream Passport 2 browser, kicked off by mistake before checking its
  text (kept as its own local repo)
- Ports checked for names: PC (no symbols, no `.pdb`), GameCube Episode I & II (no map; its extra
  `.dol`s are a web browser and its debug build), the GameCube decomp (9 game files, C++ classes
  whose names do not appear in the Dreamcast build): none carries names over automatically
- What changed: step 1 "check it is the game", runtime-loaded code named as a limit; "check for
  symbols first" in `port-symbols.md`
- What it would need: a second phase. The skill expects the whole game in one executable at a fixed
  address; PSO loads its game code into RAM at runtime from other files on the disc. Asked on the
  Dreamcast-Talk thread how PSO DC loads its code; nothing from the PC or GameCube builds carried over

## Illbleed

### Japan (Crazy Games), T45601M V1.003: the run and what it showed (2026-10-13)
- Run: 2026-10-13, on request from a Dreamcast-Talk member as a Spanish translation target; the
  Japanese release, as they suggested
- Executable: 1,391,108 bytes, linked at 0x8C010000; SDK by banners: libraries dated 1999 to Nov
  2000, no preserved release contains them all; SDK era: KAMUI 1.11, Shinobi 1.76, Ninja
  01100114, ADX 5.93
- Functions: 4,245; named: about 2,000, mostly Sega library code; build: rebuilds the executable
  byte for byte
- Text map: the executable has almost no text of its own (developer error messages). The game keeps
  its text in separate message files on the disc, one set per language (found from the file
  names), so nothing has to be decompiled to reach it; textures: 17,269 dumped to one page for a
  person to look through
- The disc also carries the Dreamarena online browser, a separate program: left out of the analysis
- What it showed: a translation here is doable, with four jobs the skill does not do for you:
  the message files are not plain text (their format has to be worked out); the font needs room
  for Spanish characters (ñ á é í ó ú ¿ ¡); Spanish runs longer than English and the game may have
  fixed buffers (a long-text test, as on Boku Doraemon, shows it); text drawn into images has to be
  found by eye on the texture page. The same four were solved on Boku Doraemon
- What changed in the skill: the text map lists every image (`images.tsv`) instead of guessing
  which ones have text

## Sonic Adventure

### Europe, MK-51000 V1.003: the run and what it showed (2026-10-15)
- Run: kicked off 2026-10-15 (skill unstable), on macOS
- Executable: 6,735,296 bytes, linked at 0x8C010000; SDK by banners: Shinobi 1.41, Kamui 1.06, Ninja 01000081 (Feb-Mar 1999),
  ntUtl 2.00 (Aug 1999), CRI ADX 5.5x
- Functions: 6,022 in the executable; named: 4,417 (1,088 at the kick-off); build: MATCH
- Overlays: 200 of the 232 disc files with code (stages, bosses, events, Chao), 21,074 functions, 12,483 named; 32 files out
  of scope, each with its reason in `overlays.tsv`
- C units: a matching decomp. 48.5% of the executable's functions (9.2% of its bytes) and 6,663 overlay functions in 1,045
  units rebuilt byte for byte; most of the C comes from the matching decompilation of the Japanese release
  (reshaped/sonic-adventure), ported to this release
- SDK source: 256 library functions whose bytes the supplied SDK source reproduces (`sdk-verified.txt`)
- What broke or surprised -> what changed in the skill: the game's own code matches an older compiler than the SDK units
  (SHC 5.1 Release 4 against Release 13) -> units can name their compiler (`+r04`, `SDK_R04_PATH`); most of the game's code is
  in overlays on the disc, each linked at its own address -> `overlays.tsv` and `build_overlays.sh`, the overlays
  counted apart in the progress report (`tools/overlay/progress.py`)

## Power Stone

### Step 9: from a disc that restarts at boot to playable on Flycast and the Dreamcast (2026-11-21)
- Start: the movable build from C (3,826 C functions) showed the licence screens and then hung or restarted. One day, seven causes,
  none in the game's C logic: four were wrong or missing entries in `functions.txt` and `words.txt`, two were tool gaps, one was an
  address in hand-written inline assembly. Result: boots to menu and
  playable on Flycast and on the console (the first disc tried there), STABLE not tested yet.
- Causes, in the order found, each with what showed it:
  1. *An interrupt routine cut in two.* `functions.txt` listed an entry in the middle of straight-line code (the SDK's interrupt entry:
     it saves the stack pointer, loads the interrupt stack and pushes the registers; the entry began at the pushes). The first half,
     after the previous function's literal pool, was listed nowhere, so its three pc-relative accesses into the second half were seen
     by no tool, and the build put the two halves in different units: 32 bytes apart with the unit pad, 4 without (unit alignment).
     The interrupt stack pointer was then loaded from a neighbouring word holding 0. Seen as: the program counter fixed on the
     dispatcher's `rte`; later, with the pad off, a stack pointer of 0 at a breakpoint; in a RAM dump, the nest counter's increment on
     the saved interrupt code (0x320 read back as 0x321). Fixed by one entry covering the whole routine.
  2. *A literal's half read as a load.* `shift._listed()` took every halfword of a function's listed bytes as an instruction, its own
     pool included: the low half of a pool long (0xD92C) reads as `mov.l @(disp,pc)`, and the word it points at, two instructions of the
     next function, became a pool word and was rewritten as an address. Seen as an undecodable word at the hang. Fixed in the tool: a
     literal that walked code loads is data (`tests/test_shiftpool.py`; 516 false pool words on this game, 2 new ones).
  3. *The sound CPU's driver rewritten.* 29 words of the ARM driver the game uploads to the sound CPU start with 0C, 8C or AC and were
     moved as SH-4 addresses. Fixed in the tool: `layout.txt` `arm <start> <end>`, every word inside is a number (`tests/test_pointers.py`).
     Real, and not what restarted this game: the restart was cause 1 all along.
  4. *Unlisted routines and a short size in the kept library.* Three small routines after a function's pool and one after another's,
     and a function listed 26 bytes short: each reads a pool in a piece the build moved by a different amount. Found by a scan of the
     map, not by a symptom. Fixed by four entries and one size; the four were then proven Equivalent by the generator.
  5. *Data listed as functions.* A 2,028-byte run of pointer tables whose first word decodes as `bra`, and 14 entries in the data block
     that are single pointer words or a pointer table. Inside a listed function only tight runs of addresses are candidates, so 62
     pointers were left as numbers; one was the texture descriptor handed to Kamui (error 4, and the library parks itself on its own
     `bra .`). Fixed by `D` lines.
  6. *Numbers taken for addresses.* 47 words of byte or packed data whose value falls inside the game code at no function's start
     (0C080408, 0C0C0C0C ...) were relocated. Fixed by `N` lines in `words.txt`. The newer classifier disagrees with the repo's on 3 of them.
  7. *An address written as a number in inline assembly.* A hand-written helper called the block mover through `.DATA.L H'0C0E7080`;
     the build rewrites C numbers (`0x0C...`), not the assembler form, so the call went to the old address, the middle of a C function
     in the new layout, where a `jsr @r3` called itself for ever (r3 = its own address) while interrupts kept the music playing. Fixed
     with the symbol (`.IMPORT __quick_mvn`, `.DATA.L __quick_mvn`) and the function proven again. 88 more such lines are in the kept
     library's C, which the console build does not compile.
- What was wrong on the way, so nobody repeats it:
  - The unit pad (each asm unit at its original address modulo 32) was blamed first, switched off, and made a setting. It was never
    the cause: it only made cause 1 miss by 32 bytes instead of 4. With the pad off the controller stopped answering (24 Maple
    addresses lost their 32-byte alignment), which is what the pad is for. The setting was removed again; the pad stays as it was.
  - "The repo's tools are older than the skill's" was the first theory and explained nothing: the file with cause 2 was identical in
    the repo and the skill.
  - A frozen map screen with tiles in a different order at every build was read as corrupt tile data. It was a transition effect
    stopped part-way by cause 7.
  - Sampling the program counter slows the emulator enough that a moment a few seconds in is never reached; a snapshot that polls
    every 10 ms missed twice. What worked: breakpoints placed once the game's own code is running (`bp --in <a range the start-up
    passes through>`), one on each call of the suspect function and on its return points, read as "which was reached last".
    A GDB-enabled Flycast shows "Starting" until a client connects.
  - The emulator's own log said `System reset requested`, so the restart was the game's choice (a failed file load ends in the
    shutdown routine), not a fault: read it first, as the Zombie Revenge entry says.
- Checks that found causes without a symptom, not yet tools (each would stop a build): a listed function holding address-looking
  words that are not candidates, or any `F` entry inside the data block (5); a pc-relative read from bytes no entry lists as code into
  a piece the build moved by a different amount (4, and 1 after the fact); relocated data words that point into game code at no
  function's start (6). The second, run without the map, lists about 110 more runs of unlisted code on this game: the same defect
  waiting for a layout change, and the function count is that much short of the truth. Generating entries for them automatically gave
  literal pools as functions; that needs `missed_funcs.py`, not a scan.
- -> the skill: `shift._listed()` and the `arm` region (done, with tests); Step 2 should refuse an entry whose first instruction is
  reached by falling through from unlisted code that is not filler; the build should rewrite, or refuse, an image address written
  as `H'...` in inline assembly.

## Power Stone 2

### The `recordparts` rule: a skeleton stored in the model file (2026-11-22)
A fighter's file is a container (a table of (offset, size) pairs, then segments); its model segments carry a 60-byte record table, one record per
bone (a part's offset, the parent index, the bone's three floats), found from two header words. The same skeleton, bone for bone, is kept in the
executable in the predecessor game (where `fileparts` reads it), so the tables are stored where each game's loader finds them. `recordparts`
reads them from the model file. Tested on synthetic containers (`tests/test_recordparts.py`).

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

## Jet Set Radio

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
- What the hand work showed, and the fixes (tested in the game's copy of the tools; not yet ported to the skill when this was written):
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
- Open when this was written: 199 functions left (82,406 bytes); the last three fixes are in the game's tools only.
- Draw timeouts are CPU time: two small functions (82 and 92 bytes) that call a nine-argument registration function timed out at the 60 s
  floor, and again at 240 s on a quiet machine (load 5); `diverge.py`, which has no limit, used 318 s of user CPU on the 82-byte one. At
  8 times the limit both were written and proved Equivalent (46 and 41 instructions, all of them). The all-functions retry had run at load 20-44
  and read many such draws as failures. The run now ends by printing a second pass for the functions that timed out, and only those
  (`secondpass.py`, `tests/test_gen_secondpass.py`).


### Step 5: hand-written functions from 199 left to none, and what the checker got wrong on the way (2026-11-25)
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
  calls or jumps to without an entry are all data. No build was run on this state.
- Of the 217, the generator wrote 202. By hand, 15: its draw timeouts (small task set-up functions that copy a table to the frame, quick
  by hand), a 15-state and a 24-state task it could not read, and ones that differed. Two were proven only by matching what the original
  leaves behind: one stores the address of a frame table in its object (the frame was padded to the original's size), one calls through a
  table with three registers still holding addresses (passed as arguments).
- -> the skill: a note in `template/AGENTS.md` to run the discover step for pointer-only routines in step 2.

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
- Where it ended, and what is still open: the function written again is Equivalent, 13 cases, 373 of 389 instructions; the build
  with it has not been run. Which other functions lost a copy to the same pass is not known.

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

## Not tied to one game

### Dev kit dumps (sega-dreamcast-info.com, 11 "Set 5" Katana kits on archive.org, 2026-10-08)
- Run: 2026-10-08, three kits opened (Tower of Babel 70 MB, Rage Software 0.2 GB, Eurocom 1.4 GB)
- The disk images are the studios' project folders (NBA Hoopz, Hydro Thunder, UEFA Striker), no
  SDK install on any of them; the recovered-files archives hold the useful pieces. By design: the
  dev box's own disk holds GD-ROM emulation images (`.HCD`/`.VDS`), the SDK lives on the Windows
  host, so no dev box dump will ever carry an SDK release
- Tower of Babel: the demo's `1ST_READ` (Sep 1998) and its Hitachi link map, linked against
  `C:\KTN505` (Set 5.05, Aug 1998); the map matches the binary (the start-up stub's jump). 1,005
  code symbols -> `map_names.py` + `ExportSigs.java`: 690 signatures, the earliest table there is
  (`nw`, `kmi`/`km`, `gd`, `vms`, `mpd`, `sd`, `sy`, `kd`, `bu`). Set 5 era only: VF3tb +0
- Eurocom: `Hydro.elf` (Jul 1999, 26 MB) is the game's ELF with a 23 MB DWARF-1 `.debug` section
  and no symbol table; a 60-line DWARF-1 walk gives 2,753 named functions with addresses, all
  Eurocom's own code (the SDK libraries were linked without debug info), so it is a named
  reference for a Hydro Thunder decomp, not an SDK table. `kmtransform*.c` are VideoLogic's 1998
  KMTools sample sources
- Rage: UEFA Striker DC betas without maps, PSX source in a zip, nothing to take
- Hydro Thunder (Jul 28, 1999 prototype, Hidden Palace / archive.org, 258 MB): its `HYDRO.ELF` is
  the kit's, byte for byte, and `LOO3.R2` (a data pack) embeds the Hitachi link map of the Jul 16
  build: 3,027 code symbols, 1,032 of them library code. `sdk_scan.py` on the ELF: 18/18 library
  builds = Release 8 (Europe), and 964 of those 1,032 names are already in the R8E table; the 68
  left are Eurocom/Midway wrappers (`Bup*`, `dc*`, `SN_*`). Nothing new to hash, two things
  confirmed: `sdk_scan.py` works on an ELF, and a prototype's data files can carry the link map
- Also pulled (`~/cpc/dreamcast/prototypes/`): Crazy Taxi Dec 3 / Dec 13 1999, Jan 14 2000 (the
  untitled "Dreamcast prototype" item is the same Jan 14 build) and VF3tb Jul 27 1999: only
  `1ST_READ.BIN` on each, no ELF or map; earlier revisions of the executable. A strings diff
  against the release still paid: Dec 3 keeps a debug readout ("Beta Version DEBUG ASCII") whose
  printf labels name the cab driver's struct fields (`ManType`, `Act`, `Mode`, `ParamA`, `ParamB`,
  `Addr`, `Frm`, `isIp`), and pairing functions build to build (pools, pool addresses and `bsr`
  offsets allowed to move) shows what changed late: Jan 14 differs from the release in 58 functions
- What changed: dev kit dumps added as extra material (link maps, ELFs with debug info, source);
  a DWARF-1 reader is worth a script if a second ELF like this turns up

### The generator's C against the library's own source (63 library functions, 2026-11-24)
- What was compared: library functions for which three things exist: the source, the original bytes in a game, and the C the generator writes
  from those bytes. 63 functions whose source reproduces the game's bytes exactly (59 from one game, the 4 largest from a second; 16 under
  100 bytes, the rest 100 to 474: neither pool has a function over 500 bytes). Both versions compiled with the library's flags
  (`-optimize=1 -size`) and measured on the compiler's assembly output. Sizes only: no generated C or edited variant went through the checker.
- The generated C is 1.27 times the original over the sample (11,768 to 14,948 bytes): 46 of 59 bigger, 2 equal, 11 smaller. The two functions
  over 350 bytes are 2.1 and 2.7 times: the excess grows with size, and the sample has almost nothing at the size where game code costs most.
- Where the bytes go. Each figure is one thing changed in a copy of the generated C toward the source's form, and recompiled; the counts of
  occurrences are pattern matches, not compiles:
  - a block reached both by a loop's `break` and by its normal exit, still written once per path: 506 bytes for four extra copies of one tail.
    One of the copies passed the frame by value to the same call the others did not, so a scan for exact repeats misses it;
  - an indirect call handed the caller's stack words as extra arguments: about 30 bytes a call (16 calls in 3 functions, 472 bytes). The
    original pushes an argument right before a call and pops it after; the frame made at entry holds locals. A structure passed by value is
    copied, not pushed, and must stay;
  - a field of a structure written as `*(T *)(base + K)` in a loop, also at offsets within the short displacement: the compiler keeps each
    `base + K` in a register or a stack slot. As members: 148 and 12 bytes in single functions; over the sample 15 functions smaller by 204
    and 7 bigger by 48, so it is a variant to keep when smaller, not a rule;
  - a result carried through nested `if`s to one `return`, where the source returns at each test: 66, 30, 6 and 6 bytes (17 to 29 functions
    have the shape). In one function the parameter ended in the frame and was reloaded 15 times;
  - copies that only carry what a scratch register held across a join and reach nothing: 104 and 18 bytes. The compiler keeps them, in saved
    registers when they are `register`;
  - the address of an array element, `(i * size + table) + off`, computed at every use where the source takes a pointer to the element once:
    76, 18, 12 and 2 bytes (13 functions, 55 uses);
  - `register` on every temporary cuts both ways: without it 13 functions are smaller by 162 and 13 bigger by 74;
  - frame slots left in the frame array though their address is never taken: 48 bytes for five slots;
  - leftover argument registers passed on, and parameters the original never reads: 10 to 44 bytes a function (a function with no parameters
    in the source came out with 12); removing unread parameters from the definition alone saves nothing;
  - smaller ones: the interrupt-mask builtin given its own mask and shift again (10 bytes a use, 9 uses); a call to a function of the same
    source file is a `bsr` in the original (6 bytes a callee, a matter of which functions share a unit, not of the C); an expression written
    out at each use (26); an arm under a constant condition (22); a multiply written as its shifts and adds (10); a signed remainder by 4 in a
    shape the fold does not know (6 each); a `!=` chain where the source has a `switch` (8).
  Nine functions taken through these changes one at a time ended at or near the original's size (152 to 92 against 92; 128 to 98 against 98;
  934 to 408 against 352; 1,046 to 556 against 492).
- Flags, on 16 functions, source and generated C: `-size` 3,608 and 4,946; no size or speed option 3,616 and 4,976; `-speed` 4,900 and 5,048;
  `-optimize=0` 5,194 and 7,150. Speed makes the source 36% bigger and barely moves the generated C: it unrolls counted `for` loops (one
  function 352 to 766 bytes, 7 calls become 19) and copies constant arrays inline; `for (;;)` with a `break` is not unrolled. Writing a loop as
  a counted `for` saves a few bytes under `-size` and costs 594 in one function under `-speed`. So a game built for speed holds unrolled loops,
  which a generator reads as separate blocks: a likely source of the repeated blocks and of the arms that differ only in constants (not
  measured on a game).
- How the library was written (75 files, about 28,000 lines): a pointer to the element as the first statement, then members; a `return` at
  each test, the shared clean-up written once (a `break` out of `do { } while (0)`, or a `goto`); counted indexed `for` loops, 360 against 63
  `while`; `switch` for state; exact-width types and narrow parameters, which the compiler homes on the stack; `register` rare and `static`
  common; calls hidden in macros (one is a call through a table of function pointers); `volatile` on hardware words; plain `%`, `/` and `*`;
  constant tables as `const` local arrays; almost no float.
- Found on the way: the reader of the source's definitions counts braces inside comments, so a function's saved source can end early (the
  byte comparison is not affected); the generator gives the same original call instruction different signatures in different copies of its
  block; three functions were refused as running off the end of their listed size.
- Nothing changed in the skill: the list is the input for generator rules, each to be written with its test.

### The generator's C against a game's own source, read twice (98 functions, 2026-11-24)
- What was compared: a small Dreamcast game whose C source is public, compiled here with SHC 5.1 and linked with the real libraries; the
  generator run on the result; source, original listing and generated C side by side for all 98 functions. Two readings, the second by a
  reader given the material and none of the first one's conclusions. Sizes only, nothing proven; some generated functions of this scratch image
  pass the wrong arguments (a callee missing from the function list comes out as a call by address carrying leftover registers).
- Sizes: generated C 1.46 times the original under `-size` (35,546 to 51,966), 1.88 under the sample makefile's release flags. By original
  size: under 100 bytes 1.04, 100 to 500 1.19, 500 to 1,000 1.51, over 1,000 1.65. 14 functions were refused until their listed size was cut to
  the last instruction (the next function's literals sat in the pool after them).
- Both readings, the same first cause: a pointer the code steps as it writes (`p += 8; *--p = x`, the vertex macros) comes out as a fixed base
  plus a growing constant, or a new temporary per run: 7,400 of the 16,400 excess bytes; one function 7,028 to 3,180 against 2,774. The
  compiler stops folding the constant chain past a nesting depth. A game that does not draw through those macros does not have it (0 matches in
  the game this was done for).
- Declarations: the compiler hands its saved registers to `register` variables in the order declared, and in a large function a `register`
  variable nothing names still takes part: 11 such lines cost one function 1,710 bytes, and ordering by use gave 4,138 over the sample. Dropping
  `register` everywhere makes the sample worse by 1,282; in the flat form it is essential.
- The compiler has two regimes: a generated loop compiled alone was smaller than the source's form of it (488 against 550) and bloated inside
  its full function. A test on small functions says little about the large ones.
- Smaller, measured: frame words in the array 806 net (the gate that chooses the form runs before the other passes and chose wrong where
  unfolded chains hid the gain); an element's address once 132 net; code after a loop once per exit 76; a void function's carried result about
  nothing; a same-file callee 58 in one function. No gain: float literals from the pool, members against casts, an index form for tables, a
  multiply for the shift chain, constants carried through switch arms. No waste in float operations themselves: it is values and addresses
  going through memory.
- Eight text passes stacked took the sample from 1.46 to 1.13. The second reader's account of the rest: the generator names values where the
  original has registers. One variable per register live range, updated in place; `register` only for what the original kept in saved
  registers; scratch values left inside expressions; nothing declared that is not named. All of it is in the binary.
- What changed in the skill: `order_registers` and `drop_unused_locals` as last passes (`tests/test_rewrites_regorder`,
  `tests/test_rewrites_unused`). The walking pointer and the register-shaped variables are generator work not started.

### The backlog: checker soundness and shared rules (from 2026-11-29)

No entry in this section was seen on a game: no game was built or checked. Where an entry names a game's files, they were only read.

- A runtime helper was any name with a leading underscore (`equiv.py`, `casesearch.py`, `diverge.py`, the drawer, the generator's call
  reads, `classify.callee_keeps`). The `functions.txt` of seven games (Crazy Taxi, Jet Set Radio, Power Stone, Power Stone 2,
  Sonic Adventure, Virtua Tennis, Zombie Revenge) have 8 to 65 such names each, 96 different ones: 17 are the compiler's
  helpers (`_divls`, `_quick_odd_mvn`, `_bfslu` ...), 79 are not: the C library's own functions (`_fmtout`, `_in_coss`, `_power`,
  `_xtostr`, `_calcnpw` ...), start-up routines (`_INITSCT`) and game or SDK functions named with an underscore (`_njDrawModelSub`,
  `_jtActionSet`, `_pd_peripheral_error`). Power Stone has helpers only; Jet Set Radio has 10 helpers and 55 others.
  A call to one of the others ran on both sides and was compared on nothing (arity 0, 0), so a C passing it wrong arguments was Equivalent;
  the generator read every argument register for it. The helpers are now a list (`tools/common/shcruntime.py`; not checked against the
  symbols of the compiler's library): division and modulo, shifts, block copies, string compare and copy, bit fields, double
  arithmetic and conversions. Any other name is an ordinary callee (`tests/test_runtimenames`). Checked on those seven games' code
  (`classify.no_c_form` on every underscore function): none of the 79 left off the list takes a register C does not pass (the only
  remark is double-precision code, in `_fmtout`, `_xtostr`, `_xti`, `_log10`), so no helper seen in a game is missing from it. Not
  run again: callers of those functions proven before must be checked again, and their cases need answers for calls that used to run.
The next four entries describe changes whose tests use made-up code. Their accounts of the old behaviour were not verified again.

- Jump tables were read in six places, each its own way: the checker's walk (`shdis.reachable`) followed tables of 16-bit offsets only;
  the classifier's walk (`classify.reachable`) followed none, so the size checks and every classifier rule saw no arm; the generator had
  one finder for `mov.w` / `braf` and one for `mov.l @(r0,rX),r0` / `jmp @r0`, and a third copy for the liveness. A table whose entry is
  loaded into another register (`mov.l @(r0,rX),r3` / `jmp @r3`) matched none of them: the generator wrote a call through the function's
  own table, `((int (*)(int, int, int, int))(t0))(a4, a5, a6, a7)`, and the checker, mocking that call the same on both sides, passed it.
  One reader now (`shdis.switch_at`): both table forms, any register, the count from `cmp/hs` or `cmp/hi` against a constant or a pool
  word, the table ending where its first arm begins; `shdis.reachable` is the one walk, and `classify.reachable` and the generator's
  `find_switches` / `braf_targets` call it (`tests/test_switchwalk`, `tests/test_abstable`).
- The walk also keeps the address a register holds (a pool constant, a `mova`, a copy, two ORed) up to a `jmp @rN`: a jump to the
  function's own code by another mirror, a pool word or its own label ORed with `A0000000`, stays inside the function, and a register set
  again before the jump no longer counts (`tests/test_switchwalk`).
- The checker's instruction total was the listed bytes minus the words any decoded pool load pointed at, minus the `nop`s no case had
  run. The float 0.01 is the words `D70A 3C23`, and `D70A` decodes as `mov.l @(disp,pc),r7`: the code that "load" pointed at left the
  total. A `nop` in a delay slot joined the total only once a case ran it, so the total grew with the cases. The total is now the walk
  from the entry (`equiv.instruction_total`), a body before the entry walked with it, the same whatever ran (`tests/test_switchwalk`).
  Not measured on a game: every function's coverage figure can change, and the proof cache does not carry over.
- The parts map (`parts.py graph`) gave a `braf` the next instruction as its successor and a `jmp` the shared exit: the first arm of a
  jump table read as the continuation of the jump and the other arms as code nothing reaches, and every delay slot of a return or a
  jump ran on into what followed it. The jump now goes, through its delay slot, to the arms `shdis.switch_at` reads, and a return's or
  a jump's slot leads nowhere (`tests/test_parts` TestTables).

The entries below come from reading the code and from small made-up routines and C files. They show what the tools did with those, not
that a game was affected.

- A mocked call leaves r4-r7 and fr4-fr11 as they were, so a register loaded with the same value before two calls and one loaded
  before the first only compared as equal. Call records now say which argument registers were assigned since the mocked call before,
  and one the original assigned and the C did not shows `UNSET` (`tests/test_mockscramble`). Overwriting the registers instead broke
  `tests/test_fill`. A correct C may now fail where the original wrote a register for another use; not measured.
- A `bra` to another listed function counted as taking no argument, and a call to such a routine was compared on none. It is now a
  tail call (`gen_core.tail_bra`, `tests/test_bratail`).
- A `jmp @rN` to a listed function loaded from a pool word was "not known" to `entry_reads`, and a caller declaring it `(void)` was
  compared on none of its arguments. It now reads what the target reads (`gen_core.tail_jmp_known`, `tests/test_jmptail`). A table
  jump and a register loaded from memory stay unknown.
- A short function calling a leaf that writes none of r4-r7 before handing r4 on counted no argument; `entry_reads` took every call to
  destroy r4-r7; a float register set in a call's delay slot counted as incoming. Fixed (`tests/test_handon`).
- `protocheck.py` did not recognise a definition with a return type other than the basic ones, or `static`
  (`tests/test_protocheck_types`).
- `protocheck.py` did not list a short call from a file declaring the callee nowhere, or only with `...` while its definition takes a
  fixed list (`scan_undeclared`, `scan_variadic`, `tests/test_protocheck_undeclared`). `consistency.py`'s `short call` list now has
  those callers too, under its existing condition (`tests/test_consistency_undeclared`).
- `protocheck.py` did not list a short call through a cast of the callee's name, or from a file declaring it only inside a function.
  Both are listed now (`scan_cast`, `scan_undeclared`, `tests/test_protocheck_undeclared`); a complete cast call is not
  (`tests/test_protocheck`), and an empty `()` declaration is still left alone.
- The drawer's values did not include `case` labels (read in the code; no switch it missed was produced). Labels are drawn now
  (`gen_drv.compared_values`, `tests/test_drawcases_switch`).
- Power Stone 2, one source file read before and after its fix (commit `022405a`): the C loaded the word a call pushes as a statement of
  its own (`*(volatile int *)0xC309BDC;`) and called `FUN_0c187cac` without it. `protocheck.py` lists this now (`scan_discarded`,
  `tests/test_protocheck_discarded`): on the file before the fix it lists 10 calls in FUN_0c0122e4, FUN_0c012cb8 and FUN_0c013848, on the
  file after it none. A device read in the same place would be listed too.
- Callers short of a stack word or a float, or of a register the original does not write, were on no list of `consistency.py`. Every
  caller `protocheck.py` finds short is now printed (`short, listed:`), never dropped and not counted as out of step, since some are
  harmless (`tests/test_consistency_listed`). Made-up files only; how many a game lists was not measured.
- A mocked call answered fr0 with one of 0.5, 1.0, 2.5, -3.0, 100.0 or 0.1 (read in the drawer's code). It now also answers each float
  the function's text writes and the float on either side of it, taken on the bits (`gen_drv.float_answers`,
  `tests/test_drawcases_floatedges`; the drawer tests pass). A threshold computed at run time is not in the text. Not run on a game.
- In a function with a loop the drawer dropped every constant above 0x100 but those just below zero, one tested with `==` too (read in
  the drawer's code). Constants used with `==`, `!=` and `case` are kept with one past each side; `<` and `>` ones are still dropped
  (`gen_drv.loop_values`, `tests/test_drawcases_loopconsts`; the drawer tests pass). A loop ending on `!=` can now run longer. Not run
  on a game.
- The generated switch over a jump table is on the scaled position (`case 0:`, `case 2:`; read in the generator's code), so its labels
  are not the values the function switches on, and only the number subtracted before the table reached the drawer. The values are now
  read from the original, from the bounds check's count and what is added before it, with one past each side
  (`gen_drv.selector_values`, `tests/test_drawcases_selector`; synthetic code). Not run on a game.
- A mocked call's fill through a pointer into the caller's frame had the case's length, whatever the object. The simulator now stops it
  where the callee's own run (on a copy of memory) stops writing, when that run returns and wrote there; otherwise the fill is whole
  (`tests/test_fillextent`; synthetic code).
- Every fourth candidate case of a function reading tables now gives each slot a list that ends in 0, -1 or a value tested for equality
  (`gen_drv.list_pokes`, `tests/test_drawcases_lists`). Neither was run on a game.
- The searches only `missed_funcs.py` had (pointers into gaps and bodies, prologues and tiny leaves in gaps, addresses the C names) are
  in `boundaries.gap_candidates`; `missed_funcs.py` prints them from there (same output on a made-up program) and
  `boundaries.py --discover --gaps` adds them (`tests/test_boundaries_gaps`). On that program `--discover` alone missed four of six
  placed routines. Not run on a game.
- The build's unlisted-routine check did not count an address kept in a local and handed on afterwards (`t5 = 0xC057824; f(t5);`). A
  local that is later a call's argument, stored to memory or returned before being set again counts now, read in the order of the text
  (`mbuild.passed_values`, `tests/test_handed_local`). A callback loaded only in a jump-table arm was already found by
  `boundaries.py --discover --values` (`tests/test_boundaries_arm`). Made-up code only; no game was built.
- Unlisted routines: `boundaries.py --discover --apply` repeats until a round adds nothing; `consistency.py` prints `D` entries that
  listed code branches or jumps to, that the C calls by address, or that it hands on and that decode as a routine
  (`tests/test_rounds_dentry`). Running the discovery after each generation is an instruction to the agent (`SKILL.md`, the project's
  `AGENTS.md`), not part of any tool. Made-up code only; not run on a game.
- C that calls a value it reads from inside its own function (a jump table taken for a table of functions) passed the check, the call
  being answered the same on both sides. `equiv.py` now fails it and `consistency.py` lists it (generated C also under `stale size`,
  which `--fix` drops) (`consistency.calls_own_table`, `tests/test_owntable`). Read from the C's text; the checker's path was not run
  with the compiler. Not run on a game.
- The checker compared the register the C declares, so a definition declared `float` whose original returns in r0, or the other way
  round, passed when both sides left the declared register alone. It now compares the original's register for the definitions
  `retcheck.py` refuses (`equiv.original_results`, `tests/test_resultreg`). A `void` definition whose original returns a result that
  another C file uses now fails (`equiv.void_but_used`, the condition `retcheck.py` warns on); a caller that is still assembly is not
  seen. Made-up code only; not run on a game.
- `ocbi`, `ocbp` and `ocbwb` ran as no-ops, so a C that left one out passed (the Step 5 entry on Jet Set Radio notes its four cache
  routines were not observed). The simulator records them and the checker compares each operation and its 32-byte line, in order among
  themselves, not against device or memory accesses (`tests/test_cacheops`). Made-up code only; the routines of that entry were not
  checked again.
- A generator fix reaches no function already written (the Step 10 entry on Crazy Taxi's `nlFloor`: generated before the fix, never
  written again). `tools/9-runtime/survey.py` lists what the generator writes otherwise, read-only (`tests/test_survey`); it takes the
  place of `regenone.py`, which also wrote the text into the file. Made-up code and a stand-in compiler only: not run with the compiler
  or on a game, its time not measured, and it cannot tell a generator change from a size pass or an edit.
- A frame record reached through a pointer kept in another one was compared only when it happened to lie above the record passed.
  The simulator now follows those pointers, up to four deep, and the checker compares what the callee reads there by the way to it,
  not the place in the frame (`tests/test_reach_nested`). Made-up code only; not run on a game.
- A float literal one bit off the original's constant (`3.6f` for `1.2f * 3.0f`) passes when no case shows it. The checker now warns
  on a passing function, also with `-q` (`equiv.near_floats`, `tests/test_floatonebit`). It does not fail. Made-up code only; not run
  on a game, so how often it warns on right C is not known.
- Entries, each on made-up programs; none run on a game:
  - a routine that saves pr, found behind a table of addresses, was refused as "a case of the jump" and never added; the plan now
    takes it (`boundaries.saves_pr`, `tests/test_boundaries_tablefuncs`). A target that saves no pr is still a case;
  - `checksizes.py` reports an entry that is, or holds, a case of another entry's table, and `--hidden` a routine behind a table
    inside the entry (`tests/test_checksizes_tables`);
  - a short entry running on into a listed function that something else reaches was "no rts in the body", and `--merge` took the
    two as one. It is a second entry point: said, not counted, not merged (`tests/test_checksizes_secondentry`). A data word that
    happens to hold the address counts as a caller;
  - `rawcalls.py` prints C that calls a listed function by its address (`tests/test_rawcalls_listed`). That such a call does harm
    was not shown: the build links the address to the function;
  - a function named like a runtime routine is left by the generator and counted with the functions that have no C form
    (`tests/test_runtime_defs`). The compiler's refusal of such a definition (error 2020) was not reproduced here;
  - a pool constant pointing at a routine in a gap or inside another entry was already listed (`tests/test_boundaries_poolprologue`).
- A table of pointers listed as a function was counted with the functions that have no C form (its words decode as code reading
  registers nothing set), so it was on no list. An entry with no C form that also branches to a place where no function is, is now
  left out of the report's table and listed by `remaining.py` for cleanup (`classify.likely_not_function`, `tests/test_notfunction`).
  The bytes of two such tables were copied from Crazy Taxi into the test; the tools were not run on a game. A table with no word that
  decodes as a branch is not caught.
- A call to a thunk that jumps through a table (the class of the file-system trampolines on Crazy Taxi, Virtua Tennis, Zombie Revenge and
  Jet Set Radio) was compared on its C definition, `(void)`: on nothing. It is now compared on the argument registers the original
  wrote for the call and did not read back before it (`gen_core.unresolved_thunk`, `gen_core.passed_unread`, `equiv.thunk_args`,
  `tests/test_thunkargs`). A value the caller read itself may be a scratch value and is left alone, so a dropped argument the caller
  also used is missed. A routine with a body of its own that calls through a pointer is compared as before. Made-up code only; not run
  on a game.
- The project's `AGENTS.md` now has `remaining.py` run after every generation, with the discovery and `rawcalls.py`: its last list is
  the entries that are likely no functions.
- The generator wrote a trampoline that jumps through a table as `(void)`, calling its target with nothing: its callers passed their
  arguments (fixed earlier) and the trampoline dropped them, the class fixed by hand on Zombie Revenge's dispatchers. It now reads such
  a routine in its pass-through form, taking r4-r7 and passing them on (`gen_core.run`, `tests/test_gen_tablethunk`). Floats are not
  passed on, and a trampoline that takes its table from r14 stays a function with no C form. The generated text only: not compiled,
  not proven, not run on a game.
- The checker printed how many of a function's instructions its cases ran, not which: wrong C passed in the part never run (the
  entries on `nlFloor`, on the title-screen hang and on Power Stone 2's case files). It now prints the original's addresses no case
  ran, as ranges, under the function's line and in `docs/equivalent.md` (`equiv.unrun_text`, `tests/test_unrun`). No verdict changes.
  Made-up code only; not run on a game.
- The generator wrote a float product inside the sum or difference it feeds, `f6 + (f4 * f5)`: the reader kept the product apart
  (`tests/test_faddsep`, after Zombie Revenge's one-bit differences) and the pass that folds a temporary used once put it back. That
  pass now leaves it (`gen_drv.inline_single`, `tests/test_gen_fproductsum`); the `use` line of `tests/test_fmulchain`, a control
  written before the fused operation was known, says so now. The generated text only: nothing was compiled, so that the compiler
  fuses the one expression is taken from the earlier entry, and the size cost of the extra temporary is not known.
  Looked for on six made-up shapes after it and not found: the generator regrouping a chain of sums, or moving a product out of the
  branches that compute it. A product computed once before a branch is written again in each arm, with the same operands.
- A trampoline to a routine that takes the address of its stack words (a variadic print) was written `int thunk(int a4) { return
  callee(a4); }`: its callers pass the pushed words (the Power Stone 2 fixes), and the trampoline dropped them. C cannot hand on a
  variable list of stack words, so such a trampoline now has no C form and the generator leaves it (`classify.variadic_trampoline`,
  `gen_core.run`, `tests/test_variadic_thunk`). No game record of this shape was found; made-up code only. Nothing was found behind
  "callees reading the caller's saved state".
- A mocked call's fill through a pointer into the caller's frame could reach the registers the caller saved on entry: with a smaller
  local in the compiled C, right under its saved return address, the C "crashed" and a correct function differed (the shape of
  Power Stone 2's 32-byte answer into a 12-byte vector). The fill now stops before the first saved register above the pointer, on
  both sides (`sh4sim.py`, `tests/test_fillsaved`). Made-up code only; not run on a game.
- Three readers still took a pool load from any word of a function, a constant after its return included: `sdk_identical.py` (it
  named two more words as filled in by the linker and left them out of the comparison with the library), `checksizes.py --inner`
  (the "loaded" word as an address handed on) and `classify.py`'s search back from a call for its register. They read reached
  instructions only now (`tests/test_poolreach`). The build's tools already did. Left as they are: the two that read bytes where no
  walk exists (unlisted gaps, seeding before a function list). Made-up code only; not run on a game.
