#!/usr/bin/env python3
"""The same under STACKFUZZ: a register the function loads for a call is its own value there as well
(scripts/tools/sim/equiv.py passed_on, own_value_of). No game data, no compiler. Stdlib only.

STACKFUZZ leaves out the checks that set aside what depends on the caller's stack, which is what it looks for. Whether a
register is handed on has nothing to do with the stack words, and the fuzzed verdict is used (stackwiden.py keeps a rewrite only
when the fuzzed run and the plain one both pass): a function that loads 0 for a call failed there, with nothing wrong in its C.

    loads the value the register came in with      passes
    hands the register on through another one      fails, as in the plain run
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_equiv_passedon as base
import test_equiv_passedon_own as own


class TestPassedOnOwnFuzz(unittest.TestCase):
    check = base.TestPassedOn.check

    def setUp(self):
        p = mock.patch.dict(os.environ, {'STACKFUZZ': '1'})
        p.start()
        self.addCleanup(p.stop)

    def test_a_register_loaded_with_the_value_it_came_in_with(self):
        verdict, out = self.check([base.PR, own.MOV0_R4, base.CALL, base.NOP, base.POP, base.RTS, base.NOP],
                                  base.compiled(own.MOV0_R4), own.ZERO_C, base.READS_R4)
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_a_register_handed_on_through_another_register(self):
        verdict, out = self.check([base.PR, own.MOV_R4_R1, own.MOV_R1_R4, base.CALL, base.NOP, base.POP, base.RTS, base.NOP],
                                  base.compiled(own.MOV_R4_R1, own.MOV_R1_R4), base.VOID_C, base.READS_R4)
        self.assertEqual(verdict, 'DIFFERS', out)


if __name__ == '__main__':
    unittest.main()
