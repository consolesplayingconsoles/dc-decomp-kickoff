#!/usr/bin/env python3
"""Register liveness counts both floats of a pair move: with FPSCR.SZ set (`fschg`), `fmov.s fr6,@r5` stores fr6 and fr7
(scripts/tools/5-generated/gen_equiv/gen_core.py, reg_liveness). No game data, no compiler. Stdlib only.

The disassembly names one register (`fr6`) whatever the mode, so the liveness saw only fr6 read by a pair store: the odd one, loaded
by the pair load before it, was taken for dead, its load dropped, and the store wrote the value that register held before.
The mode each instruction can run in is followed from 0 at entry: an fmov that can run with SZ set reads its float registers' pair
partners too; one after the mode is switched back reads one register, and a function without `fschg` is not changed.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
BASE = 0x0C010000

PAIRS = [('fschg', '', 0), ('fmov.s', '@r4+,fr6', 2), ('fmov.s', 'fr6,@r5', 4), ('fschg', '', 6), ('rts', '', 8), ('nop', '', 10)]
BACK = [('fschg', '', 0), ('fmov.s', '@r4+,fr6', 2), ('fschg', '', 4), ('fmov.s', 'fr2,@r5', 6), ('rts', '', 8), ('nop', '', 10)]
SINGLE = [('fmov.s', '@r4+,fr6', 0), ('fmov.s', 'fr6,@r5', 2), ('rts', '', 4), ('nop', '', 6)]
CODE = {'pairs': [0xF3FD, 0xF649, 0xF56A, 0xF3FD, 0x000B, 0x0009], 'back': [0xF3FD, 0xF649, 0xF3FD, 0xF52A, 0x000B, 0x0009], 'single': [0xF649, 0xF56A, 0x000B, 0x0009]}


def live_at(ins, at, code):
    """The registers live on entry to ins[at], from gen_core run in a temp copy of the tools."""
    tmp = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(b''.join(struct.pack('<H', w) for w in code))
        with open(os.path.join(tmp, 'BASE'), 'w') as f:
            f.write('%08X\n' % BASE)
        with open(os.path.join(tmp, 'functions.txt'), 'w') as f:
            f.write('F %08x %d pairs\n' % (BASE, 2 * len(code)))
        os.makedirs(os.path.join(tmp, 'src'))
        script = ("import sys; sys.path.insert(0, 'tools'); import toolpath, gen_core\n"
                  "ins = %r\n"
                  "print(sorted(gen_core.reg_liveness(ins, {pc: i for i, (_, _, pc) in enumerate(ins)})[%d]))\n" % (ins, at))
        return subprocess.run([sys.executable, '-c', script], cwd=tmp, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True).stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class PairLiveness(unittest.TestCase):
    def test_a_pair_store_keeps_the_odd_register_live(self):
        out = live_at(PAIRS, 2, CODE['pairs'])
        self.assertIn("'fr6'", out, 'fr6 is read by the store: %s' % out)
        self.assertIn("'fr7'", out, 'fr7 is stored with fr6 in a function with fschg: %s' % out)

    def test_a_move_after_the_mode_is_switched_back_reads_one_register(self):
        out = live_at(BACK, 3, CODE['back'])
        self.assertIn("'fr2'", out, 'fr2 is read by the store: %s' % out)
        self.assertNotIn("'fr3'", out, 'with SZ clear again the store reads fr2 alone: %s' % out)

    def test_a_function_without_fschg_is_unchanged(self):
        out = live_at(SINGLE, 1, CODE['single'])
        self.assertIn("'fr6'", out, 'fr6 is read by the store: %s' % out)
        self.assertNotIn("'fr7'", out, 'a single move reads fr6 alone: %s' % out)


if __name__ == '__main__':
    unittest.main()
