#!/usr/bin/env python3
"""The host port copies the stack words a function reads from its caller into the function's own frame, `stk`
(sh4abi.py, frame_text).
The copies are statements that use `stk`, so they belong after its declaration, whichever way it is written.
No game data, no compiler."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools", "A-port"))
import sh4abi  # noqa: E402

BODY = "int reads(int a4)\n{\n    int t0;\n    %s\n    int t1;\n\n    t0 = *(int *)((int)stk + 16);\n    return t0;\n}\n"
COPY = "*(int *)((int)stk + 16) = __s0;"


class CopiesAfterTheDeclarations(unittest.TestCase):
    def setUp(self):
        for name, value in (("_DEFS", {"reads": ("a.c", "int", ["int"])}), ("_FRAMES", {"reads": (12, 12, [0])})):
            self.addCleanup(setattr, sh4abi, name, getattr(sh4abi, name))
            setattr(sh4abi, name, value)

    def lines(self, declaration):
        out = sh4abi.frame_text("\n" + BODY % declaration, "a.c")
        self.assertIsNotNone(out, "a function that reads a stack word of its caller was left as it is")
        return [line.strip() for line in out.split("\n")]

    def check_order(self, declaration):
        lines = self.lines(declaration)
        copy = next(i for i, line in enumerate(lines) if line.startswith(COPY))
        frame = next(i for i, line in enumerate(lines) if line.startswith("int stk["))
        self.assertLess(frame, copy, "the copy uses stk before its declaration")
        self.assertLess(lines.index("int t1;"), copy, "the copy goes after the last declaration")
        first = next(i for i, line in enumerate(lines) if line.startswith("t0 ="))
        self.assertLess(copy, first, "the copy goes before the first statement")

    def test_a_frame_declared_plain(self):
        self.check_order("int stk[3];")

    def test_a_frame_declared_with_zeros(self):
        self.check_order("int stk[3] = {0};")

    def test_the_zeros_stay(self):
        self.assertTrue(any(line.startswith("int stk[") and line.endswith("= {0};") for line in self.lines("int stk[3] = {0};")))


if __name__ == "__main__":
    unittest.main()
