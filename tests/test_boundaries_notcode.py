#!/usr/bin/env python3
"""boundaries.py adds no function for words that cannot be one (scripts/tools/common/boundaries.py). No game data, no compiler.
Stdlib only.

    a number table    `000B 0000` reads as a return, but the word in its delay slot is no instruction
    an entry stub     a `D` entry that pushes a register and jumps away with it still pushed: kept as words, not made a function
    a `D` routine     a `D` entry whose code is a routine is still added
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common', 'boundaries.py')


class TestNotCode(unittest.TestCase):
    def test_plan(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        words = [0x000B, 0x0009,                       # 00 f: rts; nop
                 0x000B, 0x0000,                       # 04 numbers: rts, then no instruction
                 0x2F16, 0x412B, 0x0009, 0x0009,       # 08 stub: mov.l r1,@-r15; jmp @r1; nop
                 0x2F16, 0x000B, 0x61F6, 0x0009]       # 10 routine: push; rts; pop
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(struct.pack('<%dH' % len(words), *words))
        for name, text in (('BASE', '8c010000\n'), ('candidates.txt', '8c010004\n8c010008\n8c010010\n'),
                           ('functions.txt', 'F 8c010000 4 f\nD 8c010008 0 stub\nD 8c010010 0 routine\n')):
            with open(os.path.join(tmp, name), 'w') as f:
                f.write(text)
        out = subprocess.run([sys.executable, TOOL, 'candidates.txt'], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True, timeout=60).stdout
        rows = {l.split()[0]: l for l in out.splitlines() if l.startswith('0c')}
        self.assertIn('not a function', rows['0c010004'], out)
        self.assertIn('not a function', rows['0c010008'], out)
        self.assertIn('1 new functions', out)
        self.assertNotIn('not a function', rows['0c010010'], out)


if __name__ == '__main__':
    unittest.main()
