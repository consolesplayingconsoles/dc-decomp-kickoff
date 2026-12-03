#!/usr/bin/env python3
"""FPUL loaded from memory with post-increment, `lds.l @rN+,fpul` (scripts/tools/5-generated/gen_equiv/gen_core.py). No game data,
no compiler. Stdlib only.

A vertex loop keeps a constant from its literal pool in FPUL: `mova @(pool,pc),r0; lds.l @r0+,fpul`, then `fsts fpul,frN` in the
loop. The reader had no rule for the load and skipped the function ("lds.l @r0+,fpul"), though its siblings without the pair were
written and proven. The load is the word at the address into FPUL, and the register moves on by 4.

    pool       from a `mova` pool address past the listed code (as in the game): a read of the pool word at its address
    pointer    from an argument: a read of the word it points at, the register moved on by 4
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
BASE = 0x0C010000
W = lambda ws: b''.join(struct.pack('<H', w) for w in ws)

POOL = [0xC702,          # 00 mova @(0C,pc),r0
        0x4056,          # 02 lds.l @r0+,fpul
        0xF00D,          # 04 fsts fpul,fr0
        0x000B,          # 06 rts
        0x0009,          # 08 nop
        0x0009]          # 0A nop
POINTER = [0x4456,       # 00 lds.l @r4+,fpul
           0xF00D,       # 02 fsts fpul,fr0
           0x000B,       # 04 rts
           0x0009]       # 06 nop


class TestLdsFpul(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(self.tmp, 'tools'),
                        ignore=shutil.ignore_patterns('__pycache__'))

    def write(self, code, size=None):
        open(os.path.join(self.tmp, '1ST_READ.BIN'), 'wb').write(code)
        open(os.path.join(self.tmp, 'BASE'), 'w').write('%08X\n' % BASE)
        open(os.path.join(self.tmp, 'functions.txt'), 'w').write('F %08x %d fn\n' % (BASE, size or len(code)))
        os.makedirs(os.path.join(self.tmp, 'src'), exist_ok=True)
        script = ("import sys; sys.path.insert(0, 'tools'); import toolpath, gen_core, gen_drv\n"
                  "try:\n"
                  "    print(gen_drv.build('fn', 'fr0', False)[0])\n"
                  "except gen_core.Skip as e:\n"
                  "    print('SKIPPED ' + str(e))\n")
        return subprocess.run([sys.executable, '-c', script], cwd=self.tmp, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True).stdout

    def test_pool(self):
        out = self.write(W(POOL) + struct.pack('<I', 0x3B000000), size=2 * len(POOL))
        self.assertNotIn('SKIPPED', out, 'the load is read: %s' % out[-400:])
        self.assertIn('*(int *)0xC01000C', out, 'the pool word at its address: %s' % out[-600:])

    def test_pointer(self):
        out = self.write(W(POINTER))
        self.assertNotIn('SKIPPED', out, 'the load is read: %s' % out[-400:])
        self.assertRegex(out, r'\*\(int \*\)\(?\(?a4', 'a read of the word a4 points at: %s' % out[-600:])


if __name__ == '__main__':
    unittest.main()
