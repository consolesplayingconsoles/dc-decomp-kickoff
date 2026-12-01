#!/usr/bin/env python3
"""boundaries.py --discover lists a routine whose address only a pool constant of listed code holds, in a gap or inside another
entry, and the plan makes it a function. No game data, no compiler: synthetic machine code. Stdlib only.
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

MOVL_R4 = 0xD401                 # mov.l @(8,pc),r4 at offset 0


class TestPoolPrologue(Repo):
    def plan(self, tmp):
        with open(os.path.join(tmp, 'cand.txt'), 'w') as f:
            f.write(self.tool(tmp, 'tools/common/boundaries.py', '--discover'))
        return self.tool(tmp, 'tools/common/boundaries.py', 'cand.txt')

    def test_in_a_gap(self):
        out = self.plan(self.repo({0: [MOVL_R4, RTS, NOP], 0x40: [PR, POP, RTS, NOP]}, {8: B + 0x40}, [(0, 12, 'main')]))
        self.assertRegex(out, r'0c010040\s+function\b')

    def test_inside_another_entry(self):
        out = self.plan(self.repo({0: [MOVL_R4, RTS, NOP], 0x40: [RTS, NOP, PR, POP, RTS, NOP]}, {8: B + 0x44},
                                  [(0, 12, 'main'), (0x40, 12, 'big')]))
        self.assertRegex(out, r'0c010044\s+function\b')
        self.assertIn('1 entries cut', out)


if __name__ == '__main__':
    unittest.main()
