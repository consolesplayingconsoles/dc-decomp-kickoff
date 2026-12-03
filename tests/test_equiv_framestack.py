#!/usr/bin/env python3
"""A case on which the original's result depends on a stack word it never set is set aside, not compared (scripts/tools/sim/sh4sim.py
run, scripts/tools/sim/equiv.py caller_stack). No game data, no compiler: synthetic machine code. Stdlib only.

A function that read a word of its own frame it never stored (a local left unset for one value of its input) took whatever the caller's
earlier calls left there. A case poked that word, and C whose frame happened to put the same local at the same offset matched it: the
check passed on a value no caller controls, and C with another frame layout failed on it. Such a case says nothing about the C.

    unset      a run lists the words below the entry SP it read before anything stored them; a word stored first is not listed
    depends    a case whose original result changes when those words change depends on the caller's stack
    unused     a case whose original reads such a word and does not use it does not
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
READS = struct.pack('<5H', 0x7FF8, 0x60F2, 0x7F08, 0x000B, 0x0009)               # add #-8,r15 / mov.l @r15,r0 / add #8,r15 / rts / nop
IGNORES = struct.pack('<6H', 0x7FF8, 0x61F2, 0xE005, 0x7F08, 0x000B, 0x0009)     # add #-8,r15 / mov.l @r15,r1 / mov #5,r0 / add #8,r15 / rts / nop
STORES = struct.pack('<7H', 0x7FF8, 0xE005, 0x2F02, 0x60F2, 0x7F08, 0x000B, 0x0009)  # add #-8,r15 / mov #5,r0 / mov.l r0,@r15 / mov.l @r15,r0 / ...
CODE = READS + IGNORES + STORES


class TestEquivFrameStack(unittest.TestCase):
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
            f.write(CODE + b'\x09\x00' * 32)
        with open('BASE', 'w') as f:
            f.write('%08X\n' % BASE)
        with open('functions.txt', 'w') as f:
            f.write('F %08x %d reads\nF %08x %d ignores\nF %08x %d stores\n' % (
                BASE, len(READS), BASE + len(READS), len(IGNORES), BASE + len(READS) + len(IGNORES), len(STORES)))
        sys.path[:0] = [os.path.join(TOOLS, 'sim'), TOOLS, os.path.join(TOOLS, '5-generated', 'gen_equiv')]
        import toolpath  # noqa: F401
        import sh4sim
        self.sim = sh4sim

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def case(self, off, size):
        return {'exe': '1ST_READ.BIN', 'base': '%08X' % BASE, 'entry': '%08X' % (BASE + off), 'end': '%08X' % (BASE + off + size),
                'poke': {'0DFFFEF8': '05000000'}}

    def test_unset(self):
        r = self.sim.run(self.case(0, len(READS)), self.tmp)
        self.assertIsNone(r['error'])
        self.assertEqual(r.get('frame_unset'), [0x0DFFFEF8], 'the word at SP - 8 is read and nothing stored it')
        off = len(READS) + len(IGNORES)
        self.assertEqual(self.sim.run(self.case(off, len(STORES)), self.tmp).get('frame_unset'), [], 'stored before it is read')

    def test_depends(self):
        import equiv
        case = self.case(0, len(READS))
        orig = self.sim.run(case, self.tmp)
        rerun = lambda c: self.sim.run(c, self.tmp)
        self.assertTrue(equiv.caller_stack(case, orig, rerun, ['r0'], {}), 'r0 is the unset word')

    def test_unused(self):
        import equiv
        case = self.case(len(READS), len(IGNORES))
        orig = self.sim.run(case, self.tmp)
        self.assertEqual(orig.get('frame_unset'), [0x0DFFFEF8])
        rerun = lambda c: self.sim.run(c, self.tmp)
        self.assertFalse(equiv.caller_stack(case, orig, rerun, ['r0'], {}), 'the unset word is read into r1 and dropped')


if __name__ == '__main__':
    unittest.main()
