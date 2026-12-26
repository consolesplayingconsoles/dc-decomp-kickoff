#!/usr/bin/env python3
"""A pointer to a string literal of the C is compared by its text (scripts/tools/sim/equiv.py same). No game data, no compiler.
Stdlib only.

The compiled C keeps its string literals at its scratch address, under no name, so the address it passes to a callee or stores
is never the game\x27s: correct C that hands an error message on was rejected. The two pointers agree when the text at each, up to
its end, is the same, and that text is a string the C file writes. Anything else keeps its address: a table is not text.
"""
import os
import sys
import tempfile
import unittest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(SKILL, "scripts", "tools")

BASE = 0x0C010000
EXE = b"\x09\x00" * 8 + b"bad id\n\0\0" + b"bad\0" + b"A\0\0\0" + b"\x83\x65\0\0" + b"\0" * 8
BAD_ID, BAD, TABLE, SJIS = BASE + 16, BASE + 25, BASE + 29, BASE + 33
AT = 0x0E100000                                           # where the compiled C is linked
CODE = b"\x09\x00" * 4 + b"bad id\n\0" + b"no\0\0" + b"A\0\0\0" + b"\x83\x65\0\0"
C_BAD_ID, C_NO, C_TABLE, C_SJIS = AT + 8, AT + 16, AT + 20, AT + 24
SOURCE = "int t[] = {65};\nvoid f(void)\n{\n    g(\"bad \" \"id\\n\"); /* \"A\" */ // \"A\"\n    g(\"no\"); g(\"\\203\\x65\"); h(\x27\"\x27);\n}\n"
CALLEE = 0x0C020000


def call(r4="00000000", stackw=None):
    c = {"to": "%08X" % CALLEE, "kind": "call", "at": "0C010000", "r4-r7": [r4, "00000000", "00000000", "00000000"],
         "fr4-fr11": ["00000000"] * 8, "chg": [True, False, False, False], "fchg": [False] * 8}
    if stackw:
        c.update({"stackw": stackw, "stackchg": [True] * len(stackw), "stackpush": [True] * len(stackw)})
    return c


def run(calls=(), writes=(), devices=()):
    return {"error": None, "out": {"r0": "00000000", "fr0": "00000000"}, "calls": list(calls), "writes": [list(w) for w in writes],
            "devices": [list(d) for d in devices], "cache": [], "sr": None}


class TestLiterals(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self.restore_modules, modules)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        sys.modules.pop("equiv", None)
        import equiv
        self.equiv = equiv
        equiv.FMT_EXE[:] = [EXE, BASE]
        equiv.C_IMAGE[:] = [CODE, AT, equiv.string_literals(SOURCE)]

    @staticmethod
    def restore_modules(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]

    def same(self, a, b, arity=((1, 0),)):
        return self.equiv.same(a, b, ["r0", "fr0"], {}, {CALLEE: arity[0]})

    def argument(self, orig, mine):
        return self.same(run([call("%08X" % orig)]), run([call("%08X" % mine)]))

    def test_the_strings_of_a_file(self):
        self.assertEqual(self.equiv.string_literals(SOURCE), {b"bad id\n", b"no", b"\x83e"})

    def test_argument(self):
        good, why = self.argument(BAD_ID, C_BAD_ID)
        self.assertTrue(good, why)

    def test_argument_of_a_game_linked_at_the_mirror(self):
        good, why = self.argument(BAD_ID | 0x80000000, C_BAD_ID)
        self.assertTrue(good, why)

    def test_pointer_into_a_literal(self):
        good, why = self.argument(BAD_ID + 4, C_BAD_ID + 4)
        self.assertTrue(good, why)

    def test_two_byte_characters(self):
        good, why = self.argument(SJIS, C_SJIS)
        self.assertTrue(good, why)

    def test_argument_on_the_stack(self):
        good, why = self.same(run([call("00000001", ["%08X" % BAD_ID])]), run([call("00000001", ["%08X" % C_BAD_ID])]))
        self.assertTrue(good, why)

    def test_stored_value(self):
        good, why = self.same(run(writes=[("0C800000", 4, "%08X" % BAD_ID)]), run(writes=[("0C800000", 4, "%08X" % C_BAD_ID)]))
        self.assertTrue(good, why)

    def test_value_sent_to_a_device(self):
        good, why = self.same(run(devices=[("w", "005F8000", 4, "%08X" % BAD_ID)]), run(devices=[("w", "005F8000", 4, "%08X" % C_BAD_ID)]))
        self.assertTrue(good, why)

    def test_another_text_differs(self):
        self.assertFalse(self.argument(BAD_ID, C_NO)[0])

    def test_a_text_that_only_starts_the_same_differs(self):
        self.assertFalse(self.argument(BAD, C_BAD_ID)[0])

    def test_a_table_is_not_text(self):
        """its first bytes read as "A", which the file writes only in comments: the rest of the table is not compared"""
        self.assertFalse(self.argument(TABLE, C_TABLE)[0])

    def test_no_text_in_the_game_at_that_address(self):
        self.assertFalse(self.argument(0x0C900000, C_BAD_ID)[0])
        self.assertFalse(self.argument(0x00000000, C_BAD_ID)[0])

    def test_literal_inside_a_buffer_of_the_frame(self):
        a, b = call("0DFFFE00"), call("0DFFFD00")
        a["bufs"], b["bufs"] = {"r4": [1, BAD_ID]}, {"r4": [1, C_BAD_ID]}
        good, why = self.same(run([a]), run([b]))
        self.assertTrue(good, why)
        b["bufs"] = {"r4": [1, C_NO]}
        self.assertFalse(self.same(run([a]), run([b]))[0])


if __name__ == "__main__":
    unittest.main()
