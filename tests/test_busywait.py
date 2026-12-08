#!/usr/bin/env python3
"""A fixed busy-wait the check cannot run has no C form (scripts/tools/5-generated/classify.py busy_wait, no_c_form). No game data,
no compiler. Stdlib only.

A stack word counted down from 1,000,000 (`mov.l @(k,r15),r1 / add #-1,r1 / mov.l r1,@(k,r15) / add #1,r1 / tst r1,r1 / bf`) is
some 6,000,000 simulated instructions, past the simulator's step limit, and nothing to compare. The original code is kept. A short countdown, or one kept in a register, is
ordinary C.
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000


def words(ws):
    return b''.join(struct.pack('<H', w) for w in ws)


def stack_delay(count, at_sp=True):
    """mov.l count,r3 / add #-8,r15 / store / loop: load, add #-1, store, add #1, tst, bf / rts / add #8,r15; the count at 0x18."""
    st, ld, sv = (0x2F32, 0x61F2, 0x2F12) if at_sp else (0x1F31, 0x51F1, 0x1F11)
    code = words([0xD305, 0x7FF8, st, ld, 0x71FF, sv, 0x7101, 0x2118, 0x8BF9, 0x000B, 0x7F08, 0x0009])
    return code + struct.pack('<I', count)


def computed_delay(address):
    """mov.l address,r3 / sub r4,r3 / add #-8,r15 / store / the same loop; the address at 0x1C: the count is computed, not loaded."""
    code = words([0xD306, 0x3348, 0x7FF8, 0x2F32, 0x61F2, 0x71FF, 0x2F12, 0x7101, 0x2118, 0x8BF9, 0x000B, 0x7F08, 0x0009, 0x0009])
    return code + struct.pack('<I', address)


def register_delay(count):
    """mov.l count,r1 / loop: dt r1 / bf / rts / nop; the count at 0x0C."""
    return words([0xD102, 0x4110, 0x8BFD, 0x000B, 0x0009, 0x0009]) + struct.pack('<I', count)


class BusyWait(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(lambda: [sys.modules.pop(n) for n in list(sys.modules) if n not in modules])
        sys.path[:0] = [os.path.join(TOOLS, '5-generated'), TOOLS]
        import classify
        self.classify = classify
        self.addCleanup(os.chdir, os.getcwd())
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.chdir(tmp.name)                               # no_c_form reads functions.txt

    def named(self, code):
        open('functions.txt', 'w').write('F %08x %d f\n' % (BASE, len(code)))
        return self.classify.no_c_form(code, BASE, BASE, len(code))

    def test_long_stack_countdown_has_no_c_form(self):
        for at_sp in (True, False):
            code = stack_delay(1000000, at_sp)
            self.assertEqual(self.classify.busy_wait(code, BASE, BASE, len(code)), 1000000)
            self.assertTrue(any('busy-wait' in t for t in self.named(code)))

    def test_short_stack_countdown_is_c(self):
        code = stack_delay(100)
        self.assertIsNone(self.classify.busy_wait(code, BASE, BASE, len(code)))
        self.assertFalse(any('busy-wait' in t for t in self.named(code)))

    def test_count_computed_after_the_load_is_c(self):
        code = computed_delay(0x0C1B0000)
        self.assertIsNone(self.classify.busy_wait(code, BASE, BASE, len(code)))
        self.assertFalse(any('busy-wait' in t for t in self.named(code)))

    def test_long_register_countdown_is_not_this_rule(self):
        code = register_delay(1000000)
        self.assertIsNone(self.classify.busy_wait(code, BASE, BASE, len(code)))


if __name__ == '__main__':
    unittest.main()
