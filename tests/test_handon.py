#!/usr/bin/env python3
"""A function that hands an incoming register on to a callee takes it as its own argument (scripts/tools/5-generated/gen_equiv/
gen_core.py callee_arity, entry_reads). No game data, no compiler: synthetic machine code read by the real disassembler. Stdlib only.

    after leaf    a short function calls a leaf that writes none of r4-r7 (one that reads a status register), then a target with r4
                  as it came: r4 is its argument. The counter took the leaf for what the function passes its arguments on to, and the
                  register follower took every call to destroy r4-r7
    long tail     the same, ending in a `bra` to the target
    float in slot `fldi1 fr5` in the delay slot of the call: fr5 is the function's own value, fr4 is handed on
    after a call that does use them up, r4 is not handed on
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
PUSH_PR, POP_PR, RTS, NOP, SET_R5 = 0x4F22, 0x4F26, 0x000B, 0x0009, 0xE501


def at(k):
    return BASE + 0x40 * k


def bsr(src, dst):
    return 0xB000 | (((dst - (src + 4)) // 2) & 0xFFF)


def bra(src, dst):
    return 0xA000 | (((dst - (src + 4)) // 2) & 0xFFF)


def program():
    a = at(4)
    after_leaf = [PUSH_PR, bsr(a + 2, at(1)), NOP, bsr(a + 6, at(0)), SET_R5, POP_PR, RTS, NOP]
    a = at(5)
    long_tail = [PUSH_PR, bsr(a + 2, at(1)), NOP] + [NOP] * 14 + [POP_PR, bra(a + 36, at(0)), NOP]
    a = at(6)
    float_slot = [PUSH_PR, bsr(a + 2, at(2)), 0xF59D, POP_PR, RTS, NOP]                       # fldi1 fr5 in the slot
    a = at(7)
    after_user = [PUSH_PR, bsr(a + 2, at(3)), NOP, bsr(a + 6, at(0)), SET_R5, POP_PR, RTS, NOP]
    return [('target', at(0), [0x6043, 0x305C, RTS, NOP]),                      # mov r4,r0 / add r5,r0
            ('leaf', at(1), [0x0002, RTS, NOP]),                                # stc sr,r0: writes none of r4-r7
            ('ftarget', at(2), [0xF04C, 0xF050, RTS, NOP]),                     # fmov fr4,fr0 / fadd fr5,fr0
            ('user', at(3), [0xE400, RTS, NOP]),                                # mov #0,r4: uses r4 up
            ('after_leaf', at(4), after_leaf), ('long_tail', at(5), long_tail), ('float_slot', at(6), float_slot),
            ('after_user', at(7), after_user)]


SCRIPT = """import sys
sys.path.insert(0, 'tools')
import toolpath, gen_core
for n in sys.argv[1:]:
    r = gen_core.entry_reads(n)
    print(n, gen_core.callee_arity(n), None if r is None else sorted(r))
"""


class TestHandOn(unittest.TestCase):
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

    def test_register_handed_on_after_a_leaf_that_keeps_it(self):
        self.check('after_leaf', "(1, 0) ['r4']")

    def test_register_handed_on_by_a_tail_branch_after_the_leaf(self):
        self.check('long_tail', "(2, 0) ['r4', 'r5']")

    def test_float_set_in_the_delay_slot_is_not_an_argument(self):
        self.check('float_slot', "(0, 1) ['fr4']")

    def test_a_call_that_uses_the_register_up_hands_nothing_on(self):
        self.check('after_user', '(0, 0) []')


if __name__ == '__main__':
    unittest.main()
