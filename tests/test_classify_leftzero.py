#!/usr/bin/env python3
"""A caller that clears a register after a call does not read it (scripts/tools/5-generated/classify.py, left_for_caller).
`xor r1,r1`, `sub r1,r1` and `subc r1,r1` name the register as a source and the result does not depend on it: the compiler
clears a register with them, the last one in a signed division. The function called before is still written as C.

    cleared    each of the three after the call: the callee is not listed
    used       the same instructions with another source do read the register the call left: listed

No game data. Stdlib only.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated'))
import classify  # noqa: E402

BASE = 0x8C010000
CALLEE = BASE + 0x10
FUNCS = [(BASE, 14, 'caller'), (CALLEE, 4, 'callee')]


def left(after):
    """what is listed when the caller calls the callee and then runs `after`"""
    words = [0x4F22,                    # sts.l pr,@-r15
             0xB005,                    # bsr callee
             0x0009, after,
             0x4F26,                    # lds.l @r15+,pr
             0x000B, 0x0009, 0x0009,    # rts; nop
             0x000B, 0x7104]            # the callee: rts; add #4,r1
    return classify.left_for_caller(struct.pack('<%dH' % len(words), *words) + b'\x09\x00' * 16, BASE, FUNCS)


class LeftZero(unittest.TestCase):
    def test_xor_of_a_register_with_itself_reads_nothing(self):
        self.assertEqual(left(0x211A), {}, 'xor r1,r1')

    def test_sub_of_a_register_from_itself_reads_nothing(self):
        self.assertEqual(left(0x3118), {}, 'sub r1,r1')

    def test_subc_of_a_register_from_itself_reads_nothing(self):
        self.assertEqual(left(0x311A), {}, 'subc r1,r1')

    def test_another_source_is_read(self):
        for name, word in (('xor r1,r8', 0x281A), ('sub r1,r8', 0x3818), ('subc r1,r8', 0x381A)):
            with self.subTest(name):
                self.assertIn(CALLEE, left(word), '%s reads the r1 the call left' % name)


if __name__ == '__main__':
    unittest.main()
