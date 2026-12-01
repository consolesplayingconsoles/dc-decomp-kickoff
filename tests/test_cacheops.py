#!/usr/bin/env python3
"""Cache-line operations are part of what a function does (scripts/tools/sim/sh4sim.py records ocbi, ocbp and ocbwb; equiv.py same
compares them). No game data, no compiler: synthetic machine code. Stdlib only.

They ran as no-ops, so a C that left out an invalidate, a purge or a write back did exactly what the original did and passed. The
operation and its 32-byte line are compared, in order among themselves.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000
RTS, NOP, ADD4_R4, ADD32_R4 = 0x000B, 0x0009, 0x7404, 0x7420
OCBI, OCBP, OCBWB = 0x0493, 0x04A3, 0x04B3          # @r4
MOV_R15_R4, ADD_M64_R4 = 0x64F3, 0x74C0


class Base(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        sys.path[:0] = [os.path.join(TOOLS, 'sim'), os.path.join(TOOLS, 'common'), TOOLS]

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def run_code(self, *words, **case):
        import sh4sim
        code = b''.join(struct.pack('<H', w) for w in words)
        return sh4sim.run(dict({'regs': {'r4': '0C200000'}, 'calls': []}, **case), code=(BASE, code))

    def same(self, a, b):
        import equiv
        return equiv.same(a, b, ['r0'], {})


class TestCacheOps(Base):
    def test_c_that_leaves_one_out_fails(self):
        for op in (OCBI, OCBP, OCBWB):
            ok, why = self.same(self.run_code(op, RTS, NOP), self.run_code(RTS, NOP))
            self.assertFalse(ok, 'the original does %04X and the C does nothing' % op)
            self.assertIn('cache', why)

    def test_another_operation_fails(self):
        ok, why = self.same(self.run_code(OCBI, RTS, NOP), self.run_code(OCBWB, RTS, NOP))
        self.assertFalse(ok, 'an invalidate is not a write back')

    def test_another_line_fails(self):
        ok, why = self.same(self.run_code(OCBI, RTS, NOP), self.run_code(ADD32_R4, OCBI, RTS, NOP))
        self.assertFalse(ok, 'the next line, not the original\'s')

    def test_another_address_in_the_same_line_passes(self):
        ok, why = self.same(self.run_code(OCBI, RTS, NOP), self.run_code(ADD4_R4, OCBI, RTS, NOP))
        self.assertTrue(ok, why)

    def test_a_line_of_the_stack_is_the_stack(self):
        a = self.run_code(MOV_R15_R4, ADD_M64_R4, OCBI, RTS, NOP)
        b = self.run_code(MOV_R15_R4, ADD_M64_R4, ADD_M64_R4, OCBI, RTS, NOP)      # a deeper frame
        ok, why = self.same(a, b)
        self.assertTrue(ok, why)

    def test_endless_runs_are_cut_to_the_shorter(self):
        import equiv
        a = self.run_code(OCBI, ADD32_R4, 0xAFFC, NOP, steps=40)          # for (;;) over the lines
        b = self.run_code(OCBI, ADD32_R4, NOP, 0xAFFB, NOP, steps=40)     # the same, a slower pass
        self.assertGreater(len(a['cache']), len(b['cache']))
        ok, why = self.same(*equiv.cut_endless(a, b))
        self.assertTrue(ok, why)


if __name__ == '__main__':
    unittest.main()
