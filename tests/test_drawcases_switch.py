#!/usr/bin/env python3
"""The drawer draws a switch's case values (scripts/tools/5-generated/gen_equiv/gen_drv.py compared_values). No game data, no compiler.
Stdlib only.

The values a case is drawn from are the small ones and those the function's text compares with. A `case 100:` was not among them, so a
switch on values past the small ones ran its default only and every arm stayed unchecked. Each label is drawn, with one value past
each side.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')

SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_drv
for v in sorted(gen_drv.compared_values(sys.argv[1])):
    print('V', v)
"""


class TestSwitchValues(unittest.TestCase):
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

    def values(self, src):
        out = subprocess.run([sys.executable, '-c', SCRIPT, src], cwd=self.tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True).stdout
        self.assertNotIn('Traceback', out)
        return {int(l.split()[1]) for l in out.splitlines() if l.startswith('V ')}

    def test_case_labels_and_one_past_each_side(self):
        got = self.values('switch (a4) {\n    case 100:\n    case 103:\n        return 1;\n    default:\n        return 0;\n}')
        self.assertTrue({99, 100, 101, 102, 103, 104} <= got, sorted(got))

    def test_negative_and_hex_labels(self):
        got = self.values('switch (a4) { case -20: break; case 0x500: break; }')
        self.assertTrue({0xFFFFFFEC, 0xFFFFFFEB, 0xFFFFFFED, 0x500, 0x4FF, 0x501} <= got, sorted(got))

    def test_compared_constants_as_before(self):
        self.assertEqual(self.values('if (a4 == 50) return 1;'), {49, 50, 51, 100})

    def test_no_switch_adds_nothing(self):
        self.assertEqual(self.values('return a4;'), set())


if __name__ == '__main__':
    unittest.main()
