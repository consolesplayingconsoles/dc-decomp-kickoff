#!/usr/bin/env python3
"""A function with a loop keeps the constants it tests for equality (scripts/tools/5-generated/gen_equiv/gen_drv.py loop_values). No
game data, no compiler. Stdlib only.

With a loop, every constant above 0x100 was thrown away (but those just below zero), so that a loop would end. `state == 500` went
with them: no case set the field to 500 and the branch never ran. Constants used with `==`, `!=` and `case` are kept, with one past
each side; those a loop is bounded by (`<`, `>`) are still dropped.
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
print(' '.join('%d' % v for v in sorted(gen_drv.loop_values(gen_drv.compared_values(sys.argv[1]), sys.argv[1]))))
"""


class TestLoopConsts(unittest.TestCase):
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
        return {int(v) for v in out.split()}

    def test_equality_constants_are_kept_with_one_past_each_side(self):
        for src in ('if (x == 500) f();', 'if (x != (int)0x1F4) f();', 'if (500 == x) f();', 'switch (x) { case 500: break; }'):
            self.assertTrue({499, 500, 501} <= self.values(src), src)

    def test_loop_bounds_are_still_dropped(self):
        got = self.values('for (i = 0; i < 5000; i++) { if (i > 0x2000) break; }')
        self.assertFalse({5000, 4999, 0x2000} & got, sorted(got))

    def test_small_values_and_those_below_zero_stay(self):
        got = self.values('if (x < 7) f();\n if (x > -3) g();')
        self.assertTrue({6, 7, 8} <= got, sorted(got))


if __name__ == '__main__':
    unittest.main()
