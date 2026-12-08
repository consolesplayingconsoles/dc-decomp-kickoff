#!/usr/bin/env python3
"""What a function takes is read from the instructions its code reaches, not from the words of a literal pool (scripts/tools/
5-generated/gen_equiv/gen_core.py callee_arity). No game data, no compiler: synthetic machine code read by the real disassembler.
Stdlib only.

A pool the code branches over holds constants, and a constant can decode as an instruction. One that decodes as a read of r1
made the function look like a routine that saves the caller's registers, which takes only its buffer: it counted no arguments,
and a call to it was written without any.

    over a pool    a function reads r4, branches over a constant that decodes as `mov.b @(r0,r1),r0`, and reads r5: two arguments
    no pool        the same function without the constant counts the same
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
BASE = 0x8C010000
RTS, NOP = 0x000B, 0x0009


def program():
    # mov r4,r0 / bra +0x0C / nop / nop / the constant 0xFF00001C (its low word reads r0 and r1) / add r5,r0 / rts / nop
    over_pool = [0x6043, 0xA003, NOP, NOP, 0x001C, 0xFF00, 0x305C, RTS, NOP]
    no_pool = [0x6043, 0x305C, RTS, NOP]
    return [('over_pool', BASE, over_pool), ('no_pool', BASE + 0x40, no_pool)]


SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_core
for n in sys.argv[1:]:
    print(n, gen_core.callee_arity(n))
"""


class TestPoolWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        funcs = program()
        image = bytearray(b'\x09\x00' * 128)
        for _, a, words in funcs:
            image[a - BASE:a - BASE + 2 * len(words)] = b''.join(struct.pack('<H', w) for w in words)
        with open(os.path.join(cls.tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(bytes(image))
        with open(os.path.join(cls.tmp, 'BASE'), 'w') as f:
            f.write('%08X\n' % BASE)
        with open(os.path.join(cls.tmp, 'functions.txt'), 'w') as f:
            f.write(''.join('F %08x %d %s\n' % (a, 2 * len(w), n) for n, a, w in funcs))
        out = subprocess.run([sys.executable, '-c', SCRIPT] + [n for n, _, _ in funcs], cwd=cls.tmp, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, universal_newlines=True).stdout
        cls.out = out
        cls.got = dict(l.split(' ', 1) for l in out.splitlines() if ' ' in l)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_constant_branched_over_is_not_read_as_code(self):
        self.assertEqual(self.got.get('over_pool'), '(2, 0)', 'r4 and r5 are read, the constant is not an instruction:\n' + self.out)

    def test_the_same_code_without_the_constant(self):
        self.assertEqual(self.got.get('no_pool'), '(2, 0)', 'r4 and r5 are read:\n' + self.out)


if __name__ == '__main__':
    unittest.main()
