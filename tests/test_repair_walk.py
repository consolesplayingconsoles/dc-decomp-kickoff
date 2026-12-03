#!/usr/bin/env python3
"""A drawn case whose loop reads a fresh count from each record it walks is mended record by record
(scripts/tools/5-generated/gen_equiv/directed.py repair). No game data, no compiler: synthetic machine code. Stdlib only.

    walk   outer: count = the halfword at @r4+, inner: dt on it; the outer loop runs r6 times

Repair set the count word the first loop read to 2, then ran the case again, found the same `dt` first, and gave up: the next record's
count was still 0 (a zero count wraps to 2^32), so every case ran to the step limit and the function was not drawn.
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
# top: mov.w @r4+,r1 / inner: dt r1 / bf inner / dt r6 / bf top / rts / nop
WALK = struct.pack('<7H', 0x6145, 0x4110, 0x8BFD, 0x4610, 0x8BFA, RTS, NOP)


class TestRepairWalk(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        for name, data in (('functions.txt', b'F 0c010000 14 f\n'), ('BASE', b'0C010000\n'), ('1ST_READ.BIN', b'\x09\x00' * 0x100)):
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

    def mend(self, passes):
        import directed
        import sh4sim
        with open('f.bin', 'wb') as f:
            f.write(WALK + b'\x00' * (0x200 - len(WALK)))

        def run(case, trace=True):
            return sh4sim.run(dict(case, exe='f.bin', base='%08X' % BASE, entry='%08X' % BASE, end='%08X' % (BASE + len(WALK) - 4),
                                   steps=20000, trace=trace), self.tmp)
        drawn = {'regs': {'r4': '%08X' % G, 'r6': '%08X' % passes}, 'poke': {'%08X' % G: '00' * 16}}
        self.assertTrue(run(drawn)['error'], 'the drawn case finishes: the test does not show the wrapped count')
        fixed = directed.repair(drawn, run, (BASE, BASE + len(WALK) - 4), hw=False)
        self.assertIsNotNone(fixed, 'no case the original finishes on')
        r = run(fixed)
        self.assertIsNone(r['error'])
        self.assertLess(r['steps'], 200)

    def test_two_records(self):
        self.mend(2)

    def test_five_records(self):
        self.mend(5)


if __name__ == '__main__':
    unittest.main()
