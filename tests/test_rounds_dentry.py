#!/usr/bin/env python3
"""boundaries.py --discover --apply repeats until a round adds nothing, and consistency.py reports a data entry used as code. No game
data, no compiler: synthetic machine code. Stdlib only.

    rounds    main branches to a routine listed nowhere, which branches to another: one run lists both (it took one run each)
    called    a `D` entry that listed code calls, or that the C calls by its address, is reported; a `D` entry only read is not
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


def bsr(at, to):
    return 0xB000 | (((to - at - 4) // 2) & 0xFFF)


class Repo(unittest.TestCase):
    def repo(self, words, functions):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x100)
        for o, ws in words.items():
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        for name, data in (('1ST_READ.BIN', bytes(img)), ('BASE', b'8C010000\n'), ('functions.txt', functions.encode())):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        for d in ('src', 'state', 'tests', 'build'):
            os.makedirs(os.path.join(tmp, d), exist_ok=True)
        return tmp

    def run_tool(self, tmp, *args):
        r = subprocess.run([sys.executable] + list(args), cwd=tmp, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout


class TestRounds(Repo):
    def test_one_run_lists_what_each_round_uncovers(self):
        first, second = 0x40, 0x80
        tmp = self.repo({0: [PR, bsr(2, first), NOP, POP, RTS, NOP],
                         first: [PR, bsr(first + 2, second), NOP, POP, RTS, NOP],
                         second: [PR, POP, RTS, NOP]}, 'F %08x 12 main\n' % B)
        out = self.run_tool(tmp, 'tools/common/boundaries.py', '--discover', '--apply')
        with open(os.path.join(tmp, 'functions.txt')) as f:
            listed = {int(l.split()[1], 16) & 0xFFFFFF for l in f if l.startswith('F ')}
        self.assertEqual(listed, {0x010000, 0x010040, 0x010080}, out)
        self.assertIn('3 rounds', out)

    def test_discover_without_apply_writes_nothing(self):
        tmp = self.repo({0: [PR, bsr(2, 0x40), NOP, POP, RTS, NOP], 0x40: [RTS, NOP]}, 'F %08x 12 main\n' % B)
        self.run_tool(tmp, 'tools/common/boundaries.py', '--discover')
        with open(os.path.join(tmp, 'functions.txt')) as f:
            self.assertEqual(f.read(), 'F %08x 12 main\n' % B)


class TestDataEntry(Repo):
    FUNCTIONS = 'F %08x 12 main\nD %08x 8 called_data\nD %08x 8 read_data\nD %08x 8 c_called\n' % (B, B + 0x40, B + 0x60, B + 0x80)

    def test_data_entry_used_as_code_is_reported(self):
        tmp = self.repo({0: [PR, bsr(2, 0x40), NOP, POP, RTS, NOP], 0x40: [RTS, NOP], 0x80: [RTS, NOP]}, self.FUNCTIONS)
        with open(os.path.join(tmp, 'src', 'gen_a.c'), 'w') as f:
            f.write('int f(void)\n{\n    return ((int (*)(void))(0x8C010080))();\n}\nint g(void)\n{\n    return *(int *)0x8C010060;\n}\n')
        out = self.run_tool(tmp, 'tools/common/consistency.py')
        got = sorted(l.split()[2] for l in out.splitlines() if l.startswith('data entry:'))
        self.assertEqual(got, ['c_called', 'called_data'], out)


if __name__ == '__main__':
    unittest.main()
