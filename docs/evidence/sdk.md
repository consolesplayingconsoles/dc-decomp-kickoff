# The SDK: the generator on library code

Measurements of dc-decomp-kickoff's generator on library functions. What is known about the library code itself is in
[dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md).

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
