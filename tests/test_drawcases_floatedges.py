#!/usr/bin/env python3
"""Mocked calls answer on each side of the float numbers a function names (scripts/tools/5-generated/gen_equiv/gen_drv.py
float_answers). No game data, no compiler. Stdlib only.

A mocked call's float answer came from six fixed values, none above 100: `if (speed() > 500.0f)` never took its body. The answers now
also include each float written in the function and the float directly on either side of it, as bits: no arithmetic, so the rounding
mode has no part in choosing them.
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

SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_drv
print(' '.join('%08X' % v for v in gen_drv.float_answers(sys.argv[1])))
"""

FIXED = [struct.unpack('<I', struct.pack('<f', f))[0] for f in (0.5, 1.0, 2.5, -3.0, 100.0, 0.1)]


class TestFloatAnswers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(cls.tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(b'\x09\x00' * 64)
        with open(os.path.join(cls.tmp, 'BASE'), 'w') as f:
            f.write('8C010000\n')
        with open(os.path.join(cls.tmp, 'functions.txt'), 'w') as f:
            f.write('F 8c010000 128 stubfn\n')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def answers(self, src):
        out = subprocess.run([sys.executable, '-c', SCRIPT, src], cwd=self.tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True).stdout
        self.assertNotIn('Traceback', out)
        return [int(v, 16) for v in out.split()]

    def test_no_float_in_the_text_keeps_the_fixed_answers_in_order(self):
        self.assertEqual(self.answers('if (a4 == 500) return 1;\n    return 0x10;'), FIXED)

    def test_threshold_and_its_neighbours(self):
        got = self.answers('if (speed() > 500.0f) { brake(); }')
        self.assertEqual(got[:6], FIXED)
        self.assertEqual(sorted(got[6:]), [0x43F9FFFF, 0x43FA0000, 0x43FA0001])

    def test_negative_and_exponent_forms(self):
        got = self.answers('if (f() < -2.0f || g() > 1e+09f) return 1;')
        self.assertTrue({0xC0000000, 0xBFFFFFFF, 0xC0000001, 0x4E6E6B28, 0x4E6E6B27, 0x4E6E6B29} <= set(got), got)

    def test_zero_neighbours_are_not_denormals(self):
        got = self.answers('if (f() > 0.0f) return 1;')
        self.assertTrue({0x00000000, 0x00800000, 0x80800000} <= set(got), got)


if __name__ == '__main__':
    unittest.main()
