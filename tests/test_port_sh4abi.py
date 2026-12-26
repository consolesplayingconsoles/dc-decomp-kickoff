#!/usr/bin/env python3
"""Where the SH-4 puts a function's arguments, as the port's call check reads a declaration (scripts/tools/A-port/sh4abi.py).
No game data, no compiler. Stdlib only.

    types      a parameter list gives its types with the names dropped: `(int a, float *p, unsigned n)`; `()` is unknown (None),
               `(void)` is none ([]); an array parameter is a pointer, a function pointer is int-sized
    kinds      ints, pointers and the SDK's integer names are int-sized; float and double are floats; `StkN` is a structure of N
               words; a type the tool does not know has no kind
    ints       the first four int-sized arguments go in r4-r7, the fifth in stack word 0
    floats     floats go in fr4-fr11 on their own count: `(int, float, int, float)` is r4, fr4, r5, fr5
    structure  a structure argument is copied to the stack whatever came before it, and the arguments after it keep their
               registers: `(int, Stk3, int)` is r4, stack words 0-2, r5. This is the order x86-64 does not keep, the reason
               a call whose declaration lists them in another order than the definition must be rewritten for the host
    sret       a function that returns a structure gets the address for it as stack word 0: its first stack argument is word 1
    unknown    a parameter of unknown kind, or `...`, gives no layout (None): such a call is left alone
    stack      a call declared `int f(int, ...)`, as the generator writes a call that puts every argument on the stack, is
               rewritten to a definition of plain int parameters: the first argument is stack word 0 (the definition's fifth
               parameter), the next word 1 and so on, the register parameters 0; a definition with no stack parameter, or
               one that is variadic itself, leaves the call alone
    pointer    a caller's prototype rewritten to the definition's types names no type the caller's file does not know: the
               definition's `Vec3 *` (a type of camera.c) is `void *` in a file without Vec3, which passes the same way;
               a type the file has, and `struct x *`, stay as they are
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, os.path.join(TOOLS, 'A-port'))
sys.path.insert(0, TOOLS)
import sh4abi  # noqa: E402


class Sh4Abi(unittest.TestCase):
    def test_types(self):
        self.assertEqual(sh4abi.param_types('int a, float *p, unsigned n'), ['int', 'float *', 'unsigned'])
        self.assertIsNone(sh4abi.param_types(''))
        self.assertEqual(sh4abi.param_types('void'), [])
        self.assertEqual(sh4abi.param_types('int v[4]'), ['int *'])
        self.assertEqual(sh4abi.kind(sh4abi.param_types('int v[4]')[0]), 'i')
        self.assertEqual(sh4abi.kind(sh4abi.param_types('unsigned n')[0]), 'i')
        self.assertEqual(sh4abi.param_types('void (*cb)(int, int), int n'), ['int*', 'int'])

    def test_kinds(self):
        for t in ('int', 'unsigned int', 'char *', 'Sint32', 'Uint8', 'const short'):
            self.assertEqual(sh4abi.kind(t), 'i', t)
        self.assertEqual(sh4abi.kind('float'), 'f')
        self.assertEqual(sh4abi.kind('double'), 'f')
        self.assertEqual(sh4abi.kind('Stk3'), ('s', 3))
        self.assertIsNone(sh4abi.kind('AngleR'))

    def test_ints(self):
        self.assertEqual(sh4abi.slots('int', ['int'] * 5),
                         [('r4', 'i'), ('r5', 'i'), ('r6', 'i'), ('r7', 'i'), (('s', 0), 'i')])

    def test_floats(self):
        self.assertEqual(sh4abi.slots('int', ['int', 'float', 'int', 'float']),
                         [('r4', 'i'), ('fr4', 'f'), ('r5', 'i'), ('fr5', 'f')])

    def test_structure(self):
        self.assertEqual(sh4abi.slots('int', ['int', 'Stk3', 'int']),
                         [('r4', 'i'), (('s', 0), ('s', 3)), ('r5', 'i')])
        # the same three arguments in another order land in the same places on the SH-4
        self.assertEqual(sorted(map(str, sh4abi.slots('int', ['Stk3', 'int', 'int']))),
                         sorted(map(str, sh4abi.slots('int', ['int', 'Stk3', 'int']))))

    def test_sret(self):
        self.assertEqual(sh4abi.slots('Stk3', ['int', 'Stk2']), [('r4', 'i'), (('s', 1), ('s', 2))])

    def test_unknown(self):
        self.assertIsNone(sh4abi.slots('int', ['int', 'AngleR']))
        self.assertIsNone(sh4abi.slots('int', ['int', '...']))


class Pointer(unittest.TestCase):
    CALLER = ('typedef struct { int w[3]; } Stk3;\nint camSetEye(Stk3);\n\n'
              'void f(int *stk)\n{\n    camSetEye(*(Stk3 *)(((int)stk + 24)));\n}\n')

    def setUp(self):
        self.addCleanup(setattr, sh4abi, '_DEFS', sh4abi._DEFS)
        sh4abi._DEFS = {'camSetEye': ('camera.c', 'void', ['Vec3 *', 'int'])}

    def proto(self, text):
        out = sh4abi.abi_text(text, 'caller.c')
        self.assertIsNotNone(out)
        return [l for l in out.split('\n') if 'camSetEye(' in l and l.rstrip().endswith(';') and not l.startswith(' ')][0]

    def test_unknown_type(self):
        self.assertEqual(self.proto(self.CALLER), 'int camSetEye(void *, int);')

    def test_known_type(self):
        self.assertEqual(self.proto('typedef struct { float x, y, z; } Vec3;\n' + self.CALLER), 'int camSetEye(Vec3 *, int);')

    def test_struct_pointer(self):
        sh4abi._DEFS = {'camSetEye': ('camera.c', 'void', ['struct vec *', 'int'])}
        self.assertEqual(self.proto(self.CALLER), 'int camSetEye(struct vec *, int);')


class StackVariadic(unittest.TestCase):
    """The compiler passes every argument of a call to a function declared with `...` on the stack. The definition the
    generator writes for such a function takes the words as its fifth parameter on (a8, a9, a10): on the host the call's first
    argument would land in the first parameter and the fifth would be a register nobody set."""
    CALLER = 'int dbg(int, ...);\n\nvoid f(int a)\n{\n    dbg(a, a + 1);\n}\n'
    DEF = ('dbg.c', 'int', ['int'] * 7)

    def setUp(self):
        self.addCleanup(setattr, sh4abi, '_DEFS', sh4abi._DEFS)
        sh4abi._DEFS = {'dbg': self.DEF}

    def test_words_go_to_the_stack_parameters(self):
        out = sh4abi.abi_text(self.CALLER, 'caller.c')
        self.assertIsNotNone(out, 'a call through `...` to a definition that reads stack words was left as it is')
        self.assertIn('dbg(0, 0, 0, 0, %s, %s, 0);' % (sh4abi.stack_word('a'), sh4abi.stack_word('a + 1')), out, 'the first argument is stack word 0, the fifth parameter')

    def test_one_word(self):
        out = sh4abi.abi_text('int dbg(int, ...);\n\nvoid f(int a)\n{\n    dbg(a);\n}\n', 'caller.c')
        self.assertIn('dbg(0, 0, 0, 0, %s, 0, 0);' % sh4abi.stack_word('a'), out or '', 'the words after the one passed are 0')

    def test_prototype_is_the_definitions(self):
        out = sh4abi.abi_text(self.CALLER, 'caller.c') or ''
        self.assertIn('int dbg(int, int, int, int, int, int, int);', out, 'the file declares the function as it is defined')

    def test_no_stack_parameter(self):
        sh4abi._DEFS = {'dbg': ('dbg.c', 'int', ['int'] * 4)}
        self.assertIsNone(sh4abi.abi_text(self.CALLER, 'caller.c'), 'a definition that reads registers only has no word to put the arguments in')

    def test_definition_is_variadic(self):
        sh4abi._DEFS = {'dbg': ('dbg.c', 'int', ['int', '...'])}
        self.assertIsNone(sh4abi.abi_text(self.CALLER, 'caller.c'), 'a variadic definition reads the words as they are')

    def test_definitions_own_file(self):
        self.assertIsNone(sh4abi.abi_text(self.CALLER, 'dbg.c'), 'the file that defines it is not rewritten')

    def test_registers_declared(self):
        text = 'int dbg(int, int, int, int, int);\n\nvoid f(int a)\n{\n    dbg(0, 0, 0, 0, a);\n}\n'
        self.assertIsNone(sh4abi.abi_text(text, 'caller.c'), 'a caller that names the register slots already matches the definition')


class StackVariadicStructure(unittest.TestCase):
    """The generator's other definition of such a function takes the words as one structure: `int nlPrintf(Stk3 s)`. On x86-64 the
    first word arrives and the ones after it do not."""
    CALLER = 'int nlPrintf(int, ...);\n\nvoid f(int a, int b)\n{\n    nlPrintf(a, b, 3);\n}\n'

    def setUp(self):
        self.addCleanup(setattr, sh4abi, '_DEFS', sh4abi._DEFS)
        sh4abi._DEFS = {'nlPrintf': ('nl.c', 'int', ['Stk3'])}

    def test_words_go_into_the_structure(self):
        out = sh4abi.abi_text(self.CALLER, 'caller.c')
        self.assertIsNotNone(out, 'a call through `...` to a definition that takes a structure of words was left as it is')
        self.assertIn('nlPrintf(((Stk3){{%s, %s, %s}}));' % tuple(sh4abi.stack_word(x) for x in ('a', 'b', '3')), out)

    def test_fewer_words_than_the_structure(self):
        out = sh4abi.abi_text('int nlPrintf(int, ...);\n\nvoid f(int a)\n{\n    nlPrintf(a);\n}\n', 'caller.c')
        self.assertIn('nlPrintf(((Stk3){{%s, 0, 0}}));' % sh4abi.stack_word('a'), out or '', 'the words after the one passed are 0')

    def test_a_structure_after_register_parameters(self):
        sh4abi._DEFS = {'nlPrintf': ('nl.c', 'int', ['int', 'int', 'int', 'int', 'Stk2'])}
        out = sh4abi.abi_text(self.CALLER.replace(', 3);', ');'), 'caller.c')
        self.assertIn('nlPrintf(0, 0, 0, 0, ((Stk2){{%s, %s}}));' % (sh4abi.stack_word('a'), sh4abi.stack_word('b')), out or '', 'the structure starts at stack word 0')


class StackVariadicDropped(unittest.TestCase):
    """A call with more words than the definition reads loses the rest: the build says so."""
    def setUp(self):
        self.addCleanup(setattr, sh4abi, '_DEFS', sh4abi._DEFS)
        sh4abi._DEFS = {'nlPrintf': ('nl.c', 'int', ['Stk3'])}

    def test_the_extra_words_are_named(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sh4abi.abi_text('int nlPrintf(int, ...);\n\nvoid f(int a)\n{\n    nlPrintf(a, a, a, a);\n}\n', 'caller.c')
        self.assertIn('caller.c: a call of nlPrintf passes 4 words and the definition reads 3', buf.getvalue())

    def test_no_message_when_all_are_read(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sh4abi.abi_text('int nlPrintf(int, ...);\n\nvoid f(int a)\n{\n    nlPrintf(a, a, a);\n}\n', 'caller.c')
        self.assertEqual(buf.getvalue(), '')


class StackVariadicCount(unittest.TestCase):
    """Run alone, sh4abi.py counts these declarations as rewritten, not as ones it cannot map."""
    def test_main_counts_them_as_rewritten(self):
        import contextlib
        import io
        import tempfile
        self.addCleanup(setattr, sh4abi, 'SRC', sh4abi.SRC)
        self.addCleanup(setattr, sh4abi, 'definitions', sh4abi.definitions)
        sh4abi.definitions = lambda: {'nlPrintf': ('nl.c', 'int', ['Stk3'])}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'caller.c'), 'w') as f:
                f.write('int nlPrintf(int, ...);\n\nvoid f(int a)\n{\n    nlPrintf(a);\n}\n')
            sh4abi.SRC = d
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                sh4abi.main()
        self.assertIn("'stack words -> struct': 1", buf.getvalue())
        self.assertIn('declarations it cannot map: {}', buf.getvalue())


class StackVariadicFloats(unittest.TestCase):
    """The console passes a float as its bits: `nlPrintf("%f", 12.5)` puts 0x41480000 in the stack word. `(int)(x)` made it 12."""
    CALLER = ('int dbg(int, ...);\n#include <stdio.h>\nextern int words[3];\n'
              'int main(void)\n{\n    float x = 12.5f; double y = 1.5; int i = 12; char *p = (char *)0x1000;\n'
              '    dbg(x, i, y);\n    printf("%x %x %x ", words[0], words[1], words[2]);\n'
              '    dbg(p, 12.5f, 7);\n    printf("%x %x %x\\n", words[0], words[1], words[2]);\n    return 0;\n}\n')
    DEFINITION = 'int words[3];\nint dbg(int a, int b, int c, int d, int e, int f, int g) { words[0] = e; words[1] = f; words[2] = g; return 0; }\n'

    def setUp(self):
        self.addCleanup(setattr, sh4abi, '_DEFS', sh4abi._DEFS)
        sh4abi._DEFS = {'dbg': ('dbg.c', 'int', ['int'] * 7)}

    def test_a_float_goes_as_its_bits(self):
        import shutil
        import subprocess
        import tempfile
        cc = shutil.which('clang') or shutil.which('clang-16') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        out = sh4abi.abi_text(self.CALLER, 'caller.c')
        self.assertIsNotNone(out)
        with tempfile.TemporaryDirectory() as d:
            with open(d + '/def.c', 'w') as f:
                f.write(self.DEFINITION)
            with open(d + '/main.c', 'w') as f:
                f.write(out)
            r = subprocess.run([cc, '-std=gnu11', '-w', '-o', d + '/t', d + '/main.c', d + '/def.c'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            got = subprocess.run([d + '/t'], capture_output=True, text=True).stdout.split()
        self.assertEqual(got, ['41480000', 'c', '3fc00000', '1000', '41480000', '7'],
                         'a float, and a double as a float, go as bits; an int and a pointer as numbers')


if __name__ == '__main__':
    unittest.main()
