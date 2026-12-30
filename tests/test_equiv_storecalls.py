#!/usr/bin/env python3
"""A store has to be made on the same side of a call (scripts/tools/sim/equiv.py same, sh4sim.py). No game data, no compiler.
Stdlib only.

The words stored were compared once, as they stand at the end: C that sets a global after a call where the original sets it
before was Equivalent, and the real callee, which reads that global, saw the old value. What each side stored since its last
call is compared at each call.

    moved     a store moved past a call, either way, differs, and the message says at which call
    same      the same stores on the same side pass, whatever their order between two calls
    delay     a store in the delay slot of the call is made before it
    repeated  a word stored before and after a call is stored on both sides of it
    old run   a run whose calls carry no count of the stores is compared as before
"""
import os
import struct
import sys
import tempfile
import unittest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(SKILL, "scripts", "tools")

NOP, RTS = 0x0009, 0x000B
PUSH_PR, POP_PR = 0x4F22, 0x4F26                          # sts.l pr,@-r15 ; lds.l @r15+,pr
CALL, STORE, STORE_B = 0x430B, 0x2152, 0x2562             # jsr @r3 ; mov.l r5,@r1 ; mov.l r6,@r5
STORE1, STORE2 = 0x2142, 0x1141                           # mov.l r4,@r1 ; mov.l r4,@(4,r1)
START = 0x0C010000


def load_modules(case):
    saved_path = list(sys.path)
    case.addCleanup(sys.path.__setitem__, slice(None), saved_path)
    modules = dict(sys.modules)

    def restore():
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
    case.addCleanup(restore)
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    case.addCleanup(os.chdir, os.getcwd())
    os.chdir(tmp.name)
    sys.path.insert(0, TOOLS)
    import toolpath  # noqa: F401
    for name in ("equiv", "sh4sim"):
        sys.modules.pop(name, None)
    import equiv
    import sh4sim
    return equiv, sh4sim


class TestStoreCalls(unittest.TestCase):
    def setUp(self):
        self.equiv, self.sh4sim = load_modules(self)

    def run_code(self, *ops):
        """the function made of ops between its prologue and its return, r1 = a global, r3 = a callee, r4 = 7"""
        words = (PUSH_PR,) + ops + (POP_PR, RTS, NOP)
        code = struct.pack("<%dH" % len(words), *words)
        case = {"entry": "%08X" % START, "end": "%08X" % (START + len(code)),
                "regs": {"r1": "0C800000", "r3": "0C020000", "r4": "00000007"},
                "calls": [{"r1": "0C800000", "r3": "0C020000", "r4": "00000007"}] * 2}
        r = self.sh4sim.run(case, ".", code=(START, code))
        self.assertIsNone(r["error"])
        return r

    def same(self, a, b):
        return self.equiv.same(a, b, [], {}, {0x0C020000: (0, 0)})

    def test_store_moved_after_the_call(self):
        good, why = self.same(self.run_code(STORE1, CALL, NOP), self.run_code(CALL, NOP, STORE1))
        self.assertFalse(good, "the callee reads the global before the C sets it")
        self.assertIn("call 1", why)
        self.assertIn("0C800000", why)

    def test_store_moved_before_the_call(self):
        self.assertFalse(self.same(self.run_code(CALL, NOP, STORE1), self.run_code(STORE1, CALL, NOP))[0])

    def test_store_moved_past_the_second_call(self):
        good, why = self.same(self.run_code(CALL, NOP, STORE1, CALL, NOP), self.run_code(CALL, NOP, CALL, NOP, STORE1))
        self.assertFalse(good)
        self.assertIn("call 2", why)

    def test_order_between_two_calls_is_free(self):
        good, why = self.same(self.run_code(STORE1, STORE2, CALL, NOP), self.run_code(STORE2, STORE1, CALL, NOP))
        self.assertTrue(good, why)

    def test_store_in_the_delay_slot(self):
        good, why = self.same(self.run_code(STORE1, CALL, NOP), self.run_code(CALL, STORE1))
        self.assertTrue(good, "a delay slot runs before the callee: %s" % why)

    def test_word_stored_on_both_sides_of_a_call(self):
        both = self.run_code(STORE1, CALL, NOP, STORE1)
        self.assertTrue(self.same(both, self.run_code(STORE1, CALL, NOP, STORE1))[0])
        self.assertFalse(self.same(both, self.run_code(STORE1, CALL, NOP))[0], "the callee may have changed the word in between")

    def test_masked_bytes_are_left_out_at_a_call_too(self):
        a, b = self.run_code(STORE1, CALL, NOP), self.run_code(STORE1, CALL, NOP)
        b["writes"][0][2] = "00000008"
        mask = {"bytes": {"0C800000"}, "calls": {}, "out": set()}
        good, why = self.same(self.equiv.apply_mask(a, mask), self.equiv.apply_mask(b, mask))
        self.assertTrue(good, why)

    def test_a_run_without_the_counts(self):
        a, b = self.run_code(STORE1, CALL, NOP), self.run_code(CALL, NOP, STORE1)
        for c in a["calls"] + b["calls"]:
            c.pop("stores", None)
        self.assertTrue(self.same(a, b)[0])


if __name__ == "__main__":
    unittest.main()
