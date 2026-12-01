#!/usr/bin/env python3
"""checksizes.py reports an entry that is, or holds, a case of another entry's jump table (a piece of that function listed apart),
and --hidden a routine that a table inside the entry leads to (a dispatcher and its routines listed as one). No game data, no compiler: synthetic machine code. Stdlib only.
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


class TestTables(Repo):
    def test_an_entry_that_is_a_case_of_another_entrys_table(self):
        tmp = self.repo(*switch((0x40, 0x42), {0x40: [0xE001, 0xE002, 0xE003, RTS, NOP]}), [(0, 28, 'disp'), (0x40, 10, 'arms')])
        out = self.tool(tmp, 'tools/1-2-baseline/checksizes.py')
        self.assertRegex(out, r'arms\s+a case of the jump at 8c01000c \(disp\)')
        self.assertIn('1 function(s) to look at', out)

    def test_routines_behind_a_table_are_no_cases(self):
        tmp = self.repo(*switch((0x40, 0x48), {0x40: TWO}), [(0, 28, 'disp'), (0x40, 8, 'one'), (0x48, 8, 'two')])
        self.assertIn('0 function(s) to look at', self.tool(tmp, 'tools/1-2-baseline/checksizes.py'))

    def test_hidden_names_a_routine_behind_the_entrys_own_table(self):
        tmp = self.repo(*switch((0x20, 0x28), {0x20: TWO}), [(0, 0x30, 'big')])
        out = self.tool(tmp, 'tools/1-2-baseline/checksizes.py', '--hidden')
        self.assertRegex(out, r'big\s+hides a function at 8c010020\s+-> size 32')


if __name__ == '__main__':
    unittest.main()
