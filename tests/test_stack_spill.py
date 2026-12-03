#!/usr/bin/env python3
"""A register the original pushes before a call and pops back into the same register after it is a spill, not one of the call's
stack arguments (scripts/tools/sim/sh4sim.py `stackspill`, equiv.pushed_words). No game data, no compiler. Stdlib only.

Every word pushed since the last call was compared as a stack argument, past the callee's prototype. A compiler that keeps
caller-saved registers live across a call pushes them before it and pops them back after it: the callee never reads them, and C
that keeps the values in callee-saved registers pushes nothing, so a correct function DIFFERED on words that are not arguments.
A pushed word that is dropped with `add #n,r15`, popped into another register, or stored over before its pop is still compared.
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
SPILL = HEAD + [0x63F6, 0x62F6] + TAIL                                # pop r3 / pop r2: both back where they came from
SWAPPED = HEAD + [0x62F6, 0x63F6] + TAIL                              # pop r2 / pop r3: each into the other register
DROPPED = HEAD + [0x7F04, 0x62F6] + TAIL                              # add #4,r15 drops r3's word / pop r2
STORED = HEAD + [0xE107, 0x2F12, 0x63F6, 0x62F6] + TAIL               # mov #7,r1 / mov.l r1,@r15 over r3's word / pop r3 / pop r2


class StackSpill(unittest.TestCase):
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

    def orig(self, words):
        code = W(words)
        with open(os.path.join(self.tmp, 'x.bin'), 'wb') as fp:
            fp.write(code)
        case = {'exe': 'x.bin', 'base': '%08X' % BASE, 'entry': '%08X' % BASE, 'end': '%08X' % (BASE + len(code)), 'regs': {}}
        run = self.sim.run(case, self.tmp)
        self.assertIsNone(run['error'], 'the made-up caller runs to its end')
        self.assertEqual(len(run['calls']), 1, 'the made-up caller makes one call')
        return run

    def verdict(self, orig, mine_words):
        """The verdict for C whose call left mine_words on the stack: as pushed words when given, none pushed when empty."""
        call = orig['calls'][0]
        if mine_words:
            mine_call = dict(call, stackw=list(mine_words) + call['stackw'][len(mine_words):],
                             stackchg=[True] * len(mine_words) + [False] * (16 - len(mine_words)),
                             stackpush=[True] * len(mine_words) + [False] * (16 - len(mine_words)), stackspill=[False] * 16)
        else:
            mine_call = dict(call, stackw=['00000000'] * 16, stackchg=[False] * 16, stackpush=[False] * 16, stackspill=[False] * 16)
        self.equiv.STACKN.clear()
        return self.equiv.same(orig, dict(orig, calls=[mine_call]), ['r0'], {}, {CALLEE: (0, 0)})[0]

    def test_spill_popped_back_is_no_argument(self):
        orig = self.orig(SPILL)
        self.assertEqual(self.equiv.pushed_words(orig['calls'][0]), 0, 'registers popped back into themselves after the call are no stack arguments')
        self.assertTrue(self.verdict(orig, []), 'C that pushes nothing for the call is EQUIVALENT to an original that only spills around it')

    def test_popped_into_another_register_is_compared(self):
        orig = self.orig(SWAPPED)
        self.assertEqual(self.equiv.pushed_words(orig['calls'][0]), 2, 'a word popped into another register than it came from is still a pushed word')
        self.assertFalse(self.verdict(orig, []), 'C that pushes nothing DIFFERS from an original whose pushed words are not popped back in place')

    def test_dropped_word_is_compared(self):
        orig = self.orig(DROPPED)
        self.assertEqual(self.equiv.pushed_words(orig['calls'][0]), 1, 'the word on top dropped with add #n,r15 is an argument; the one popped back above it is not')
        top = orig['calls'][0]['stackw'][0]
        self.assertTrue(self.verdict(orig, [top]), 'C that pushes the dropped word is EQUIVALENT')
        self.assertFalse(self.verdict(orig, ['00000000']), 'C that pushes another value there DIFFERS')

    def test_word_stored_over_before_its_pop_is_compared(self):
        orig = self.orig(STORED)
        self.assertGreaterEqual(self.equiv.pushed_words(orig['calls'][0]), 1, 'a pushed word stored over after the call is not a spill')


if __name__ == '__main__':
    unittest.main()
