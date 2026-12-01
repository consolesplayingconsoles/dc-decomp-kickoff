#!/usr/bin/env python3
"""rawcalls.py also lists C that calls a listed function by its address: once an entry is added, such a call is on no list, and
its cast, not the function's definition, says what it passes. Listed only: it does not fail the check. No game data, no compiler: synthetic machine code. Stdlib only.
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

CALLS = 'int main(void)\n{\n    return ((int (*)(void))(0x%08X))();\n}\n'


class TestListed(Repo):
    def game(self, target):
        return self.repo({0: [RTS, NOP], 0x40: [RTS, NOP]}, {}, [(0, 4, 'main'), (0x40, 4, 'added')], {'gen_a.c': CALLS % target})

    def test_a_call_to_a_listed_function_by_address_is_named(self):
        for target in (0x8C010040, 0x0C010040, 0xAC010040):
            out = self.tool(self.game(target), 'tools/5-generated/rawcalls.py')
            self.assertIn('main calls added by its address 0x0c010040: call it by name (src/gen_a.c)', out)

    def test_a_call_into_unlisted_code_still_fails(self):
        out = self.tool(self.game(0x8C010080), 'tools/5-generated/rawcalls.py', code=1)
        self.assertNotIn('by name', out)


if __name__ == '__main__':
    unittest.main()
