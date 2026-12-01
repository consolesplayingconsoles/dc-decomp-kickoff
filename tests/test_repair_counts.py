#!/usr/bin/env python3
"""A drawn case whose loop count wraps is mended when the count is made from the loaded word by a shift or by adding a register
(scripts/tools/5-generated/gen_equiv/directed.py repair, provenance, shifted_count). No game data, no compiler: synthetic machine
code. Stdlib only.

    shifted   count = word >> 16 (`shad`), then `dt`: a drawn 0 wraps the count to 2^32
    minus     bound = word + r0 with r0 = -1, then `cmp/hi`: a drawn 0 makes the bound 0xFFFFFFFF

Repair followed a count back through `add #imm` only, so neither was mended: every case ran to the step limit and the function was
not drawn.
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
G = BASE + 0x100
RTS, NOP = 0x000B, 0x0009
# mov.l @(pool,pc),r1 / mov.l @r1,r2 / mov #-16,r0 / shad r0,r2 / loop: dt r2 / bf loop / rts / nop / pool: &G
SHIFTED = struct.pack('<8HI', 0xD103, 0x6212, 0xE0F0, 0x420C, 0x4210, 0x8BFD, RTS, NOP, G)
# mov.l @(pool,pc),r1 / mov.l @r1,r2 / mov #-1,r0 / add r0,r2 / mov #0,r4 / loop: add #1,r4 / cmp/hi r4,r2 / bt loop / rts / nop / pool
MINUS = struct.pack('<10HI', 0xD104, 0x6212, 0xE0FF, 0x320C, 0xE400, 0x7401, 0x3246, 0x89FC, RTS, NOP, G)


class TestRepairCounts(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        for name, data in (('functions.txt', b'F 0c010000 24 f\n'), ('BASE', b'0C010000\n'), ('1ST_READ.BIN', b'\x09\x00' * 0x100)):
            with open(name, 'wb') as f:
                f.write(data)
        sys.path[:0] = [os.path.join(TOOLS, '5-generated', 'gen_equiv'), os.path.join(TOOLS, 'sim'), TOOLS]
        import toolpath  # noqa: F401

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def mend(self, body, drawn):
        import directed
        import sh4sim
        with open('f.bin', 'wb') as f:
            f.write(body + b'\x00' * (0x200 - len(body)))

        def run(case, trace=True):
            return sh4sim.run(dict(case, exe='f.bin', base='%08X' % BASE, entry='%08X' % BASE, end='%08X' % (BASE + len(body) - 4),
                                   steps=20000, trace=trace), self.tmp)
        self.assertTrue(run(drawn)['error'], 'the drawn case finishes: the test does not show the wrapped count')
        fixed = directed.repair(drawn, run, (BASE, BASE + len(body) - 4), hw=False)
        self.assertIsNotNone(fixed, 'no case the original finishes on')
        r = run(fixed)
        self.assertIsNone(r['error'])
        self.assertLess(r['steps'], 100)

    def test_a_count_shifted_right_from_the_word(self):
        self.mend(SHIFTED, {'poke': {'%08X' % G: '00000000'}})

    def test_a_bound_of_the_word_plus_a_register_holding_minus_one(self):
        self.mend(MINUS, {'poke': {'%08X' % G: '00000000'}})


if __name__ == '__main__':
    unittest.main()
