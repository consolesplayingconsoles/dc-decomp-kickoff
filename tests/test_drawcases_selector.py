#!/usr/bin/env python3
"""The drawer draws every selector value of a jump table, and one past each side (scripts/tools/5-generated/gen_equiv/gen_drv.py
selector_values). No game data, no compiler: synthetic machine code. Stdlib only.

The generated switch over a table is on the scaled position (`case 0:`, `case 2:` ...), not on the value the function switches on, so
neither its labels nor the one number subtracted before the table gave the drawer every value: arms of a `switch (mode - 100)` ran in
no case. The values are read from the original: the bounds check's count and what is added to the value before it.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
BASE = 0x8C010000


def switch(first):
    """<first> / mov #3,r2 / cmp/hs r2,r1 / bt default / add r1,r1 / mova table,r0 / mov.w @(r0,r1),r0 / braf r0 / nop / nop /
    three offsets / three arms / the default."""
    w = [first, 0xE203, 0x3122, 0x8900 | ((0x26 - 0x06 - 4) // 2), 0x311C, 0xC702, 0x001D, 0x0023, 0x0009, 0x0009,
         0x1A - 0x12, 0x1E - 0x12, 0x22 - 0x12,
         0x000B, 0xE001, 0x000B, 0xE002, 0x000B, 0xE003, 0x000B, 0x0009]
    return b''.join(struct.pack('<H', x) for x in w)


SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_drv
print(' '.join('%d' % v for v in sorted(gen_drv.selector_values(sys.argv[1]))))
"""


class TestSelector(unittest.TestCase):
    def values(self, first):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        code = switch(first)
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(code)
        with open(os.path.join(tmp, 'BASE'), 'w') as f:
            f.write('%08X\n' % BASE)
        with open(os.path.join(tmp, 'functions.txt'), 'w') as f:
            f.write('F %08x %d sw\n' % (BASE, len(code)))
        out = subprocess.run([sys.executable, '-c', SCRIPT, 'sw'], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True).stdout
        self.assertNotIn('Traceback', out)
        return sorted(int(v) for v in out.split())

    def test_subtracted_before_the_table(self):
        self.assertEqual(self.values(0x719C), [99, 100, 101, 102, 103])             # add #-100,r1

    def test_added_before_the_table(self):
        self.assertEqual(self.values(0x7105), [0xFFFFFFFA, 0xFFFFFFFB, 0xFFFFFFFC, 0xFFFFFFFD, 0xFFFFFFFE])      # add #5,r1

    def test_nothing_added(self):
        self.assertEqual(self.values(0x0009), [0, 1, 2, 3, 0xFFFFFFFF])


if __name__ == '__main__':
    unittest.main()
