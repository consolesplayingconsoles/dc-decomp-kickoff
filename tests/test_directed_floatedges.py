#!/usr/bin/env python3
"""The values a directed case gives a float compare (scripts/tools/5-generated/gen_equiv/directed.py flip_values). No game data,
no compiler. Stdlib only.

A compare was flipped with the other operand and round numbers around it (one more, one less). A window narrower than that, or a
constant too large for one more to change it, was never entered. The floats directly above and below the other operand are tried
too, after the round ones, so what a function already gets stays.
"""
import os
import struct
import sys
import unittest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL, "scripts", "tools"))
import toolpath  # noqa: E402,F401
import directed  # noqa: E402


def bits(f):
    return struct.unpack("<I", struct.pack("<f", f))[0]


class FloatEdges(unittest.TestCase):
    def test_first_operand_gets_the_float_above(self):
        self.assertIn(0x3F800001, [bits(v) for v in directed.flip_values("fgt", "a", 0.0, 1.0)])

    def test_second_operand_gets_the_float_below(self):
        self.assertIn(0x3F7FFFFF, [bits(v) for v in directed.flip_values("fgt", "b", 1.0, 5.0)])

    def test_equality_is_left_by_one_step_on_either_side(self):
        got = [bits(v) for v in directed.flip_values("feq", "a", 1.0, 1.0)]
        self.assertTrue({0x3F7FFFFF, 0x3F800001} <= set(got), got)

    def test_a_large_constant_is_passed(self):
        """one more than 1e9 is the same float: only the next float is above it"""
        self.assertIn(0x4E6E6B29, [bits(v) for v in directed.flip_values("fgt", "a", 0.0, 1e9)])

    def test_negative_constant(self):
        self.assertIn(0xBFFFFFFF, [bits(v) for v in directed.flip_values("fgt", "a", -3.0, -2.0)])

    def test_around_zero_the_steps_are_normal_numbers(self):
        self.assertIn(0x00800000, [bits(v) for v in directed.flip_values("fgt", "a", -1.0, 0.0)])

    def test_the_round_values_come_first(self):
        self.assertEqual(directed.flip_values("fgt", "a", 0.0, 5.0)[:2], [6.0, 100.0])

    def test_an_infinite_operand_has_no_step(self):
        for v in directed.flip_values("fgt", "b", 1.0, float("inf")) + directed.flip_values("fgt", "a", 0.0, 3.4028234663852886e+38):
            self.assertNotEqual(bits(v) & 0x7F800000, 0x7F800000)

    def test_two_floats_one_step_apart_are_two_values_tried(self):
        self.assertNotEqual(directed.tried_value(directed.fl(0x3F800001), True), directed.tried_value(1.0, True))


if __name__ == "__main__":
    unittest.main()
