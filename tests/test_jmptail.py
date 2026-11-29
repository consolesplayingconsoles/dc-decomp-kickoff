#!/usr/bin/env python3
"""A `jmp` through a register that names a listed function reads what that function reads (scripts/tools/5-generated/gen_equiv/
gen_core.py entry_reads). No game data, no compiler: synthetic machine code read by the real disassembler. Stdlib only.

The register follower answered "not known" for every thunk ending in such a jump, so a caller whose file declared the thunk `(void)`
was compared on none of the arguments the original passed it.

    jmp        `mov.l pool,r1; jmp @r1` to a target reading r4 and r5: reads both, and a call to it is compared on them
    sets one   `mov #1,r5` first: reads r4 only
    pointer    the register is loaded again from memory before the jump: not known, the pool word is not the target
    unlisted   the pool word names no listed function: not known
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
NOP = 0x0009


def at(k):
    return BASE + 0x40 * k


def long(v):
    return [v & 0xFFFF, v >> 16]


def program():
    return [('target', at(0), [0x6043, 0x305C, 0x000B, NOP]),                                       # mov r4,r0 / add r5,r0
            ('by_jmp', at(1), [0xD101, 0x412B, NOP, NOP] + long(at(0))),                            # mov.l pool,r1 / jmp @r1
            ('sets_one', at(2), [0xE501, 0xD101, 0x412B, NOP] + long(at(0))),                       # mov #1,r5 first
            ('pointer', at(3), [0xD101, 0x6112, 0x412B, NOP] + long(at(0))),                        # mov.l @r1,r1 before the jump
            ('unlisted', at(4), [0xD101, 0x412B, NOP, NOP] + long(at(7)))]


SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_core, equiv
for n in sys.argv[1:]:
    r = gen_core.entry_reads(n)
    a = 0x0C000000 | (gen_core.SPANS[n][0] & 0x1FFFFFFF)
    equiv.READS_NAME[a] = n
    v = equiv.callview('%08X' % a, ['00000001', '00000002', '0', '0'], ['0'] * 8, {a: (0, 0)}, None, [True, True, False, False])
    print(n, None if r is None else sorted(r), v[1])
"""


class TestJmpTail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        funcs = program()
        image = bytearray(b'\x09\x00' * 512)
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
        cls.got = {l.split(' ', 1)[0]: l.split(' ', 1)[1] for l in out.splitlines() if ' ' in l}
        cls.out = out

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def check(self, name, want):
        self.assertEqual(self.got.get(name), want, self.out)

    def test_jump_to_a_function_reads_what_it_reads(self):
        self.check('by_jmp', "['r4', 'r5'] ['00000001', '00000002']")

    def test_register_the_thunk_sets_is_not_read(self):
        self.check('sets_one', "['r4'] ['00000001']")

    def test_register_loaded_from_memory_is_not_known(self):
        self.check('pointer', 'None []')

    def test_unlisted_target_is_not_known(self):
        self.check('unlisted', 'None []')


if __name__ == '__main__':
    unittest.main()
