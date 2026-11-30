#!/usr/bin/env python3
"""retcheck.py reads no constant as an instruction (scripts/tools/8-build/retcheck.py instructions). No game data, no compiler.
Stdlib only.

A pool between a `bra` and the code it goes to sits before the `rts`; its halfword 001C reads as `mov.b @(r0,r1),r0`, so a routine
that returns nothing was said to return in r0, and the generator then had no value to return.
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


class TestPoolIsNotCode(unittest.TestCase):
    def test_a_constant_before_the_return_writes_nothing(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        # 00 mov.l @(2,pc),r1   02 bra 0c   04 nop   06 nop   08 .long FF00001C   0C nop   0E rts   10 nop
        code = struct.pack('<4HI3H', 0xD101, 0xA003, 0x0009, 0x0009, 0xFF00001C, 0x0009, 0x000B, 0x0009)
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(code)
        for name, text in (('BASE', '8c010000\n'), ('functions.txt', 'F 8c010000 18 f\n')):
            with open(os.path.join(tmp, name), 'w') as f:
                f.write(text)
        script = ('import sys; sys.path.insert(0, %r); import toolpath, retcheck\n'
                  'print(retcheck.returns_in(0x8C010000, 18))' % TOOLS)
        out = subprocess.run([sys.executable, '-c', script], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True, timeout=60).stdout.strip()
        self.assertEqual(out, 'None')


if __name__ == '__main__':
    unittest.main()
