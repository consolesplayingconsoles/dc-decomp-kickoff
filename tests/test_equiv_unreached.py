#!/usr/bin/env python3
"""A check that compared nothing passes only when no case left a call or a store unrun (scripts/tools/sim/equiv.py unreached_effects,
used by main). No game data, no compiler: synthetic machine code. Stdlib only.

A function whose C returns nothing, and whose cases showed no write, no call and no device access, has nothing to compare. That is the
whole truth for a delay loop: every instruction ran and none of them does anything a caller can see, so it passes with no coverage.
It is not for a function whose calls and stores sit behind a test no case got past: there the cases stopped at the first guard, the
part that does the work never ran, and any C at all would have passed. Such a function fails until a case runs those instructions.
A store to the function's own frame (through r15) is not something a caller sees and does not count.
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000
W = lambda *ws: struct.pack('<%dH' % len(ws), *ws)
# tst r4,r4 / bt +3 / mov.l r5,@r6 / jsr @r7 / nop / rts / nop: a store and a call behind a test of r4
GUARDED = W(0x2448, 0x8903, 0x2652, 0x470B, 0x0009, 0x000B, 0x0009)
# mov #16,r1 / dt r1 / bf -3 / rts / nop: a delay loop
DELAY = W(0xE110, 0x4110, 0x8BFD, 0x000B, 0x0009)
# tst r4,r4 / bt +3 / mov.l r1,@-r15 / mov.l r1,@(4,r15) / mov.l @r4,r1 / rts / nop: behind the test, only its own frame and a read
FRAME = W(0x2448, 0x8903, 0x2F16, 0x1F11, 0x6142, 0x000B, 0x0009)
# fmov.s fr1,@r4 / mov.l r0,@(8,gbr) / bsr +0 / nop / tst.b #1,@(r0,gbr) / mac.l @r1+,@r2+ / rts / nop
KINDS = W(0xF41A, 0xC202, 0xB000, 0x0009, 0xCC01, 0x021F, 0x000B, 0x0009)


class TestUnreachedEffects(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(b'\x09\x00' * 32)
        with open('BASE', 'w') as f:
            f.write('%08X\n' % BASE)
        with open('functions.txt', 'w') as f:
            f.write('F %08x 64 fn\n' % BASE)
        sys.path[:0] = [os.path.join(TOOLS, 'sim'), TOOLS, os.path.join(TOOLS, '5-generated', 'gen_equiv')]
        import toolpath  # noqa: F401
        import equiv
        self.equiv = equiv

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]

    def effects(self, code, ran):
        """the unreached effects of `code` at BASE when the cases ran the instructions at the word indexes `ran`, as word indexes"""
        self.assertTrue(hasattr(self.equiv, 'unreached_effects'), 'equiv has no unreached_effects()')
        total = [BASE + 2 * i for i in range(len(code) // 2)]
        got = self.equiv.unreached_effects(code, BASE, total, {BASE + 2 * i for i in ran})
        return [(a - BASE) // 2 for a in got]

    def test_a_store_and_a_call_no_case_ran(self):
        self.assertEqual(self.effects(GUARDED, [0, 1, 5, 6]), [2, 3], 'the store and the call behind the test, neither run')

    def test_none_once_a_case_ran_them(self):
        self.assertEqual(self.effects(GUARDED, range(7)), [], 'every instruction ran: nothing is left unreached')

    def test_a_delay_loop_has_none(self):
        self.assertEqual(self.effects(DELAY, range(5)), [], 'a loop that only counts down has no effect to reach')

    def test_the_own_frame_and_reads_do_not_count(self):
        self.assertEqual(self.effects(FRAME, [0, 1, 5, 6]), [], 'stores through r15 and a read are not effects a caller sees')

    def test_float_and_gbr_stores_and_bsr_count(self):
        self.assertEqual(self.effects(KINDS, []), [0, 1, 2], 'fmov to memory, a store at gbr and bsr; not tst.b, not mac.l')

    def test_main_fails_a_void_check_with_unreached_effects(self):
        src = open(os.path.join(TOOLS, 'sim', 'equiv.py')).read()
        at = src.find('nothing was compared')
        self.assertTrue(at > 0 and 'unreached_effects(exe_bytes, base, total, seen)' in src[at:at + 900],
                        'main asks unreached_effects where it finds that nothing was compared')
        self.assertTrue("results[fn] = (False, 'nothing compared" in src[at:at + 1400], 'and fails the function when there are any')


if __name__ == '__main__':
    unittest.main()
