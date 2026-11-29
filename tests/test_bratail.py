#!/usr/bin/env python3
"""A `bra` into another listed function is a tail call (scripts/tools/5-generated/gen_equiv/gen_core.py callee_arity, entry_reads).
No game data, no compiler: synthetic machine code read by the real disassembler. Stdlib only.

A short routine that sets a register and jumps on with `bra` (a library thunk) hands its other argument registers to the target. The
argument counter followed `jmp`, `bsr` and `jsr` but not `bra`, and the register follower took the branch for an exit: the thunk
counted no argument, its callers were written without them, and the checker, told it reads no register, compared them on none.

    thunk       `bra target`, target reading r4 and r5: takes what target takes
    sets one    `mov #1,r5; bra target`: takes r4 only
    in slot     `bra target; mov #1,r5` (the delay slot): the same
    internal    a `bra` inside the function is no tail call
    into body   a `bra` into the middle of another function (a shared epilogue): not a tail call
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


def bra(src, dst):
    return 0xA000 | (((dst - (src + 4)) // 2) & 0xFFF)


def program():
    at = lambda k: BASE + 0x20 * k
    target = [0x6043, 0x305C, 0x000B, 0x0009]                    # mov r4,r0 / add r5,r0 / rts / nop
    return [('target', at(0), target),
            ('thunk', at(1), [bra(at(1), at(0)), 0x0009]),
            ('sets_one', at(2), [0xE501, bra(at(2) + 2, at(0)), 0x0009]),
            ('in_slot', at(3), [bra(at(3), at(0)), 0xE501]),
            ('internal', at(4), [bra(at(4), at(4) + 6), 0x0009, 0x0009, 0x000B, 0x0009]),
            ('into_body', at(5), [bra(at(5), at(0) + 4), 0x0009])]


SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_core
for n in sys.argv[1:]:
    r = gen_core.entry_reads(n)
    print(n, gen_core.callee_arity(n), None if r is None else sorted(r))
"""


class TestBraTail(unittest.TestCase):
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
        cls.got = {l.split(' ', 1)[0]: l.split(' ', 1)[1] for l in out.splitlines() if ' ' in l}
        cls.out = out

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def check(self, name, want):
        self.assertEqual(self.got.get(name), want, self.out)

    def test_target(self):
        self.check('target', "(2, 0) ['r4', 'r5']")

    def test_thunk_takes_what_its_target_takes(self):
        self.check('thunk', "(2, 0) ['r4', 'r5']")

    def test_register_the_thunk_sets_is_not_its_argument(self):
        self.check('sets_one', "(1, 0) ['r4']")

    def test_register_set_in_the_delay_slot_is_not_its_argument(self):
        self.check('in_slot', "(1, 0) ['r4']")

    def test_branch_inside_the_function_is_no_tail_call(self):
        self.check('internal', '(0, 0) []')

    def test_branch_into_another_functions_body_is_no_tail_call(self):
        self.check('into_body', '(0, 0) []')


if __name__ == '__main__':
    unittest.main()
