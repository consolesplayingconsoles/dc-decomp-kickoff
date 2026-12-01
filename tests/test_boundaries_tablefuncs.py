#!/usr/bin/env python3
"""boundaries.py: a routine that a table of addresses leads to is a function when it saves pr; a case of a switch does not (a
case runs in its function's frame). Refused as "a case of the jump", two routines listed as one entry were found and never added. No game data, no compiler: synthetic machine code. Stdlib only.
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
RTS, NOP, PR, POP = 0x000B, 0x0009, 0x4F22, 0x4F26


class Repo(unittest.TestCase):
    def repo(self, code, longs, functions, src=None):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x100)
        for o, ws in code.items():
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        for o, v in longs.items():
            img[o:o + 4] = struct.pack('<I', v)
        text = ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in functions)
        for d in ('src', 'tests', 'state', 'build', 'docs'):
            os.makedirs(os.path.join(tmp, d))
        files = {'1ST_READ.BIN': bytes(img), 'BASE': b'8C010000\n', 'functions.txt': text.encode()}
        files.update({os.path.join('src', n): t.encode() for n, t in (src or {}).items()})
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        return tmp

    def tool(self, tmp, *args, code=0):
        r = subprocess.run([sys.executable] + list(args), cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

DISP = [0xE102, 0x3412, 0x8908, 0x4408, 0xC701, 0x004E, 0x402B, NOP]      # bounds check / mova table / mov.l @(r0,r4),r0 / jmp @r0
PLAIN = [NOP, NOP, NOP, 0x4408] + DISP[4:]                                # the same with no bounds check: a table of routines
TWO = [PR, POP, RTS, NOP, PR, POP, RTS, NOP]                              # two routines, each saving pr


def switch(arms, rest, head=DISP):
    """(code, longs): the dispatcher at 0, its two-entry table at 0x10, a return at 0x18, and what the table leads to."""
    code = {0: head, 0x18: [RTS, NOP]}
    code.update(rest)
    return code, {0x10: B + arms[0], 0x14: B + arms[1]}


class TestTableRoutines(Repo):
    def plan(self, head):
        tmp = self.repo(*switch((0x40, 0x48), {0x40: TWO}, head), [(0, 28, 'disp'), (0x40, 16, 'both')])
        with open(os.path.join(tmp, 'cand.txt'), 'w') as f:
            f.write(self.tool(tmp, 'tools/common/boundaries.py', '--discover'))
        return self.tool(tmp, 'tools/common/boundaries.py', 'cand.txt')

    def test_a_routine_behind_a_bounded_table_is_added(self):
        out = self.plan(DISP)
        self.assertRegex(out, r'0c010048\s+function\b')
        self.assertIn('1 new functions, 1 entries cut', out)

    def test_a_routine_behind_a_table_with_no_bounds_check_is_added(self):
        self.assertRegex(self.plan(PLAIN), r'0c010048\s+function\b')

    def test_a_case_that_saves_no_pr_is_still_refused(self):
        tmp = self.repo(*switch((0x40, 0x48), {0x40: [0xE001, RTS, NOP, NOP, 0xE002, RTS, NOP]}), [(0, 28, 'disp'), (0x40, 14, 'both')])
        with open(os.path.join(tmp, 'cand.txt'), 'w') as f:
            f.write('0c010048\n')
        self.assertRegex(self.tool(tmp, 'tools/common/boundaries.py', 'cand.txt'), r'0c010048\s+not a function\s.*a case of the jump')


if __name__ == '__main__':
    unittest.main()
