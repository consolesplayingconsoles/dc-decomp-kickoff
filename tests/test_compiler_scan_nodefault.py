#!/usr/bin/env python3
"""A repo says what its code is compiled with (scripts/tools/common/compiler_scan.py). The default of the game's code and
the default of the library code are lines of compiler_scan.txt; C that no header and no range speaks for is compiled with
the default of its kind, and with no such line the run ends saying the default is not defined. No compiler is assumed.
No game data, no compiler. Stdlib only.

    game       C of the game with no `default game` line: the run ends, the message says which default is not defined
    sdk        C under sdk/ with no `default sdk` line: the same, for the library code
    range      a range or a header that speaks for the file needs no default
    defined    with the line, the file is compiled with it
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401
import compiler_scan  # noqa: E402


class NoDefault(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_scan')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.makedirs('src')
        os.makedirs('sdk/lib')
        with open('functions.txt', 'w') as fp:
            fp.write('F 8c010000 16 f\n')

    def file(self, path, head=''):
        with open(path, 'w') as fp:
            fp.write(head + 'int f(int a)\n{\n    return a;\n}\n')
        return path

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(text)

    def stops(self, path):
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.settled(path, ['-cpu=sh4'])
        return str(stop.exception.code)

    def test_game_code_with_no_default_ends_the_run(self):
        said = self.stops(self.file('src/gen_a.c'))
        self.assertIn('[ERROR]', said)
        self.assertIn('the default compiler of the game code is not defined', said)
        self.assertIn('default game <compiler> <release>', said)

    def test_a_default_of_the_other_kind_does_not_speak_for_it(self):
        self.scan('default sdk shc 5.1r13\n')
        self.assertIn('of the game code is not defined', self.stops(self.file('src/gen_a.c')))

    def test_library_code_with_no_default_ends_the_run(self):
        self.scan('default game shc 5.1r13\n')
        self.assertIn('the default compiler of the sdk code is not defined', self.stops(self.file('sdk/lib/gen_a.c')))

    def test_a_range_that_speaks_for_the_file_needs_no_default(self):
        self.scan('8c010000 8c020000 shc 5.0r26\n')
        self.assertEqual(compiler_scan.settled(self.file('src/gen_a.c'), ['-cpu=sh4'])['release'], '5.0r26')

    def test_a_header_that_names_the_release_needs_no_default(self):
        path = self.file('src/u.c', '/* @unit 8C010000-8C010010 @shc 5.1r11 */\n')
        self.assertEqual(compiler_scan.settled(path, ['-cpu=sh4'])['release'], '5.1r11')

    def test_with_the_line_the_file_is_compiled_with_it(self):
        self.scan('default game shc 5.1r13\n')
        said = compiler_scan.settled(self.file('src/gen_a.c'), ['-cpu=sh4'])
        self.assertEqual((said['compiler'], said['release'], said['flags']), ('shc', '5.1r13', ['-cpu=sh4']))


class Own(unittest.TestCase):
    """--own <sdk>: the release the SHC under the SDK says it is, for the repo's `default` lines."""
    def setUp(self):
        self.sdk = tempfile.mkdtemp(prefix='compiler_scan_sdk')
        self.addCleanup(shutil.rmtree, self.sdk, True)

    def own(self):
        import subprocess
        tool = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common', 'compiler_scan.py')
        r = subprocess.run([sys.executable, tool, '--own', self.sdk], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True)
        return r.returncode, r.stdout.strip()

    def test_the_release_the_sdks_compiler_says(self):
        os.makedirs(os.path.join(self.sdk, 'Utl', 'bin'))
        with open(os.path.join(self.sdk, 'Utl', 'bin', 'SHC.EXE'), 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 5.1(Release13)')
        self.assertEqual(self.own(), (0, '5.1r13'))

    def test_an_sdk_with_no_compiler_ends_the_run(self):
        code, said = self.own()
        self.assertNotEqual(code, 0)
        self.assertIn('[ERROR]', said)

    def test_the_template_brings_the_file_with_no_default(self):
        path = os.path.join(os.path.dirname(HERE), 'template', 'compiler_scan.txt')
        self.assertTrue(os.path.exists(path), 'template/compiler_scan.txt')
        said = [l for l in open(path) if l.split('#')[0].split()]
        self.assertEqual(said, [], 'only comments: the repo writes its own defaults')
        self.assertIn('default game <compiler> <release>', open(path).read())


if __name__ == '__main__':
    unittest.main()
