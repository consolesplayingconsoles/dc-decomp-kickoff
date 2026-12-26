#!/usr/bin/env python3
"""Shifts by a variable in the port build (scripts/tools/A-port/shifts.py). No game data, no compiler: the compiler report
the tool reads is written in the test. Stdlib only.

The SH-4 shifts by a register with one instruction whose negative count shifts right, and the game C relies on it
(`0x8000 << -n`). In C for the host a negative count has no meaning, so the build turns each such shift into a call to
port_shad (signed) or port_shld (unsigned), the functions of port/runtime/shift.h (tests/c/test_shift.c).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools", "A-port"))
import shifts  # noqa: E402

VAR = {"kind": "ImplicitCastExpr", "inner": [{"kind": "DeclRefExpr", "referencedDecl": {"kind": "ParmVarDecl"}}]}
NUMBER = {"kind": "UnaryOperator", "inner": [{"kind": "IntegerLiteral"}]}
ENUM = {"kind": "DeclRefExpr", "referencedDecl": {"kind": "EnumConstantDecl"}}


class Shifts(unittest.TestCase):
    def setUp(self):
        self.text = b""

    def span(self, part):
        """the compiler gives where the first and the last word of an expression begin, and the length of each"""
        at = self.text.index(part)
        return {"begin": {"offset": at, "tokLen": 1}, "end": {"offset": at + len(part) - 1, "tokLen": 1}}

    def shift(self, left, op, right, of="int", count=VAR, inside=(), kind=None):
        """the report of one shift: `of` is its type, `inside` the shifts in its left operand"""
        both = left + b" " + op + b" " + right
        node = {"kind": "BinaryOperator", "opcode": op.decode(), "type": {"qualType": of}, "range": self.span(both),
                "inner": [{"kind": "ParenExpr", "range": self.span(left), "inner": list(inside)},
                          dict(count, range=self.span(right))]}
        if op.endswith(b"="):
            node.update(kind="CompoundAssignOperator", type={"qualType": "unsigned char"}, computeResultType={"qualType": of})
            if kind:
                node["inner"][0]["objectKind"] = kind
        return node

    def rewritten(self, *nodes):
        return shifts.rewrite(self.text, {"kind": "TranslationUnitDecl", "inner": list(nodes)}, b"")

    def test_signed_left_shift(self):
        self.text = b"r = y << n;"
        self.assertEqual(self.rewritten(self.shift(b"y", b"<<", b"n")), b"r = port_shad(y, n);")

    def test_unsigned_left_shift(self):
        self.text = b"r = y << n;"
        self.assertEqual(self.rewritten(self.shift(b"y", b"<<", b"n", "unsigned int")), b"r = port_shld(y, n);")

    def test_a_type_name_is_looked_through(self):
        self.text = b"r = y << n;"
        node = self.shift(b"y", b"<<", b"n")
        node["type"] = {"qualType": "Uint32", "desugaredQualType": "unsigned int"}
        self.assertEqual(self.rewritten(node), b"r = port_shld(y, n);")

    def test_right_shift_is_a_shift_by_the_negated_count(self):
        self.text = b"r = y >> n;"
        self.assertEqual(self.rewritten(self.shift(b"y", b">>", b"n")), b"r = port_shad(y, -(n));")

    def test_a_fixed_count_stays(self):
        self.text = b"r = y << 3;"
        self.assertEqual(self.rewritten(self.shift(b"y", b"<<", b"3", count=NUMBER)), self.text)

    def test_an_enumeration_constant_is_a_fixed_count(self):
        self.text = b"r = y << K;"
        self.assertEqual(self.rewritten(self.shift(b"y", b"<<", b"K", count=ENUM)), self.text)

    def test_a_64_bit_shift_stays(self):
        self.text = b"r = y << n;"
        self.assertEqual(self.rewritten(self.shift(b"y", b"<<", b"n", "long long")), self.text)

    def test_a_shift_inside_another(self):
        self.text = b"r = a << b << c;"
        inner = self.shift(b"a", b"<<", b"b", "unsigned int")
        self.assertEqual(self.rewritten(self.shift(b"a << b", b"<<", b"c", "unsigned int", inside=[inner])),
                         b"r = port_shld(port_shld(a, b), c);")

    def test_shift_and_assign_reads_its_target_once(self):
        self.text = b"*p++ <<= n;"
        self.assertEqual(self.rewritten(self.shift(b"*p++", b"<<=", b"n")),
                         b"({ __typeof__(*p++) *port_to = &(*p++); *port_to = port_shad(*port_to, n); });")

    def test_shift_and_assign_to_a_bit_field(self):
        self.text = b"s.f >>= n;"
        self.assertEqual(self.rewritten(self.shift(b"s.f", b">>=", b"n", "unsigned int", kind="bitfield")),
                         b"(s.f = port_shld(s.f, -(n)));")

    def test_a_shift_the_text_does_not_show_stops_the_build(self):
        self.text = b"r = y << n;"
        node = self.shift(b"y", b"<<", b"n")
        node["inner"][1]["range"]["begin"]["offset"] = 0
        with self.assertRaises(ValueError):
            self.rewritten(node)

    def test_the_functions_are_added_only_with_a_shift(self):
        self.text = b"r = y << n;"
        node = self.shift(b"y", b"<<", b"n")
        self.assertTrue(shifts.rewrite(self.text, node, b"HELPERS\n").startswith(b"HELPERS\n"))
        self.assertEqual(shifts.rewrite(self.text, {"kind": "TranslationUnitDecl"}, b"HELPERS\n"), self.text)

    def test_the_compiler_is_asked_only_where_a_count_may_vary(self):
        for text in (b"a << 3;", b"a >> (0x10);", b"a << 2 | b;", b"x = 1;"):
            self.assertFalse(shifts.may_have(text), text)
        for text in (b"a << n;", b"a >> (3 + n);", b"a << 3 + n;", b"a <<= n;", b"a << (int)(-n);", b"a << 3 - n;"):
            self.assertTrue(shifts.may_have(text), text)


if __name__ == "__main__":
    unittest.main()
