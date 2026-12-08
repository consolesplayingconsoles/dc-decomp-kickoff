#!/usr/bin/env python3
"""A word the original pushes before a call and reads back itself after it is no stack argument of a callee that takes none
(scripts/tools/sim/sh4sim.py `stackread`, equiv.pushed_words, equiv.no_stack_callees). No game data, no compiler. Stdlib only.

The compiler parks a value on the stack in the call's delay slot and reads it back by offset, or pops it into another register.
C that keeps the value in a callee-saved register pushes nothing, and a correct function DIFFERED on the parked word. The word
is let through only when the callee has proven C that takes no argument on the stack; for any other callee it is compared.
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
BASE = 0x0C010000
CALLEE = BASE + 0x100          # bsr at BASE+10, displacement 0x79: outside the caller, mocked
W = lambda ws: b''.join(struct.pack('<H', w) for w in ws)
HEAD = [0x4F22, 0xE201, 0xE302, 0x2F26, 0x2F36, 0xB079, 0x0009]       # sts.l pr / mov #1,r2 / mov #2,r3 / push r2 / push r3 / bsr / nop
TAIL = [0x4F26, 0x000B, 0x0009]                                       # lds.l @r15+,pr / rts / nop
BY_OFFSET = HEAD + [0x61F2, 0x51F1, 0x7F08] + TAIL                    # mov.l @r15,r1 / mov.l @(4,r15),r1 / add #8,r15
SWAPPED = HEAD + [0x62F6, 0x63F6] + TAIL                              # pop r2 / pop r3: each into the other register
UNREAD = HEAD + [0x7F04, 0x62F6] + TAIL                               # add #4,r15 drops r3's word unread / pop r2
STORED = HEAD + [0xE107, 0x2F12, 0x61F2, 0x51F1, 0x7F08] + TAIL       # r3's word is stored over before it is read


class StackReadBack(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(lambda: [sys.modules.pop(n) for n in list(sys.modules) if n not in modules])
        sys.path[:0] = [os.path.join(SKILL, 'scripts', 'tools', 'sim'), os.path.join(SKILL, 'scripts', 'tools')]
        import equiv
        import sh4sim
        self.equiv, self.sim = equiv, sh4sim
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        equiv.NOSTACK.clear()
        self.addCleanup(equiv.NOSTACK.clear)

    def orig(self, words):
        code = W(words)
        with open(os.path.join(self.tmp, 'x.bin'), 'wb') as fp:
            fp.write(code)
        case = {'exe': 'x.bin', 'base': '%08X' % BASE, 'entry': '%08X' % BASE, 'end': '%08X' % (BASE + len(code)), 'regs': {}}
        run = self.sim.run(case, self.tmp)
        self.assertIsNone(run['error'], 'the made-up caller runs to its end')
        self.assertEqual(len(run['calls']), 1, 'the made-up caller makes one call')
        return run

    def passes_without_pushing(self, orig):
        """The verdict for C that leaves nothing on the stack for the call."""
        mine = dict(orig['calls'][0], stackw=['00000000'] * 16, stackchg=[False] * 16, stackpush=[False] * 16,
                    stackspill=[False] * 16, stackread=[False] * 16)
        self.equiv.STACKN.clear()
        return self.equiv.same(orig, dict(orig, calls=[mine]), ['r0'], {}, {CALLEE: (0, 0)})[0]

    def test_read_back_for_a_callee_without_stack_arguments(self):
        self.equiv.NOSTACK.add(CALLEE)
        for words in (BY_OFFSET, SWAPPED):
            self.assertTrue(self.passes_without_pushing(self.orig(words)))

    def test_read_back_for_an_unknown_callee_is_compared(self):
        for words in (BY_OFFSET, SWAPPED):
            self.assertFalse(self.passes_without_pushing(self.orig(words)))

    def test_word_never_read_or_stored_over_is_compared(self):
        self.equiv.NOSTACK.add(CALLEE)
        for words in (UNREAD, STORED):
            self.assertFalse(self.passes_without_pushing(self.orig(words)))

    def test_only_a_proven_definition_with_no_stack_words_counts(self):
        table = {'proven': 0x0C020000, 'unproven': 0x0C020100, 'stacked': 0x0C020200, 'undefined': 0x0C020300}
        defs = {'proven': (0, 1, 0), 'unproven': (1, 0, 0), 'stacked': (4, 0, 1)}
        got = self.equiv.no_stack_callees(table, defs, {'proven', 'stacked', 'undefined'})
        self.assertEqual(got, {0x0C020000})


if __name__ == '__main__':
    unittest.main()
