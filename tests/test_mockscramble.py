#!/usr/bin/env python3
"""After a mocked call r4-r7 and fr4-fr11 hold nothing a function can pass on (scripts/tools/sim/sh4sim.py, equiv.py same).
No game data, no compiler. Stdlib only.

A real callee may change its argument registers. The mock returns at once and leaves them as they were, so a function that loads the
same value into r4 for two calls in a row and a C that loads it once ran the same: the second call's r4 still held the first call's
value on both sides, read as a leftover the function had not set, and was not compared. A C that drops an argument was Equivalent.
Each call record now says which argument registers the function assigned since the call before ('wr', 'fwr'), whatever value they
hold: a register the original assigns again is an argument and is compared, and a side that did not assign it shows UNSET there.

No register value is changed: hand-written code that reads through r4 after a call it mocks sees what it saw (tests/test_fill). The
rules that were there stay: a register the original itself left alone is a leftover and is not compared (the C passes 0 for it,
tests/test_leftoverargs), and a register the case's answer names keeps the answer's value.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000
CALLEE = BASE + 0x100

PUSH_PR, POP_PR, RTS, NOP = 0x4F22, 0x4F26, 0x000B, 0x0009
MOV5_R4, MOV0_R5, MOV_R5_R0, FLDI1_FR4 = 0xE405, 0xE500, 0x6053, 0xF49D
CALL = 'call'


def code(words):
    """The bytes of a function at BASE: CALL is a `bsr` to CALLEE (outside the function, so a call out)."""
    out = []
    for i, w in enumerate(words):
        if w == CALL:
            w = 0xB000 | ((CALLEE - (BASE + 2 * i + 4)) // 2 & 0xFFF)
        out.append(struct.pack('<H', w))
    return b''.join(out)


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

    def run_code(self, words, calls=None, regs=None):
        import sh4sim
        return sh4sim.run({'regs': regs or {}, 'calls': calls if calls is not None else [{}, {}]}, code=(BASE, code(words)))

    def same(self, a, b, arity):
        import equiv
        return equiv.same(a, b, ['r0'], {}, {CALLEE: arity})


TWICE = [PUSH_PR, MOV5_R4, CALL, NOP, MOV5_R4, CALL, NOP, POP_PR, RTS, NOP]       # callee(5); callee(5);
ONCE = [PUSH_PR, MOV5_R4, CALL, NOP, NOP, CALL, NOP, POP_PR, RTS, NOP]            # callee(5); callee(<what the first call left>);
FTWICE = [PUSH_PR, FLDI1_FR4, CALL, NOP, FLDI1_FR4, CALL, NOP, POP_PR, RTS, NOP]  # callee(1.0f); callee(1.0f);
FONCE = [PUSH_PR, FLDI1_FR4, CALL, NOP, NOP, CALL, NOP, POP_PR, RTS, NOP]


class TestScramble(Base):
    def test_register_loaded_again_with_the_same_value_is_set_for_the_call(self):
        calls = self.run_code(TWICE)['calls']
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1]['r4-r7'][0], '00000005')
        self.assertTrue(calls[1]['later'], 'the second call comes after a mocked one')
        self.assertTrue(calls[1]['wr'][0], 'the function loaded r4 again for the second call: an argument, not a leftover')

    def test_register_not_loaded_again_is_not_set_for_the_call(self):
        calls = self.run_code(ONCE)['calls']
        self.assertFalse(calls[1]['wr'][0], 'the function did not assign r4 after the first call')
        self.assertFalse(calls[0]['later'], 'and the first call has none before it: what it holds is the function\'s own')

    def test_c_that_drops_an_argument_fails(self):
        ok, why = self.same(self.run_code(TWICE), self.run_code(ONCE), (1, 0))
        self.assertFalse(ok, 'the original passes 5 to both calls, the C only to the first: not equivalent')
        self.assertIn('calls', why)

    def test_same_code_passes(self):
        ok, why = self.same(self.run_code(TWICE), self.run_code(TWICE), (1, 0))
        self.assertTrue(ok, why)

    def test_float_register_loaded_again_is_set_for_the_call(self):
        calls = self.run_code(FTWICE)['calls']
        self.assertTrue(calls[1]['fwr'][0], 'the function loaded fr4 again for the second call')
        self.assertFalse(self.run_code(FONCE)['calls'][1]['fwr'][0])

    def test_c_that_drops_a_float_argument_fails(self):
        ok, why = self.same(self.run_code(FTWICE), self.run_code(FONCE), (0, 1))
        self.assertFalse(ok, 'the original passes 1.0f to both calls, the C only to the first')

    def test_difference_names_the_register_the_c_did_not_set(self):
        ok, why = self.same(self.run_code(TWICE), self.run_code(ONCE), (1, 0))
        self.assertIn('UNSET', why, 'the report shows the argument the C left unset, not the leftover value that happens to match')

    def test_no_register_value_is_changed_by_a_mocked_call(self):
        regs = {'r4': '00000011', 'r5': '00000012', 'r6': '00000013', 'r7': '00000014', 'fr4': 1.0, 'fr11': 8.0}
        first, second = self.run_code([PUSH_PR, CALL, NOP, CALL, NOP, POP_PR, RTS, NOP], regs=regs)['calls']
        self.assertEqual(second['r4-r7'], first['r4-r7'], 'code that reads an argument register after a mocked call sees what it saw')
        self.assertEqual(second['fr4-fr11'], first['fr4-fr11'])

    def test_first_call_passing_on_its_own_arguments_is_not_a_drop(self):
        # the original copies r4 away and back before its first call, the C passes its r4 straight on: no call before it, the same.
        # The copy goes through r1, which a function need not keep: through r8 unsaved, the original itself broke the calling
        # convention and the check of the registers handed back (equiv.same, kept_changed) rightly told the two apart
        orig = self.run_code([PUSH_PR, 0x6143, 0x6413, CALL, NOP, POP_PR, RTS, NOP], calls=[{}], regs={'r4': '00000021'})      # mov r4,r1 / mov r1,r4
        mine = self.run_code([PUSH_PR, NOP, NOP, CALL, NOP, POP_PR, RTS, NOP], calls=[{}], regs={'r4': '00000021'})
        ok, why = self.same(orig, mine, (1, 0))
        self.assertTrue(ok, why)


class TestRulesKept(Base):
    def test_helper_run_for_real_between_load_and_call_keeps_the_flag(self):
        # callee(); r4 = 5; <a runtime helper that runs for real>; callee(): r4 was still assigned since the mocked call
        import sh4sim
        helper = BASE + 14 * 2                                        # inside the loaded bytes, past the function: rts / nop
        words = [PUSH_PR, CALL, NOP, MOV5_R4, 0xB000 | ((helper - (BASE + 4 * 2 + 4)) // 2), NOP, CALL, NOP, POP_PR, RTS, NOP,
                 NOP, NOP, NOP, RTS, NOP]
        r = sh4sim.run({'regs': {}, 'calls': [{}, {}]}, code=(BASE, code(words)), end=BASE + 22,
                       deep=lambda t: t & 0x1FFFFFFF == helper & 0x1FFFFFFF)
        self.assertIsNone(r['error'])
        self.assertEqual(len(r['calls']), 2, 'the helper runs, it is not a call out')
        self.assertTrue(r['calls'][1]['wr'][0], 'a helper keeps r4-r7: what the function loaded before it is still set for the call')

    def test_vector_write_marks_only_its_own_registers(self):
        import sh4sim
        regs = sh4sim._Regs([0] * 16)
        regs[8:12] = [1, 2, 3, 4]
        self.assertEqual(regs.written, 0x0F00, 'fr8-fr11 were assigned, not fr4-fr7')

    def test_leftover_the_original_did_not_set_is_not_compared(self):
        # the original calls with whatever r5 holds; the C passes 0 for it (the generator's leftover): still the same
        orig = self.run_code([PUSH_PR, MOV5_R4, CALL, NOP, MOV5_R4, CALL, NOP, POP_PR, RTS, NOP])
        mine = self.run_code([PUSH_PR, MOV5_R4, CALL, NOP, MOV5_R4, MOV0_R5, CALL, NOP, POP_PR, RTS, NOP])
        ok, why = self.same(orig, mine, (2, 0))
        self.assertTrue(ok, 'r5 was never set by the original: a leftover, whatever each side holds there (%s)' % why)

    def test_register_the_answer_names_keeps_the_answer(self):
        # a hand-written callee that answers in r5: the case says so, and the function reads it after the call
        r = self.run_code([PUSH_PR, CALL, NOP, MOV_R5_R0, POP_PR, RTS, NOP], calls=[{'r5': '00000007'}])
        self.assertEqual(r['out']['r0'], '00000007', 'the answer the case gives for r5 is what the function reads')

    def test_result_registers_are_not_scrambled(self):
        r = self.run_code([PUSH_PR, CALL, NOP, POP_PR, RTS, NOP], calls=[{'r0': '00000009'}])
        self.assertEqual(r['out']['r0'], '00000009')


if __name__ == '__main__':
    unittest.main()
