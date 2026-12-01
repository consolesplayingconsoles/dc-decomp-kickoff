#!/usr/bin/env python3
"""An entry that is likely no function is left out of the report's table and listed for cleanup (scripts/tools/5-generated/classify.py
likely_not_function, progress.py, remaining.py). No game data, no compiler: synthetic bytes. Stdlib only.

A table of pointers listed as a function decodes as code that reads registers nothing set, so it was counted with the functions that
have no C form: done apart, on no list. What tells it from a routine with a convention of its own: it "branches" to a place where no
function is.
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
B = 0x0C0D5000
RTS, NOP = 0x000B, 0x0009
TABLE_A = [0x84A4, 0x0C96, 0x6FCC, 0x0C95, 0xD7C4, 0x0C95, 0x2F0C, 0x0C96, 0xAA20, 0x0C94]      # five pointers; AA20 reads as `bra`
TABLE_B = [0xAA20, 0x0C94]
FUNCS = [(0, 4, 'real'), (0x40, 6, 'convention'), (0xCC0, 20, 'table_a'), (0xD18, 4, 'table_b')]
PEEK = '''import sys
sys.path[:0] = ['tools']
import toolpath, classify
exe = open('1ST_READ.BIN', 'rb').read()
spans = [(0x0C0D5000, 8), (0x0C0D5040, 6), (0x0C0D5080, 16), (0x0C0D5200, 4)]
for a, sz in spans[:3]:
    print(classify.likely_not_function(exe, 0x0C0D5000, a, sz, spans))
'''


class Repo(unittest.TestCase):
    def repo(self, code, funcs):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x800)
        for o, ws in code.items():
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        for d in ('src', 'tests', 'state', 'build', 'docs'):
            os.makedirs(os.path.join(tmp, d))
        files = {'1ST_READ.BIN': bytes(img), 'BASE': b'%08X\n' % B, 'sdk-verified.txt': b'',
                 'functions.txt': ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in funcs).encode()}
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        return tmp

    def tool(self, tmp, *args):
        r = subprocess.run([sys.executable] + list(args), cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout, r.stderr


class TestNotFunction(Repo):
    def game(self):
        return self.repo({0: [RTS, NOP], 0x40: [0x6093, RTS, NOP], 0xCC0: TABLE_A, 0xD18: TABLE_B}, FUNCS)

    def test_the_table_of_the_report_does_not_count_them(self):
        out, err = self.tool(self.game(), 'tools/progress.py')
        self.assertIn('of the 1 functions that can be C (1 with no C form', out)      # real; convention apart
        self.assertIn('(0 of 2)', out)                                               # two functions in all
        self.assertNotIn('table_', out)
        self.assertIn('2 entries are likely no functions and are left out', err)

    def test_remaining_lists_them_for_cleanup(self):
        out, err = self.tool(self.game(), 'tools/5-generated/remaining.py')
        for name in ('table_a', 'table_b'):
            self.assertRegex(out, r'likely not a function: %s\b.*where no function is' % name)
        self.assertNotIn('likely not a function: convention', out)
        with open(os.path.join(self.game_dir, 'state', 'remaining.md')) as f:
            self.assertIn('table_a', f.read())

    def setUp(self):
        self.game_dir = None
        orig = self.repo

        def keep(*a):
            self.game_dir = orig(*a)
            return self.game_dir
        self.repo = keep

    def test_a_real_branch_out_is_no_sign(self):
        bra = lambda at, to: 0xA000 | (((to - at - 4) // 2) & 0xFFF)
        code = {0: [bra(0, 0x0C), NOP, RTS, NOP],          # into the gap after it: a size listed short
                0x40: [bra(0x40, 0x84), NOP, RTS],          # into the middle of another listed function: a shared tail
                0x80: [bra(0x80, 0x400), NOP, RTS, NOP, RTS, NOP, RTS, NOP]}      # past the next entry, to a place where nothing is listed
        tmp = self.repo(code, [(0, 8, 'short'), (0x40, 6, 'shares'), (0x80, 16, 'astray'), (0x200, 4, 'later')])
        with open(os.path.join(tmp, 'peek.py'), 'w') as f:
            f.write(PEEK)
        out, _ = self.tool(tmp, 'peek.py')
        got = out.strip().split('\n')
        self.assertEqual(got[:2], ['None', 'None'])
        self.assertIn('0c0d5400', got[2])


if __name__ == '__main__':
    unittest.main()
