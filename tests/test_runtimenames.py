#!/usr/bin/env python3
"""Which functions are the compiler's runtime helpers (scripts/tools/common/shcruntime.py). No game data, no compiler. Stdlib only.

A runtime helper (`_divls`, `_quick_odd_mvn`, `_bfslu` ...) is called by code the compiler generates, with a register convention of
its own: the checker runs it instead of comparing the call, the drawer runs it for real, the generator reads no arguments for it.
The tools took every name with a leading underscore for one. The C library's own functions carry one too (a formatter, a sine, a
random number routine): a call to one of those was run and never compared, so a C that passed it wrong arguments was Equivalent.
A helper is now a name on a list; any other name, underscore or not, is an ordinary function.
"""
import os
import shutil
import struct
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')
GEN = os.path.join(TOOLS, '5-generated', 'gen_equiv')

ORDINARY = ('_fmtout', '_in_sins', '_app_coss', '_power', '_xtostr', '_flshbuf', '_my_random', '_')


class Base(unittest.TestCase):
    """A temp folder with stand-ins for the game's files, the tools imported afresh, and everything put back afterwards."""
    FUNCTIONS = 'F 8c010000 128 stubfn\n'

    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        modules = dict(sys.modules)
        self.addCleanup(self._restore_modules, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        open('1ST_READ.BIN', 'wb').write(b'\x09\x00' * 64)
        open('BASE', 'w').write('8C010000\n')
        open('functions.txt', 'w').write(self.FUNCTIONS)
        sys.path[:0] = [GEN, os.path.join(TOOLS, '5-generated'), os.path.join(TOOLS, '6-agentic'), os.path.join(TOOLS, 'sim'),
                        os.path.join(TOOLS, 'common'), TOOLS]
        for name in [m for m, v in sys.modules.items() if (getattr(v, '__file__', None) or '').startswith(SCRIPTS)]:
            del sys.modules[name]

    @staticmethod
    def _restore_modules(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)


class TestList(Base):
    def test_division_and_modulo_helpers_are_runtime(self):
        import shcruntime
        for n in ('_divls', '_divlu', '_modls', '_modlu', '_divws', '_divwu', '_divbs', '_modws'):
            self.assertTrue(shcruntime.is_runtime(n), '%s is a division helper of the compiler: wanted on the list' % n)

    def test_copy_string_shift_and_bit_field_helpers_are_runtime(self):
        import shcruntime
        for n in ('_quick_mvn', '_quick_odd_mvn', '_quick_evn_mvn', '_slow_mvn', '_slow_strcpy', '_slow_strcmp1', '_quick_strcmp1',
                  '_sftl', '_sftra', '_sftrl', '_sta_sftl3', '_sta_sftra17', '_sta_sftrl31', '_bfslu', '_bfxlu', '_bfsbu', '_bfxws'):
            self.assertTrue(shcruntime.is_runtime(n), '%s is a helper the compiler calls: wanted on the list' % n)

    def test_double_arithmetic_helpers_are_runtime(self):
        import shcruntime
        for n in ('_addd', '_subd', '_muld', '_divd', '_negd', '_eqd', '_ltd', '_dtoi', '_itod', '_utod', '_dtou'):
            self.assertTrue(shcruntime.is_runtime(n), '%s is a floating-point helper of the compiler: wanted on the list' % n)

    def test_library_function_with_underscore_is_not_runtime(self):
        import shcruntime
        for n in ORDINARY + ('divls', 'FUN_8c010000', '', None):
            self.assertFalse(shcruntime.is_runtime(n), '%r is an ordinary function, not a compiler helper' % (n,))

    def test_shift_helper_outside_its_range_is_not_runtime(self):
        import shcruntime
        for n in ('_sta_sftl10', '_sta_sftra9', '_sta_sftrl32', '_sta_sftl'):
            self.assertFalse(shcruntime.is_runtime(n), '%s is not a shift helper the library has' % n)

    def test_addresses_are_those_of_listed_names_only(self):
        import shcruntime
        table = {'_divls': 0x8C010000, '_fmtout': 0x8C010100, 'main': 0x8C010200, '_bfslu': 0x8C010300}
        self.assertEqual(shcruntime.addresses(table), {0x8C010000, 0x8C010300},
                         'the addresses of the helpers in a name table, and of nothing else')

    def test_helpers_read_as_operators_are_on_the_list(self):
        import shcruntime
        self.assertTrue(shcruntime.OPERAND_HELPERS, 'the helpers the generator reads as an operator or a copy')
        self.assertTrue(set(shcruntime.OPERAND_HELPERS) <= shcruntime.NAMES, 'every one of them is a runtime helper')

    def test_generator_and_consistency_check_share_the_one_list(self):
        import shcruntime
        import gen_core
        import consistency
        self.assertIs(gen_core.HELPERS, shcruntime.OPERAND_HELPERS, 'the generator keeps no list of its own')
        self.assertIs(consistency.HELPERS, shcruntime.OPERAND_HELPERS, 'nor does the consistency check')


class TestChecker(Base):
    """equiv.py: an underscore function that is no helper is looked at like any callee."""

    def fake_gen_core(self):
        asked = []
        g = types.ModuleType('gen_core')
        g.entry_reads = lambda n: asked.append(n) or {'r4', 'fr5'}
        g.entry_reads_sure = lambda n: asked.append(n) or {'r4'}
        sys.modules['gen_core'] = g
        return asked

    def test_reads_of_an_underscore_library_function_are_looked_up(self):
        asked = self.fake_gen_core()
        import equiv
        equiv.READS_NAME[0x0C010100] = '_fmtout'
        self.assertEqual(equiv.orig_reads(0x0C010100), (frozenset([4]), frozenset([5])),
                         'the registers the code of _fmtout reads: it is compared on them like any callee')
        self.assertEqual(equiv.orig_reads_sure(0x0C010100), frozenset([4]), 'and the ones it reads for certain')
        self.assertEqual(asked, ['_fmtout', '_fmtout'])

    def test_reads_of_a_helper_are_not_looked_up(self):
        asked = self.fake_gen_core()
        import equiv
        equiv.READS_NAME[0x0C010000] = '_divls'
        self.assertIsNone(equiv.orig_reads(0x0C010000), 'a helper takes r0-r2 by its own convention: no argument registers')
        self.assertIsNone(equiv.orig_reads_sure(0x0C010000))
        self.assertEqual(asked, [])

    def test_only_helpers_run_instead_of_being_compared(self):
        import equiv
        table = {'_divls': 0x8C010000, '_fmtout': 0x8C010100, 'main': 0x8C010200}
        self.assertEqual(equiv.runtime_addresses(table), {0x8C010000},
                         'the calls the checker runs and does not compare: the helpers, not _fmtout')


class TestGenerator(Base):
    """gen_core / gen_drv: a call to an underscore library function reads its own arguments; the drawer mocks it."""
    FUNCTIONS = 'F 8c010000 16 stubfn\nF 8c010010 16 _divls\nF 8c010020 16 _fmtout\n'

    def liveness_at_call(self, callee):
        import gen_core
        gen_core.callee_arity = lambda n: (1, 0)                # the callee takes one integer argument
        ins = [('mov', '#1,r5', 0x8C000000), ('mov.l', '@(0x8c000020,pc),r3 ; =8c010020 %s' % callee, 0x8C000002),
               ('jsr', '@r3', 0x8C000004), ('nop', '', 0x8C000006), ('rts', '', 0x8C000008), ('nop', '', 0x8C00000A)]
        return gen_core.reg_liveness(ins, {pc: i for i, (_, _, pc) in enumerate(ins)}).get(2, set())

    def test_call_to_underscore_library_function_reads_its_arity(self):
        live = self.liveness_at_call('_fmtout')
        self.assertIn('r4', live, 'its one argument is read by the call')
        self.assertNotIn('r5', live, 'r5 is no argument of a one-argument callee: not read by the call')

    def test_call_to_plain_function_reads_the_same(self):
        self.assertEqual(self.liveness_at_call('_fmtout') & {'r4', 'r5', 'r6', 'r7'}, self.liveness_at_call('fmtout') & {'r4', 'r5', 'r6', 'r7'},
                         'the underscore changes nothing: both are ordinary callees')

    def test_drawer_runs_only_helpers_for_real(self):
        import gen_drv
        self.assertEqual(gen_drv.RUNTIME, {0x8C010010}, 'the drawer runs _divls for real and answers a call to _fmtout from the case')


class TestClassify(Base):
    """classify.callee_keeps: an assembly routine with its own convention counts whatever its name; a compiler helper does not."""

    def keeps(self, name):
        import classify
        # bsr callee / nop / mov r5,r0 / rts / nop: r5 read after the call, not written since
        code = struct.pack('<5H', 0xB006, 0x0009, 0x6053, 0x000B, 0x0009) + b'\x09\x00' * 11
        classify._name_at = lambda a: name
        classify._custom_callee = lambda exe, base, a: True
        return classify.callee_keeps(code, 0x8C010000, 0x8C010000, 10)

    def test_underscore_assembly_routine_counts(self):
        self.assertIsNotNone(self.keeps('_my_asm'), 'r5 read after a call to an assembly routine that is no compiler helper: reported')

    def test_plain_assembly_routine_counts(self):
        self.assertIsNotNone(self.keeps('my_asm'), 'the same routine without the underscore (as it was)')

    def test_compiler_helper_does_not_count(self):
        self.assertIsNone(self.keeps('_divls'), 'a compiler helper keeps r2-r7 by its convention: compiled C relies on it')


if __name__ == '__main__':
    unittest.main()
