#!/usr/bin/env python3
"""boundaries.py --discover is the one search for routines no entry lists: what listed code jumps, calls or hands on, and what only
the bytes show (a data table's pointer, a prologue or a tiny leaf after the end of a function). It takes no option for any of them; a
routine only a data table points to was left out of a whole game's loop of --discover rounds when it needed one. missed_funcs.py prints
the part from the bytes. No game data, no compiler: synthetic machine code. Stdlib only.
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
# data pointer, unused tiny leaf, address handed on, bsr target, unused with a prologue, data pointer without one, floats
A, LEAF, HANDED, CALLED, UNUSED, PLAIN, FLOATS, REG = 0x40, 0x80, 0xA0, 0xC0, 0xE0, 0x100, 0x120, 0x140


def image():
    img = bytearray(b'\x09\x00' * 0x400)

    def put(o, *ws):
        img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)

    def long(o, v):
        img[o:o + 4] = struct.pack('<I', v)

    movl = lambda at, pool, r: 0xD000 | (r << 8) | ((pool - ((at & ~3) + 4)) // 4)
    put(0, PR, movl(2, 0x18, 4), movl(4, 0x1C, 1), 0x410B, NOP, 0xB000 | ((CALLED - 0x0E) // 2), NOP, POP, RTS, NOP)
    long(0x18, B + HANDED)
    long(0x1C, B + REG)
    for o in (A, HANDED, UNUSED):
        put(o, PR, 0xE001, POP, RTS, NOP)
    put(LEAF, 0xD001, RTS, NOP, NOP)
    long(LEAF + 8, 0x12345678)
    put(CALLED, 0xE001, RTS, NOP)
    put(PLAIN - 4, RTS, NOP)
    put(PLAIN, 0xE002, RTS, NOP)
    for k, v in enumerate((0x3F800000, 0x40000000, 0x40800000)):
        long(FLOATS + 4 * k, v)
    put(REG, RTS, NOP)
    for k, v in enumerate((B + A, B + PLAIN, B + FLOATS)):
        long(0x300 + 4 * k, v)
    return bytes(img)


class TestGaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(cls.tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(image())
        with open(os.path.join(cls.tmp, 'BASE'), 'w') as f:
            f.write('%08X\n' % B)
        with open(os.path.join(cls.tmp, 'functions.txt'), 'w') as f:
            f.write('F %08x 20 main\nF %08x 4 reg\n' % (B, B + REG))

    def found(self, *args):
        r = subprocess.run([sys.executable] + list(args), cwd=self.tmp, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return {int(l.split()[0], 16) & 0xFFFFFF for l in r.stdout.splitlines() if l[:1] not in ('', '#') and ' ' in l and len(l.split()[0]) == 8}

    def at(self, *offsets):
        return {0x010000 + o for o in offsets}

    def test_discover_names_everything_with_no_option(self):
        self.assertEqual(self.found('tools/common/boundaries.py', '--discover'), self.at(A, LEAF, HANDED, CALLED, UNUSED, PLAIN))

    def test_an_executable_of_odd_length_ending_in_a_gap(self):
        path = os.path.join(self.tmp, '1ST_READ.BIN')
        with open(path, 'wb') as f:
            f.write(image() + b'\x00\x09\x00')
        try:
            self.assertEqual(self.found('tools/common/boundaries.py', '--discover'), self.at(A, LEAF, HANDED, CALLED, UNUSED, PLAIN))
        finally:
            with open(path, 'wb') as f:
                f.write(image())

    def test_missed_funcs_prints_the_same_rules(self):
        got = self.found('tools/1-2-baseline/missed_funcs.py', '1ST_READ.BIN', '%08X' % B, 'functions.txt')
        self.assertEqual(got, self.at(A, LEAF, HANDED, UNUSED, PLAIN))


if __name__ == '__main__':
    unittest.main()
