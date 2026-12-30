#!/usr/bin/env python3
"""The checker says which of the original's instructions no case ran, not only how many (scripts/tools/sim/equiv.py unrun_text). No
game data, no compiler: synthetic machine code stands for both the original and the compiled C. Stdlib only.

A function passed with part of its code never run, and the wrong C was in that part. The count alone did not say where to aim a case.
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
# tst r4,r4 / bt zero / mov #1,r0 / rts / nop / zero: mov #2,r0 / rts / nop
CODE = struct.pack('<8H', 0x2448, 0x8902, 0xE001, 0x000B, 0x0009, 0xE002, 0x000B, 0x0009)
ONE_SIDE = '{"dev": [{"regs": {"r4": "00000001"}}]}'
BOTH = '{"dev": [{"regs": {"r4": "00000001"}}, {"regs": {"r4": "00000000"}}]}'
NOT_RUN = 'not run: 8c01000a-8c01000e (3)'

DRIVER = '''import sys
sys.path[:0] = ['tools', 'tools/sim']
import toolpath
import equiv
code = bytes.fromhex(sys.argv[1])
equiv.compile_link = lambda cfile, defines: (code, {'_f': equiv.SCRATCH})
equiv.main(['equiv.py', 'src/f.c'] + sys.argv[2:])
'''


class TestUnrun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(self.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', os.path.join('tests', 'f')):
            os.makedirs(os.path.join(self.tmp, d))
        for name, data in (('1ST_READ.BIN', CODE), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 16 f\n'),
                           ('compiler_scan.txt', b'default game shc 5.1r13\ndefault sdk shc 5.1r13\n'),
                           (os.path.join('src', 'f.c'), b'int f(int a4)\n{\n}\n'), ('driver.py', DRIVER.encode())):
            with open(os.path.join(self.tmp, name), 'wb') as f:
                f.write(data)

    def check(self, cases, *args):
        with open(os.path.join(self.tmp, 'tests', 'f', 'f.json'), 'w') as f:
            f.write(cases)
        r = subprocess.run([sys.executable, 'driver.py', CODE.hex()] + list(args), cwd=self.tmp, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_the_side_no_case_took_is_named(self):
        out = self.check(ONE_SIDE)
        self.assertIn('5 of 8 instructions', out)
        self.assertIn(NOT_RUN, out)

    def test_it_is_kept_with_the_evidence_and_printed_from_the_cache(self):
        self.check(ONE_SIDE)
        with open(os.path.join(self.tmp, 'docs', 'equivalent.md')) as f:
            self.assertIn('- ' + NOT_RUN, f.read())
        self.assertIn(NOT_RUN, self.check(ONE_SIDE))

    def test_nothing_is_said_when_every_instruction_ran(self):
        out = self.check(BOTH)
        self.assertIn('8 of 8 instructions', out)
        self.assertNotIn('not run', out)

    def test_quiet_stays_quiet(self):
        self.assertNotIn('not run', self.check(ONE_SIDE, '-q'))

    def test_many_ranges_are_cut_short(self):
        sys.path.insert(0, os.path.join(SCRIPTS, 'tools', 'sim'))
        self.addCleanup(sys.path.remove, os.path.join(SCRIPTS, 'tools', 'sim'))
        sys.path.insert(0, os.path.join(SCRIPTS, 'tools'))
        self.addCleanup(sys.path.remove, os.path.join(SCRIPTS, 'tools'))
        import toolpath  # noqa: F401
        import equiv
        total = list(range(0x8C010000, 0x8C010000 + 80, 2))
        text = equiv.unrun_text(total, {a for a in total if a % 8})          # every fourth one missing: ten single instructions
        self.assertTrue(text.startswith('not run: 8c010000 (1), 8c010008 (1)'), text)
        self.assertTrue(text.endswith('and 2 more'), text)
        self.assertEqual(equiv.unrun_text(total, set(total)), '')


if __name__ == '__main__':
    unittest.main()
