#!/usr/bin/env python3
"""Entry discovery and the size checks read jump tables (scripts/tools/common/boundaries.py reach and discover,
scripts/tools/1-2-baseline/checksizes.py), through the one reader (scripts/tools/sim/shdis.py switch_at). No game data, no compiler.
Stdlib only.

Both walked a function with a walker of their own that stopped at a `braf` or a `jmp @rN`: the arms of a jump table were code they
never looked at. A routine whose address is loaded only inside an arm was never a candidate, a branch out of an arm past the listed
end was never reported, and an entry with a table was left out of the search for functions hidden behind it.

    reach       the arms of a table of offsets and of a table of addresses are reached, and the walk no longer says 'table' for
                them; a jump through a register nothing explains still does; a jump to the function's own label ORed with the
                uncached-mirror bits goes on inside the function
    discover    an address a pool word holds, loaded only inside an arm and handed on, is a candidate (--values)
    sizes       a branch in an arm that lands past the listed end is reported with the size that covers it; an entry with a table
                is searched for a function hidden after its code, and its table's words are not taken for one
"""
import contextlib
import io
import os
import shutil
import struct
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')
BASE = 0x8C010000
C0 = 0x0C010000                       # the same address in the mirror boundaries.py works in
NOP, RTS, PUSH_PR, POP_PR = 0x0009, 0x000B, 0x4F22, 0x4F26
SWITCH = {0x00: 0xC701, 0x02: 0x001D, 0x04: 0x0023, 0x06: NOP}      # mova 0x08,r0 / mov.w @(r0,r1),r0 / braf r0 / nop


def switch(rest):
    """The table jump's four instructions and the words after them."""
    out = dict(SWITCH)
    out.update(rest)
    return out


def image(size, words=None, longs=None, fill=0xFFFF):
    b = bytearray(struct.pack('<H', fill) * (size // 2))
    for off, v in (words or {}).items():
        struct.pack_into('<H', b, off, v)
    for off, v in (longs or {}).items():
        struct.pack_into('<I', b, off, v)
    return bytes(b)


class Repo(unittest.TestCase):
    """A temp folder as the repo (the tools read its files when imported), the tools imported afresh, everything put back after."""

    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore_modules, modules)
        for name in [n for n, m in sys.modules.items() if (getattr(m, '__file__', None) or '').startswith(SCRIPTS)]:
            del sys.modules[name]
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        sys.path[:0] = [os.path.join(TOOLS, '1-2-baseline'), os.path.join(TOOLS, '5-generated'), os.path.join(TOOLS, 'sim'),
                        os.path.join(TOOLS, 'common'), TOOLS]

    @staticmethod
    def _restore_modules(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def repo(self, exe, functions):
        open('1ST_READ.BIN', 'wb').write(exe)
        open('BASE', 'w').write('%08X\n' % BASE)
        open('functions.txt', 'w').write(''.join('F %08x %d %s\n' % (BASE + a, s, n) for a, s, n in functions))

    def output(self, fn, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fn(*args)
        return out.getvalue()


class TestReach(Repo):
    def walk(self, exe, size=None):
        self.repo(exe, [(0, size or len(exe), 'f')])
        import boundaries
        end, seen, flags = boundaries.reach(C0, stop_at=C0 + (size or len(exe)))
        return {a - C0 for a in seen}, flags

    def test_arms_of_an_offset_table_are_reached(self):
        w = switch({0x08: 0x0C - 0x08, 0x0A: 0x10 - 0x08, 0x0C: RTS, 0x0E: 0xE001, 0x10: RTS, 0x12: 0xE002})
        seen, flags = self.walk(image(0x14, w))
        self.assertEqual(seen, set(range(0x00, 0x08, 2)) | set(range(0x0C, 0x14, 2)), 'the code and both arms; not the table')
        self.assertNotIn('table', flags, 'the table was read: the extent is known')

    def test_arms_of_an_address_table_are_reached(self):
        # mova 0x08,r0 / mov.l @(r0,r1),r3 / jmp @r3 / nop / two addresses / two arms
        w = {0x00: 0xC701, 0x02: 0x031E, 0x04: 0x432B, 0x06: NOP, 0x10: RTS, 0x12: 0xE001, 0x14: RTS, 0x16: 0xE002}
        seen, flags = self.walk(image(0x18, w, {0x08: BASE + 0x10, 0x0C: BASE + 0x14}))
        self.assertEqual(seen, set(range(0x00, 0x08, 2)) | set(range(0x10, 0x18, 2)))
        self.assertNotIn('table', flags)

    def test_jump_through_an_unexplained_register_is_still_reported(self):
        seen, flags = self.walk(image(8, {0x00: 0x6143, 0x02: 0x412B, 0x04: NOP}))      # mov r4,r1 / jmp @r1 / nop
        self.assertIn('table', flags, 'where it goes is not known: the size is only the straight-line part')

    def test_jump_to_own_label_ored_with_the_mirror_bits_goes_on(self):
        # mova label,r0 / mov.l @(pool),r1 / or r1,r0 / jmp @r0 / nop / the pool: A0000000 / label: rts / nop
        exe = image(0x18, {0x00: 0xC704, 0x02: 0xD102, 0x04: 0x201B, 0x06: 0x402B, 0x08: NOP, 0x14: RTS, 0x16: NOP}, {0x0C: 0xA0000000})
        seen, flags = self.walk(exe)
        self.assertEqual(seen, {0x00, 0x02, 0x04, 0x06, 0x08, 0x14, 0x16}, 'the rest of the function, run through its uncached address')
        self.assertNotIn('table', flags)


class TestDiscover(Repo):
    def test_address_loaded_only_inside_an_arm_is_a_candidate(self):
        # f: a table of two arms; the first loads a pool word into r4 and returns (a callback handed on); g, unlisted, after f
        w = switch({0x08: 0x0C - 0x08, 0x0A: 0x12 - 0x08,
                            0x0C: 0xD402, 0x0E: RTS, 0x10: NOP,            # mov.l @(0x18,pc),r4 / rts / nop
                            0x12: RTS, 0x14: NOP, 0x16: NOP,
                            0x1C: PUSH_PR, 0x1E: POP_PR, 0x20: RTS, 0x22: NOP})
        self.repo(image(0x24, w, {0x18: BASE + 0x1C}), [(0, 0x1C, 'f')])
        import boundaries
        found = boundaries.discover(values=True)
        self.assertIn(C0 + 0x1C, found, 'the routine an arm hands on is a candidate: %s' % found)
        self.assertEqual(found[C0 + 0x1C][:2], ('pool value', 'f'))


class TestSizes(Repo):
    def test_branch_in_an_arm_past_the_listed_end_is_reported(self):
        # f, listed 0x18 bytes: a table of two arms, the first branches to 0x1C, past a pool that ended the listed size; g at 0x24
        w = switch({0x08: 0x0C - 0x08, 0x0A: 0x12 - 0x08,
                            0x0C: 0x8906, 0x0E: RTS, 0x10: NOP,            # bt 0x1C / rts / nop
                            0x12: RTS, 0x14: NOP, 0x16: NOP,
                            0x1C: 0xE001, 0x1E: RTS, 0x20: NOP, 0x22: NOP, 0x24: RTS, 0x26: NOP})
        self.repo(image(0x28, w), [(0, 0x18, 'f'), (0x24, 4, 'g')])
        import checksizes
        with unittest.mock.patch.object(sys, 'argv', ['checksizes.py']):
            out = self.output(checksizes.main)
        self.assertRegex(out, r'f\s+branch to 8c01001c outside\s+-> size 34', 'the arm is code of f: its branch past the end is seen:\n%s' % out)

    def test_entry_with_a_table_is_searched_for_a_hidden_function(self):
        # f, listed 0x1C bytes: a table of two arms that return, then another function (push pr / pop pr / rts / nop) at 0x14
        w = switch({0x08: 0x0C - 0x08, 0x0A: 0x10 - 0x08, 0x0C: RTS, 0x0E: NOP, 0x10: RTS, 0x12: NOP,
                            0x14: PUSH_PR, 0x16: POP_PR, 0x18: RTS, 0x1A: NOP})
        self.repo(image(0x1C, w), [(0, 0x1C, 'f')])
        import checksizes
        out = self.output(checksizes.hidden, set())
        self.assertRegex(out, r'f\s+hides a function at 8c010014\s+-> size 20', 'a table does not hide what follows the code:\n%s' % out)
        self.assertNotIn('skipped', out, 'no entry is left out for having a table')

    def test_table_words_are_not_a_hidden_function(self):
        # the table's two words are 0x4F22 apart from the base on purpose: an offset that reads as `sts.l pr,@-r15`
        far = 0x08 + 0x4F22
        w = switch({0x08: 0x4F22, 0x0A: 0x4F22, far: RTS, far + 2: NOP})
        self.repo(image(far + 4, w, fill=NOP), [(0, far + 4, 'f')])
        import checksizes
        out = self.output(checksizes.hidden, set())
        self.assertNotIn('hides', out, 'the words of a jump table are data, whatever they decode as:\n%s' % out)

    def test_arm_that_runs_into_the_next_entry_merges_the_two(self):
        # f, listed 0x10 bytes: a table of two arms that set r0 and run on past the listed end into g (rts / nop): one function
        w = switch({0x08: 0x0C - 0x08, 0x0A: 0x0E - 0x08, 0x0C: 0xE001, 0x0E: 0xE002, 0x10: RTS, 0x12: NOP})
        self.repo(image(0x14, w), [(0, 0x10, 'f'), (0x10, 4, 'g')])
        import checksizes
        out = self.output(checksizes.merge, set(), False)
        self.assertRegex(out, r'F 8c010000 ->\s+20 f\s+absorbs g', 'the arm runs off the end of f into g:\n%s' % out)


class TestRunsOff(Repo):
    """shdis.runs_off: does a function's code run past its end without an exit."""

    def runs_off(self, words, size):
        import shdis
        return shdis.runs_off(image(0x20, words), BASE, BASE, BASE + size)

    def test_code_that_returns_does_not_run_off(self):
        self.assertIs(self.runs_off({0x00: 0xE001, 0x02: RTS, 0x04: NOP}, 6), False)

    def test_code_with_no_exit_runs_off(self):
        self.assertIs(self.runs_off({0x00: 0xE001, 0x02: 0xE002}, 4), True)

    def test_arm_with_no_exit_runs_off(self):
        w = switch({0x08: 0x0C - 0x08, 0x0A: 0x0E - 0x08, 0x0C: 0xE001, 0x0E: 0xE002})
        self.assertIs(self.runs_off(w, 0x10), True, 'the arms are followed: the last one has no exit')

    def test_jump_through_an_unexplained_register_is_not_known(self):
        self.assertIsNone(self.runs_off({0x00: 0x6143, 0x02: 0x412B, 0x04: NOP}, 6), 'mov r4,r1 / jmp @r1: where it goes is not known')

    def test_jump_to_a_constant_outside_is_an_exit(self):
        # mov.l @(pool),r0 / jmp @r0 / nop / pad / the pool: an address far outside
        import shdis
        exe = image(0x20, {0x00: 0xD001, 0x02: 0x402B, 0x04: NOP}, {0x08: BASE + 0x4000})
        self.assertIs(shdis.runs_off(exe, BASE, BASE, BASE + 6), False, 'a tail jump to another function')


class TestPoolWords(Repo):
    """Tools that list what a function loads from its pool read the loads of its code, not of every word that decodes as one."""

    # bra 0x0C / nop / the float 0.01 (D70A 3C23: D70A decodes as a load of the long at 0x30) / pad /
    # 0x0C: mov.l @(0x14,pc),r1 / rts / nop / pad / 0x14: the real pool long / ... / 0x30: a long no instruction loads
    WORDS = {0x00: 0xA004, 0x02: NOP, 0x04: 0xD70A, 0x06: 0x3C23, 0x0C: 0xD101, 0x0E: RTS, 0x10: NOP}
    LONGS = {0x14: 0x11112222, 0x30: 0x33334444}

    def test_drawer_takes_no_constant_from_a_word_that_only_decodes_as_a_load(self):
        self.repo(image(0x34, self.WORDS, self.LONGS), [(0, 0x34, 'f')])
        sys.path[:0] = [os.path.join(TOOLS, '5-generated', 'gen_equiv')]
        import gen_drv
        words = gen_drv.const_pool('f')
        self.assertIn(BASE + 0x14, words, 'the long the code loads')
        self.assertNotIn(BASE + 0x30, words, 'the long only the constant 0.01 "loads": not a constant of the function')

    def test_pool_list_shows_the_loads_of_the_code_only(self):
        self.repo(image(0x34, self.WORDS, self.LONGS), [(0, 0x34, 'f')])
        sys.path[:0] = [os.path.join(TOOLS, '6-agentic')]
        import poollist
        with unittest.mock.patch.object(sys, 'argv', ['poollist.py', 'f']):
            out = self.output(poollist.main)
        self.assertIn('11112222', out, 'the long the code loads:\n%s' % out)
        self.assertNotIn('33334444', out, 'a long no instruction loads is not listed:\n%s' % out)


if __name__ == '__main__':
    unittest.main()
