#!/usr/bin/env python3
"""A passing function with a float literal one bit off a constant of the original is warned about (scripts/tools/sim/equiv.py
near_floats). No game data, no compiler: synthetic machine code stands for both the original and the compiled C. Stdlib only.

`3.6f` is not `1.2f * 3.0f`: the product rounds one bit higher. Cases rarely show the difference.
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
B = 0x8C010000
PRODUCT = 0x40666667        # 1.2f * 3.0f; 3.6f is 0x40666666

DRIVER = '''import sys
sys.path[:0] = ['tools', 'tools/sim']
import toolpath
import equiv
code = bytes.fromhex(sys.argv[1])
equiv.compile_link = lambda cfile, defines: (code, {'_f': equiv.SCRATCH})
equiv.main(['equiv.py', 'src/f.c'] + sys.argv[2:])
'''


class TestOneBit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(self.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', os.path.join('tests', 'f')):
            os.makedirs(os.path.join(self.tmp, d))
        # mov.l @(pool,pc),r0 / rts / nop / pad / the pool word
        self.code = struct.pack('<4HI', 0xD001, 0x000B, 0x0009, 0x0009, PRODUCT)
        for name, data in (('1ST_READ.BIN', self.code), ('BASE', b'%08X\n' % B), ('functions.txt', b'F %08x 12 f\n' % B),
                           ('compiler_scan.txt', b'default game shc 5.1r13\ndefault sdk shc 5.1r13\n'),
                           (os.path.join('tests', 'f', 'f.json'), b'{"dev": [{}]}'), ('driver.py', DRIVER.encode())):
            with open(os.path.join(self.tmp, name), 'wb') as f:
                f.write(data)

    def check(self, literal, *args):
        with open(os.path.join(self.tmp, 'src', 'f.c'), 'w') as f:
            f.write('int f(void)\n{\n    float x = %s;\n    return *(int *)&x;\n}\n' % literal)
        r = subprocess.run([sys.executable, 'driver.py', self.code.hex()] + list(args), cwd=self.tmp, capture_output=True,
                           text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_one_bit_off_is_warned_and_still_passes(self):
        out = self.check('3.6f')
        self.assertIn('EQUIVALENT', out)
        self.assertIn('warning: 3.6f is one bit off 40666667', out)

    def test_warned_again_from_the_cache_and_when_quiet(self):
        self.check('3.6f')
        self.assertIn('warning: 3.6f', self.check('3.6f', '-q'))

    def test_the_original_constant_and_an_unrelated_one_are_not(self):
        for literal in ('3.60000014f', '2.5f'):
            self.assertNotIn('warning:', self.check(literal))


if __name__ == '__main__':
    unittest.main()
