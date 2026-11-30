#!/usr/bin/env python3
"""boundaries.py: a case of a switch is not a function. No game data, no compiler: synthetic machine code. Stdlib only.

The table of a switch (`mova` / `mov.l @(r0,rX)` / `jmp`) is a row of addresses inside the code, so the search of the bytes names every
case as "a data word points to it". Listed as entries, they cut their function down to the part before the first case: one switch became
seven functions. A candidate that a jump table of the code leads to is refused, and the function's size takes its cases.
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
SW, TABLE, CASES, DEFAULT = 0x40, 0x50, (0x60, 0x66, 0x6C, 0x72), 0x78
CALLER = 0x20          # a routine only a data word points to: the switch is called by it, so found a round after the cases


def image():
    img = bytearray(b'\x09\x00' * 0x100)

    def put(o, *ws):
        img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
    put(0, RTS, NOP)
    put(CALLER, PR, 0xB000 | (((SW - (CALLER + 6)) // 2) & 0xFFF), NOP, POP, RTS, NOP)
    img[0x180:0x184] = struct.pack('<I', B + CALLER)
    # mov #3,r0 / cmp/hi r0,r4 / bt default / shll2 r4 / mova table,r0 / mov.l @(r0,r4),r0 / jmp @r0 / nop
    put(SW, 0xE003, 0x3406, 0x8900 | ((DEFAULT - (SW + 8)) // 2), 0x4408, 0xC701, 0x004E, 0x402B, NOP)
    for k, c in enumerate(CASES):
        img[TABLE + 4 * k:TABLE + 4 * k + 4] = struct.pack('<I', B + c)
        put(c, 0xE000 | k, RTS, NOP)
    put(DEFAULT, RTS, NOP)
    return bytes(img)


class TestCases(unittest.TestCase):
    def test_the_cases_stay_in_their_function(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for name, data in (('1ST_READ.BIN', image()), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 4 main\n')):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'tools/common/boundaries.py', '--discover', '--apply'], cwd=tmp, capture_output=True,
                           text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(tmp, 'functions.txt')) as f:
            sizes = {int(l.split()[1], 16) - B: int(l.split()[2]) for l in f if l.startswith('F ')}
        self.assertEqual(sorted(sizes), [0, CALLER, SW], r.stdout)
        self.assertEqual(sizes[SW], DEFAULT + 4 - SW, r.stdout)


if __name__ == '__main__':
    unittest.main()
