#!/usr/bin/env python3
"""The build keeps unlisted code with the constants it loads (scripts/tools/8-build/mbuild.py gap_pool_items, tie_reads). No game
data, no compiler. Stdlib only.

A routine functions.txt does not list, reached only through a pointer table, loads a constant that lies past a listed entry. The
pieces were cut at that entry and padded apart: the load read the padding, and the call went to address 0.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')

SCRIPT = '''
import sys, bisect; sys.path.insert(0, %r); import toolpath, boundaries as B, mbuild
F = B.entries()
starts = [a for a, s, n in F]
items = mbuild.gap_pool_items(B, [tuple(e) for e in F], B.BASE + len(B.BIN))
piece = lambda a: bisect.bisect_right(starts, a) - 1
print(sorted(('%%X' %% x, '%%X' %% p) for _n, x, p in items))
print(mbuild.tie_reads([0, 1, 2, 3], items, piece))
''' % TOOLS


class TestGapPools(unittest.TestCase):
    def test_a_load_in_unlisted_code_ties_the_pieces_to_its_constant(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        code = bytearray(0x60)
        def words(at, *w):
            struct.pack_into('<%dH' % len(w), code, at, *w)
        words(0x00, 0x000B, 0x0009)                   # f: listed
        words(0x04, 0x4F22, 0xD209, 0x420B, 0x0009, 0x4F26, 0x000B, 0x0009)   # unlisted: ... mov.l @(0x2C,..),r2; jsr @r2 ...
        words(0x20, 0x000B, 0x0009)                   # g: listed
        words(0x24, 0x000B, 0x0009)                   # h: listed
        struct.pack_into('<I', code, 0x2C, 0x8C010000)          # the constant, past g
        struct.pack_into('<I', code, 0x50, 0x8C010004)          # the table that names the unlisted routine
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(bytes(code))
        for name, text in (('BASE', '8c010000\n'), ('functions.txt', 'F 8c010000 4 f\nF 8c010020 4 g\nF 8c010024 4 h\n')):
            with open(os.path.join(tmp, name), 'w') as f:
                f.write(text)
        os.makedirs(os.path.join(tmp, 'src'))
        out = subprocess.run([sys.executable, '-c', SCRIPT], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True, timeout=60).stdout.strip().splitlines()
        self.assertEqual(out[-2], "[('C010006', 'C01002C')]", out)
        self.assertEqual(out[-1], '[0, 3]', out)       # pieces 0 (f and the routine), 1 (g) and 2 (h, the constant) move together


if __name__ == '__main__':
    unittest.main()
