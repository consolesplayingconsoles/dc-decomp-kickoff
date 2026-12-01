#!/usr/bin/env python3
"""checksizes.py: a short entry that runs on into a listed function with callers of its own is a second entry point of it: it
is not "no rts in the body", and --merge leaves the two apart (merged, the callers of the second lost their function). No game data, no compiler: synthetic machine code. Stdlib only.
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

def bsr(at, to):
    return 0xB000 | (((to - at - 4) // 2) & 0xFFF)


class TestSecondEntry(Repo):
    FUNCS = [(0, 16, 'main'), (0x40, 2, 'seven'), (0x42, 6, 'body')]

    def game(self, calls_body):
        main = [PR, bsr(2, 0x42) if calls_body else NOP, NOP, bsr(6, 0x40), NOP, POP, RTS, NOP]
        return self.repo({0: main, 0x40: [0xE407], 0x42: [0x6043, RTS, NOP]}, {}, self.FUNCS)

    def test_it_is_not_a_function_without_a_return(self):
        out = self.tool(self.game(True), 'tools/1-2-baseline/checksizes.py')
        self.assertNotIn('no rts', out)
        self.assertRegex(out, r'seven\s+a second entry point of body')
        self.assertIn('0 function(s) to look at', out)

    def test_merge_leaves_it(self):
        out = self.tool(self.game(True), 'tools/1-2-baseline/checksizes.py', '--merge')
        self.assertIn('0 merge(s)', out)
        self.assertRegex(out, r'seven\s+a second entry point of body')

    def test_a_next_entry_nobody_else_reaches_is_still_merged(self):
        out = self.tool(self.game(False), 'tools/1-2-baseline/checksizes.py', '--merge')
        self.assertIn('1 merge(s)', out)

    def test_a_data_word_holding_its_address_is_a_caller(self):
        tmp = self.game(False)
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'r+b') as f:
            f.seek(0x80)
            f.write(struct.pack('<I', B + 0x42))
        self.assertIn('0 merge(s)', self.tool(tmp, 'tools/1-2-baseline/checksizes.py', '--merge'))


if __name__ == '__main__':
    unittest.main()
