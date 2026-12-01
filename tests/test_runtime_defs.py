#!/usr/bin/env python3
"""A function named like one of the compiler's runtime routines gets no C: the generator leaves it, and progress.py counts it with
the functions that have no C form (SHC refuses a definition under such a name, error 2020). No game data, no compiler: synthetic machine code. Stdlib only.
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

PEEK = ("import sys; sys.path[:0] = ['tools']; import toolpath, gen_core; "
        "print(gen_core._custom_convention('_slow_strcmp1'), gen_core._custom_convention('_mine'))")


class TestRuntimeNames(Repo):
    def game(self):
        return self.repo({0: [0x6043, RTS, NOP], 0x40: [0x6043, RTS, NOP]}, {}, [(0, 6, '_slow_strcmp1'), (0x40, 6, '_mine')])

    def test_the_generator_leaves_it(self):
        self.assertEqual(self.tool(self.game(), '-c', PEEK).split(), ['True', 'False'])

    def test_progress_counts_it_apart(self):
        out = self.tool(self.game(), 'tools/progress.py')
        self.assertIn('of the 1 functions that can be C (1 with no C form', out)


if __name__ == '__main__':
    unittest.main()
