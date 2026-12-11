#!/usr/bin/env python3
"""A register the function loads for a call is its own value even when it equals what the register held on entry
(scripts/tools/sim/equiv.py passed_on). No game data, no compiler: synthetic machine code stands for both the original and the
compiled C. Stdlib only.

A case gives no value to a register the function does not take, so it starts at 0. A function that loads 0 into it for a call
looked, by the value alone, like one that hands its caller's register on, and failed. The original is run again with another
value in the register on entry: a value at the call that does not follow it is the function's own.

    loads the value the register came in with      passes: the function set it
    hands the register on through another one      fails, as before: the value at the call follows the entry value
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_equiv_passedon as base

MOV0_R4, MOV_R4_R1, MOV_R1_R4 = 0xE400, 0x6143, 0x6413
ZERO_C = b'int callee(int a4);\nvoid caller(void)\n{\n    callee(0);\n}\n'


class TestPassedOnOwn(base.TestPassedOn):
    def test_a_register_loaded_with_the_value_it_came_in_with(self):
        verdict, out = self.check([base.PR, MOV0_R4, base.CALL, base.NOP, base.POP, base.RTS, base.NOP], base.compiled(MOV0_R4),
                                  ZERO_C, base.READS_R4)
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_a_register_handed_on_through_another_register(self):
        verdict, out = self.check([base.PR, MOV_R4_R1, MOV_R1_R4, base.CALL, base.NOP, base.POP, base.RTS, base.NOP],
                                  base.compiled(MOV_R4_R1, MOV_R1_R4), base.VOID_C, base.READS_R4)
        self.assertEqual(verdict, 'DIFFERS', out)


if __name__ == '__main__':
    unittest.main()
