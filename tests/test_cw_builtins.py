"""SHC's built-ins under CodeWarrior. The C the tools write calls SHC's built-in functions by SHC's names (_builtin_sqrtf,
_builtin_ftrv ...); CodeWarrior knows none of those names, takes each call for a call of an ordinary function, and the link
then finds no such function. tools/common/cw_builtins.h gives CodeWarrior each of them, over its own, and every tool that
runs CodeWarrior hands it that header before the file (-prefix)."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'scripts', 'tools')
HEADER = os.path.join(TOOLS, 'common', 'cw_builtins.h')
for _p in ('common', 'sim', '8-build'):
    sys.path.insert(0, os.path.join(TOOLS, _p))


def text(*path):
    with open(os.path.join(ROOT, *path)) as f:
        return f.read()


class Header(unittest.TestCase):
    def defined(self):
        self.assertTrue(os.path.isfile(HEADER), 'tools/common/cw_builtins.h is the header CodeWarrior is given')
        return set(re.findall(r'^(?:static (?:inline )?[^(]*\b|#define )(_builtin_\w+)\(', open(HEADER).read(), re.M))

    def test_it_defines_every_builtin_the_generator_writes(self):
        written = set()
        folder = os.path.join(TOOLS, '5-generated', 'gen_equiv')
        for name in sorted(os.listdir(folder)):
            if name.endswith('.py'):
                written |= set(re.findall(r'\b_builtin_[a-z_0-9]+\b(?=\()', text('scripts', 'tools', '5-generated', 'gen_equiv', name)))
        self.assertTrue(written, 'the generator writes built-ins')
        self.assertEqual(sorted(written - self.defined()), [], 'a built-in the generator writes that CodeWarrior is not given')

    def test_it_defines_the_ones_written_by_hand(self):
        for name in ('_builtin_prefetch', '_builtin_tas', '_builtin_get_imask', '_builtin_set_imask', '_builtin_fsca',
                     '_builtin_fsrra', '_builtin_st_ext'):
            self.assertIn(name, self.defined())

    def test_the_square_root_goes_by_the_release(self):
        said = open(HEADER).read() if os.path.isfile(HEADER) else ''
        self.assertIn('__MWERKS__', said, 'the two CodeWarrior releases name their square root differently')
        self.assertIn('__fsqrt(', said)
        self.assertIn('__sqrtf(', said)

    def test_an_instruction_on_a_float_works_on_a_copy(self):
        said = open(HEADER).read() if os.path.isfile(HEADER) else ''
        for name in ('_builtin_sqrtf', '_builtin_fabsf', '_builtin_fsrra'):
            lines = [l for l in said.split('\n') if l.startswith('static inline float %s(float x)' % name)]
            self.assertTrue(lines, name)
            for line in lines:
                self.assertIn('{ float t = x; return __', line, "CodeWarrior's own works in the register it is given: "
                              'on the argument itself it overwrites the value the caller goes on to use')
                self.assertIn('(t); }', line)

    def test_the_matrix_store_is_written_out(self):
        said = open(HEADER).read() if os.path.isfile(HEADER) else ''
        self.assertNotIn('__st_ext(', said, "one release's own store writes FR3 twice and never FR1")
        for n in range(16):
            self.assertIn('FMOV.S FR%d,@-p' % n, said)

    def test_the_matrix_load_is_written_out(self):
        said = open(HEADER).read() if os.path.isfile(HEADER) else ''
        self.assertNotIn('__ld_ext(', said, "one release's own load leaves the sixteen loads out for a matrix it is passed")
        for n in range(16):
            self.assertIn('FMOV.S @p+,FR%d\n' % n, said)
        at = said.find('_builtin_ld_ext(')
        self.assertIn('#pragma optimization_level 0', said[:at].rsplit('\n', 2)[-2],
                      'optimized, that release drops the loads: it sees no later use of the registers')
        self.assertIn('static void _builtin_ld_ext(', said, 'and in line it is optimized with the caller')


class Given(unittest.TestCase):
    def test_the_check_gives_it_to_the_program_and_to_the_plugin(self):
        import equiv
        for at, release in (('/sdk/cw/mwshc.exe', 't1'), ('/sdk/cw/Plugins/MW C-C++ SH.dll', 'r9')):
            said = equiv.codewarrior_steps('src/u.c', 'u.1', at, 'bin', [], release=release)
            self.assertIn(' -prefix "Z:\\cwtools\\cw_builtins.h" -o build/equiv/u.o', said)

    def test_the_build_from_c_gives_it_to_both(self):
        said = text('scripts', 'tools', '8-build', 'cbuild.py')
        lines = [l for l in said.split('\n') if 'wibo' in l and '.o build/cbuild/src/$s.c' in l]
        self.assertEqual(len(lines), 2, 'the program and the plugin')
        for line in lines:
            self.assertIn('-prefix "$CWH" -o build/cbuild/$OBJD/$s.o', line)
        self.assertIn('CWH="Z:$(printf \'%s\' "${CWTOOLS:-/cwtools}/cw_builtins.h" | tr / \'\\\\\')"', said)

    def test_the_build_script_gives_it_to_both(self):
        said = text('template', 'build.sh')
        lines = [l for l in said.split('\n') if 'wibo' in l and '-o "build/obj/c_$on.o"' in l]
        self.assertEqual(len(lines), 2, 'the program and the plugin')
        for line in lines:
            self.assertIn('-prefix "$cwh" -o "build/obj/c_$on.o"', line)
        self.assertIn('tools/common/cw_builtins.h', said)


if __name__ == '__main__':
    unittest.main()
