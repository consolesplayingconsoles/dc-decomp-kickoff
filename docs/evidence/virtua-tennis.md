# Virtua Tennis

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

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

## Step 5: Incremental script-generated decomp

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

## Step 8: Build from C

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

## Step 9: Runtime repairs

See also, filed under step 8: [Steps 8 and 9: a build with no spare room (2026-10-30)](#steps-8-and-9-a-build-with-no-spare-room-2026-10-30)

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
