#!/usr/bin/env python3
"""The compiler of a C file that has no @unit header: the one its functions were built by
(scripts/tools/common/compiler_scan.py). Which compiler built a function is a fact of the game, said by the range of
compiler_scan.txt its address is in; a C file is compiled by one compiler. No game data, no compiler. Stdlib only.

    one        every function of the file in ranges of one compiler: that range's compiler and options
    options    the options of the range reach the file (a double-precision range)
    none       no function in a range: the default for its kind of code, as before
    static     a function functions.txt does not list (a helper of the file) is not asked about
    mixed      functions of more than one compiler: the run stops, naming the file, each compiler and its functions,
               and saying the file must pick one compiler or be split
    partly     some functions in a range and some under the default, another compiler: the same stop
    header     a file with a @unit header answers by its header and its own range, as before
    groups     by_compiler: names grouped by the compiler that built them, in the order given, for a tool about to
               write them to files
"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401
import compiler_scan  # noqa: E402

SCAN = '''8c010000 8c020000 codewarrior r9
8c020000 8c030000 shc 5.1r13 -fpu=double
default game shc 5.1r13
'''
FUNCTIONS = '''F 8c010000 16 cw_one
F 8c010010 16 cw_two
F 8c020000 16 shc_double
F 8c040000 16 plain_one
F 8c040010 16 plain_two
'''


def c(*names):
    return ''.join('int %s(int a)\n{\n    return a;\n}\n' % n for n in names)


class Headerless(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_scan')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.makedirs('src')
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(SCAN)
        with open('functions.txt', 'w') as fp:
            fp.write(FUNCTIONS)

    def file(self, text, name='gen_a'):
        with open('src/%s.c' % name, 'w') as fp:
            fp.write(text)
        return 'src/%s.c' % name

    def stops(self, path):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stop:
            compiler_scan.settled(path, ['-cpu=sh4'])
        return str(stop.exception.code) + err.getvalue()

    def test_functions_of_one_range_give_the_file_its_compiler(self):
        said = compiler_scan.settled(self.file(c('cw_one', 'cw_two')), ['-cpu=sh4'])
        self.assertEqual((said['compiler'], said['release']), ('codewarrior', 'r9'))

    def test_the_options_of_the_range_reach_the_file(self):
        said = compiler_scan.settled(self.file(c('shc_double')), ['-cpu=sh4', '-fpu=single'])
        self.assertEqual((said['compiler'], said['release']), ('shc', '5.1r13'))
        self.assertEqual(said['flags'][-1], '-fpu=double', 'laid over the build\'s own, as a unit\'s range is')

    def test_functions_in_no_range_take_the_default(self):
        said = compiler_scan.settled(self.file(c('plain_one', 'plain_two')), ['-cpu=sh4'])
        self.assertEqual((said['compiler'], said['release'], said['flags']), ('shc', '5.1r13', ['-cpu=sh4']))

    def test_a_function_the_game_does_not_list_is_not_asked_about(self):
        text = 'static int helper(int a)\n{\n    return a + 1;\n}\n' + c('cw_one')
        self.assertEqual(compiler_scan.settled(self.file(text), ['-cpu=sh4'])['compiler'], 'codewarrior')

    def test_functions_of_two_compilers_stop_the_run(self):
        said = self.stops(self.file(c('cw_one', 'shc_double', 'cw_two')))
        self.assertIn('src/gen_a.c', said)
        self.assertIn('codewarrior r9: cw_one, cw_two', said)
        self.assertIn('shc 5.1r13 -fpu=double: shc_double', said)
        self.assertIn('must pick one compiler or be split', said)

    def test_a_range_and_the_default_of_another_compiler_stop_the_run(self):
        said = self.stops(self.file(c('cw_one', 'plain_one')))
        self.assertIn('codewarrior r9: cw_one', said)
        self.assertIn('shc 5.1r13: plain_one', said)

    def test_a_unit_answers_by_its_header(self):
        path = self.file('/* @unit 8C020000-8C020010 */\n' + c('cw_one'))
        said = compiler_scan.settled(path, ['-cpu=sh4'])
        self.assertEqual(said['compiler'], 'shc')
        self.assertIn('-fpu=double', said['flags'])

    def test_names_are_grouped_by_the_compiler_that_built_them(self):
        self.assertEqual(compiler_scan.by_compiler(['cw_one', 'plain_one', 'shc_double', 'cw_two', 'plain_two', 'unlisted']),
                         [['cw_one', 'cw_two'], ['plain_one', 'plain_two', 'unlisted'], ['shc_double']])

    def test_names_of_one_compiler_are_one_group(self):
        self.assertEqual(compiler_scan.by_compiler(['plain_two', 'plain_one']), [['plain_two', 'plain_one']])


    def test_a_definition_with_a_function_pointer_parameter_is_seen(self):
        text = 'int cw_one(void (*done)(int), int a)\n{\n    done(a);\n    return a;\n}\n'
        self.assertEqual(compiler_scan.settled(self.file(text), ['-cpu=sh4'])['compiler'], 'codewarrior')

    def test_a_definition_with_its_type_on_the_line_before_is_seen(self):
        text = 'static const char *names[] = { "a", "b" };\n\nint\ncw_two(int a)\n{\n    if (a) { return 1; }\n    return a;\n}\n'
        self.assertEqual(compiler_scan.settled(self.file(text), ['-cpu=sh4'])['compiler'], 'codewarrior')

    def test_a_call_and_a_declaration_are_not_definitions(self):
        text = 'int cw_one(int a);\n' + c('plain_one').replace('return a;', 'return cw_one(a);')
        self.assertEqual(compiler_scan.settled(self.file(text), ['-cpu=sh4'])['compiler'], 'shc')

    def test_library_functions_take_the_library_default_with_no_range(self):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write('default game codewarrior r9\ndefault sdk shc 5.1r13\n')
        with open('sdk.txt', 'w') as fp:
            fp.write('func 8c040000 plain_one\nrange 8c040010 8c040020\n')
        said = compiler_scan.settled(self.file(c('plain_one', 'plain_two')), ['-cpu=sh4'])
        self.assertEqual((said['compiler'], said['release']), ('shc', '5.1r13'), 'sdk.txt says they are library code')
        self.assertEqual(compiler_scan.settled(self.file(c('cw_one'), 'gen_b'), ['-cpu=sh4'])['compiler'], 'codewarrior')

    def test_a_changed_file_is_read_again(self):
        path = self.file(c('cw_one'))
        self.assertEqual(compiler_scan.settled(path, ['-cpu=sh4'])['compiler'], 'codewarrior')
        with open('compiler_scan.txt', 'w') as fp:
            fp.write('8c010000 8c020000 shc 5.0r26 -speed\n')        # another length: seen as another file
        self.assertEqual(compiler_scan.settled(path, ['-cpu=sh4'])['release'], '5.0r26')

    def test_the_generator_writes_one_file_per_compiler(self):
        with open(os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated', 'gen_equiv', '__main__.py')) as fp:
            text = fp.read()
        batch = text[text.index('def write_batch(keep):'):text.index("fn=next('gen_'")]
        self.assertIn('compiler_scan.by_compiler(', batch, 'write_batch splits the functions by compiler before it names a file')


if __name__ == '__main__':
    unittest.main()
