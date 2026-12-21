#!/usr/bin/env python3
"""missed_funcs.py lists code that follows a function's last rts (scripts/tools/1-2-baseline/missed_funcs.py, the search in
scripts/tools/common/boundaries.py). A routine with no prologue and no pool load, which nothing in the executable points to, was
listed by no rule: it stayed inside the gap of the function before it. It is a candidate when the words right after the rts and
its delay slot run as instructions to an rts of their own, and the function before does not load them as its literal pool.
No game data, no compiler: synthetic machine code. Stdlib only.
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
B = 0x0C010000
RTS, NOP, NOT_CODE = 0x000B, 0x0009, 0xFFFF
F1, HIDDEN, NEXT, F2, POOL, F3, DATA, F4, STRAY = 0x00, 0x06, 0x0C, 0x22, 0x28, 0x40, 0x46, 0x60, 0x66


def image():
    img = bytearray(struct.pack('<H', NOP) * 0x80)

    def put(o, *ws):
        img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)

    put(F1, 0xE001, RTS, NOP)                    # mov #1,r0; rts; nop
    put(HIDDEN, 0xE002, RTS, NOP)                # a routine no entry lists: mov #2,r0; rts; nop
    put(NEXT, 0xE007, RTS, NOP)                  # and another right after it
    put(F2, 0xD001, RTS, NOP)                    # mov.l @(POOL,pc),r0; rts; nop
    put(POOL, 0xE005, RTS, NOP)                  # its pool word: read as instructions it is mov #5,r0; rts
    put(F3, 0xE003, RTS, NOP)
    put(DATA, *[NOT_CODE] * 13)                  # words that are no instruction, up to F4
    put(F4, 0xE004, RTS, NOP)
    put(STRAY, 0xE006, NOT_CODE, NOT_CODE)       # one instruction, then no instruction: it reaches no rts
    return bytes(img)


class TestAfterRts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp.name, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(tmp.name, '1ST_READ.BIN'), 'wb') as f:
            f.write(image())
        with open(os.path.join(tmp.name, 'BASE'), 'w') as f:
            f.write('%08X\n' % B)
        with open(os.path.join(tmp.name, 'functions.txt'), 'w') as f:
            for o, n in ((F1, 'f1'), (F2, 'f2'), (F3, 'f3'), (F4, 'f4')):
                f.write('F %08x 6 %s\n' % (B + o, n))
        r = subprocess.run([sys.executable, 'tools/1-2-baseline/missed_funcs.py', '1ST_READ.BIN', '%08X' % B, 'functions.txt'],
                           cwd=tmp.name, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        cls.out = r.stdout
        cls.listed = {int(l.split()[0], 16) - B: l for l in r.stdout.splitlines() if l[:8].strip() and len(l.split()[0]) == 8}

    def test_code_after_the_last_rts_is_a_candidate(self):
        self.assertIn(HIDDEN, self.listed, 'the routine after f1 is listed:\n' + self.out)
        self.assertIn('after f1', self.listed[HIDDEN], 'it is listed with the function it follows')

    def test_the_routine_after_a_candidate_is_one_too(self):
        self.assertIn(NEXT, self.listed, 'the routine after the first unlisted one is listed:\n' + self.out)

    def test_a_pool_the_function_loads_is_not_a_candidate(self):
        self.assertNotIn(POOL, self.listed, 'the word f2 loads as its pool is not listed, though it reads as instructions')

    def test_words_that_are_no_instruction_are_not_a_candidate(self):
        self.assertNotIn(DATA, self.listed, 'data after f3 is not listed')

    def test_code_that_reaches_no_rts_is_not_a_candidate(self):
        self.assertNotIn(STRAY, self.listed, 'an instruction followed by words that are none is not listed')


if __name__ == '__main__':
    unittest.main()
