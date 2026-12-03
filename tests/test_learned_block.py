#!/usr/bin/env python3
"""A repaired pointer given to the next drawn cases brings a filled block, not an empty one (scripts/tools/5-generated/gen_equiv/gen_drv.py
block_fill). No game data, no compiler. Stdlib only.

A drawn word that was a number, read as a pointer, sent the first case outside RAM; the repair pointed it at a fresh block (0x0CF00000), which
reads as zeros, and the drawer gave that pointer to every later case. All 160 cases then read the same 0 from the block: a selector compared
with 0 and 1 took one branch only, and the C was proven without the other ever running (Jet Set Radio FUN_8c0e8404, the MIDI branch). The
block a later case is given now holds words drawn from that case's own memory, so the cases differ there as they do everywhere else.

    filled     a learned pointer into a repair block brings a fill of that block, drawn from the case's own words, the same for the same case
    other      a learned word that is no pointer into a repair block brings none
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
GEN = os.path.join(TOOLS, '5-generated', 'gen_equiv')


class TestLearnedBlock(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.chdir(tmp.name)
        for name, data in (('functions.txt', b'F 0c010000 4 f\n'), ('BASE', b'0C010000\n'), ('1ST_READ.BIN', b'\x0b\x00\x09\x00' * 8)):
            with open(name, 'wb') as f:
                f.write(data)
        sys.path[:0] = [GEN, os.path.join(GEN, '..'), os.path.join(TOOLS, 'sim'), TOOLS]
        import toolpath  # noqa: F401
        import gen_drv
        self.gd = gen_drv

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    CASE = {'about': 'case 3', 'poke': {'0C800000': struct.pack('<8I', 1, 0, 2, 0x0C900000, 1, 6, 0, 2).hex()}}

    def test_filled(self):
        got = self.gd.block_fill(self.CASE, {'0C800158': struct.pack('<I', 0x0CF00000).hex()})
        self.assertEqual(list(got), ['0CF00000'])
        words = struct.unpack('<%dI' % (len(got['0CF00000']) // 8), bytes.fromhex(got['0CF00000']))
        self.assertGreaterEqual(len(words), 64)
        self.assertTrue(set(words) <= {1, 0, 2, 0x0C900000, 6}, 'drawn from the case\'s own words')
        self.assertGreater(len(set(words)), 1, 'not one value throughout')
        self.assertEqual(got, self.gd.block_fill(self.CASE, {'0C800158': struct.pack('<I', 0x0CF00000).hex()}), 'the same for the same case')

    def test_other(self):
        self.assertEqual(self.gd.block_fill(self.CASE, {'0C800158': struct.pack('<I', 0x0C900000).hex()}), {})
        self.assertEqual(self.gd.block_fill(self.CASE, {'0C800158': '00'}), {})


if __name__ == '__main__':
    unittest.main()
