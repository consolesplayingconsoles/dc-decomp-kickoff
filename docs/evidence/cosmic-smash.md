# Cosmic Smash

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Decomp-based project A: Native port

### Decomp-based project A: three runtime gaps between a build that ran to the first draw and one that drew (2026-12-27)
- State at the start: every function that can be C proven Equivalent; the native port, on the runtime of the kit, linked and ran through
  the game's start-up, its file loading and the vertical blank chain, then drew no frame.
- What stopped it, in the order met:
  - a stack overwrite in a function called from an interrupt handler (its saved return register was the handler's) -> the interpreter's
    save of the CPU state was one slot, and the handler's own code reached a safe point and saved again over it, so the outer restore
    put the handler's registers back -> the save is a stack; covered by the nested case of `tests/c/test_sh4_interrupt.c`.
  - the interrupt storm and a crash in the display-list code -> the game's interrupt code clears a status bit by storing a value through
    an address it computes from a table, which lands in the runtime's plain register file and not in the hardware model, so the bit was
    never cleared and the next interrupt's event reached the wrong queue entry -> the runtime reads the word the handler left as the
    write-1-to-clear mask; covered by `cleared` in `tests/c/test_hw.c`.
  - the frame never ended: the last display list's end never came -> the game turns the MMU on and maps the store-queue windows with TLB
    entries (the SDK's `syMmuAddEntry`) instead of using QACR, which the runtime ignored (it did nothing for the call), so vertex data
    went to a wrong address and the list had a gap -> the entries are kept and a flush goes where the mapping says; covered by `mapped`
    and `unmapped` in `tests/c/test_hw.c`.
- Where it ended: 20 s headless with the frames going on and no stall, no fault; the frames not yet looked at on a screen. Two other
  ports of the kit (a NAOMI-library game and another Dreamcast game) were built with the same three changes on a branch and ran as before,
  with the same screenshots, so they are not affected by them.

## A call that pushes fewer words than the definition takes

- Where: a function stores its fourth argument in its frame (`mov.l r4,@(4,r15)`), pushes one word and calls a function defined with
  seven integers. Fifteen functions have this shape.
- What the generator wrote: five arguments, so the C left the sixth and seventh as zeros. The original leaves them as the caller's frame
  holds them: the seventh is the stored fourth argument.
- The fix (`gen_equiv/gen_core.py`, `frame_word_target`): the words above the pushes are read from the frame, up to the words the callee
  reads past its own frame, or all its definition takes when it walks them by address. Never more than the definition takes.
  Covered by `tests/test_frame_stack_args.py` (the cap case fails without the limit).
