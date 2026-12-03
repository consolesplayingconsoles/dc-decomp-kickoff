# The SDK

The library code the games link: what it showed, filed by step as a game is.

## Step 2: Signature-driven baseline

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

## Step 5: Incremental script-generated decomp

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

### Four library strip walkers that differed on registers spilled around a call (Jet Set Radio, 2026-12-03)
- FUN_8c24f7f8, FUN_8c255f14, FUN_8c2503b8 and FUN_8c256b00 (Kamui strip walkers, generated C, proven on hand strip cases) DIFFERED on
  their call to FUN_8c25755c or FUN_8c257a3c: the original compared on 11 stack words, the C on none.
- The original: `mov.l r1..r6,@-r15`, `fmov.s fr4,fr5,fr9,fr10,fr11,@-r15`, the call, then the same 11 popped back into the same
  registers. These are SHC keeping caller-saved registers live across the call, not arguments: the callee reads nothing above its
  entry SP on its 15 cases, and its code has no access past its 324-byte frame. The checker compared every word pushed since the last
  call (`equiv.pushed_words`), past the callee's prototype; the C keeps the values in callee-saved registers and pushes nothing.
- A first reading blamed the generator's stack arguments, then the prologue's saves (11 also); both wrong. (The path in FUN_8c256b00
  runs through a routine Jet Set Radio's functions.txt does not list: docs/evidence/jet-set-radio.md, 2026-12-03.)
- Fixed: a word pushed for a call and popped back into the register it was pushed from after it, not stored over in between, is a
  spill (`sh4sim` `stackspill`, `Memory.popped`) and not counted as pushed. A word dropped with `add #n,r15`, popped into another
  register or stored over is compared as before (`tests/test_stack_spill`; `tests/test_stackwords_past_prototype` unchanged). With
  it, all four EQUIVALENT: FUN_8c2503b8 490 of 1267 instructions, FUN_8c256b00 492 of 1278, FUN_8c24f7f8 332 of 655, FUN_8c255f14
  334 of 665.
- On the way: `tests/test_mockscramble` failed on the new check of the registers handed back (`kept_changed`): its made-up
  original wrote r8 without saving it. The copy now goes through r1; the test asserts what it did.

### Two library strip streamers that store the caller's r9 (Jet Set Radio, 2026-12-03)
- FUN_8c24070c (776 bytes) and FUN_8c260efc (792 bytes), Kamui strip streamers, generated C on 40 hand strip cases each, DIFFERED on
  their first case: each vertex block stores r9 into the output (`mov.l r9,@r3` at 8C2407EE and 8C260FEE), and r9 is only set later,
  from FUN_8c27b774's result. On the first vertex the original writes whatever its caller left in r9; the C has an uninitialised local
  there, with a value of its own.
- Fixed in the checker: a case whose original changes with r8-r14 or fr12-fr15 it never set is run again with them filled as the unset
  frame words are (`equiv.saved_dependent`, `saved_mask`); the same path, and the values they reach are left out; a path that changes
  with them, and the case is set aside (`tests/test_equiv_unsetregs`).
- Then both failed on an alias variant (`output r7 over r4`: the checker's own input, the output pointer set onto the strip): the
  averaged position handed to FUN_8c279f68 was 0.6000 in the original and 0.6333 in the C. The r9 word, stored over the strip, was read
  back as a vertex index (0C80001A, the upper half of that word). The masks left out written bytes, call registers and stack words, not
  a call's buffer nor what the callee reads through it. Fixed: they do (`bufs`, `reach`). FUN_8c260efc EQUIVALENT: 82 cases, 386 of 388
  instructions (8c26111c-8c26111e not run), in `sdk/kamui/gen_qr.c`.
- FUN_8c24070c then differed on its closing vertex: 0.625 in the original, 2.125 in the C, at a float the r9 index had picked. The mask
  worked byte by byte, and all three reruns kept that float's top byte at 0x3F, so the byte stayed compared. Fixed: a store any byte of
  which changes is left out whole (`tests/test_equiv_unsetregs`). All 747 generator and checker tests pass with the three changes.
- Then alias case 81: the output over the strip's counts runs the original through 16,100 calls, and at call 281 the C passes the
  second and third vertices swapped. The C's own value in place of r9 (0x00034002), read back as strip data, changes which vertex comes
  next; none of the three fills changes the original's path, so no mask can stand for it. On the console the output is the store queue
  (the E0000000 and F0000000 tags, `pref` on the output), never over the strip: the variant checks an input the game cannot give.
- The mistake: three checker changes were proposed one after another to bring one function through. The first two serve any function
  whose caller's leftovers reach memory; the alias case was seen on this function alone, and was closed by hand instead: `t8 = 0` (the
  C's stand-in for r9) before the first store. EQUIVALENT: 82 cases, 378 of 380 instructions (8c24091c-8c24091e not run), in
  `sdk/kamui/gen_qu.c`, one line marked as written by hand. The tool gap is one line in `backlog/open.md` (alias variants that depend on
  an unset register or frame word give no verdict).
