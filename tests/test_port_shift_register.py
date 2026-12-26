#!/usr/bin/env python3
"""A shift that assigns to a variable, in the port build (scripts/tools/A-port/shifts.py). A `register` variable has no
address, nor has a member of one, so the call that replaces `x <<= n` may not take it: a plain variable, or a member of one,
is written by name. What is reached through a pointer or an expression keeps being read once, through its address. No game
data, no compiler: the compiler report the tool reads is written in the test. Stdlib only."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools", "A-port"))
import shifts  # noqa: E402

COUNT = {"kind": "DeclRefExpr", "referencedDecl": {"kind": "ParmVarDecl"}}
NAME = {"kind": "DeclRefExpr", "referencedDecl": {"kind": "VarDecl"}}


class RegisterShift(unittest.TestCase):
    def rewritten(self, left, op, node):
        text = left + b" " + op + b" n;"

        def at(start, end):
            return {"begin": {"offset": start, "tokLen": 1}, "end": {"offset": end - 1, "tokLen": 1}}
        n = text.index(b"n;")
        shift = {"kind": "CompoundAssignOperator", "opcode": op.decode(), "type": {"qualType": "int"},
                 "computeResultType": {"qualType": "int"}, "range": at(0, n + 1),
                 "inner": [dict(node, range=at(0, len(left))), dict(COUNT, range=at(n, n + 1))]}
        return shifts.rewrite(text, {"kind": "TranslationUnitDecl", "inner": [shift]}, b"")

    def test_a_variable_is_written_by_name(self):
        self.assertEqual(self.rewritten(b"x", b"<<=", NAME), b"(x = port_shad(x, n));")

    def test_a_right_shift_of_a_variable_too(self):
        self.assertEqual(self.rewritten(b"x", b">>=", NAME), b"(x = port_shad(x, -(n)));")

    def test_a_variable_in_parentheses(self):
        self.assertEqual(self.rewritten(b"(x)", b"<<=", {"kind": "ParenExpr", "inner": [NAME]}), b"((x) = port_shad((x), n));")

    def test_a_member_of_a_variable(self):
        node = {"kind": "MemberExpr", "isArrow": False, "inner": [NAME]}
        self.assertEqual(self.rewritten(b"s.a", b"<<=", node), b"(s.a = port_shad(s.a, n));")

    def test_what_a_pointer_reaches_is_read_once(self):
        node = {"kind": "MemberExpr", "isArrow": True, "inner": [NAME]}
        self.assertEqual(self.rewritten(b"p->a", b"<<=", node),
                         b"({ __typeof__(p->a) *port_to = &(p->a); *port_to = port_shad(*port_to, n); });")


if __name__ == "__main__":
    unittest.main()
