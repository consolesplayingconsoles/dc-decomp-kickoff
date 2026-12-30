"""A repo's default compilers (scripts/tools/common/compiler_scan.py). Which compiler built a game is a fact of that game, so
the repo says it, in compiler_scan.txt beside its ranges, once for the game's own code and once for the library code:

    default game <compiler> <release> [options]
    default sdk <compiler> <release> [options]

Everything no range and no unit header speaks for is compiled with the default of its kind: a decomp whose C files are not
units (one function a file, no address of their own) is built with its game's compiler by these lines alone. Library code
is the C under sdk/ and the addresses sdk.txt lists; it never takes the game's default. No compiler is assumed: a kind the
repo says nothing for ends the run. No game data, no compiler."""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402

FLAGS = ['-cpu=sh4', '-fpu=single', '-size']


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_default')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(text)

    def cfile(self, head=''):
        os.makedirs('src', exist_ok=True)
        with open('src/f.c', 'w') as fp:
            fp.write(head + 'int f(void) { return 0; }\n')
        return 'src/f.c'


class Default(Repo):
    def test_a_repo_that_says_nothing_ends_the_run(self):
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.settled(self.cfile(), FLAGS)
        self.assertIn('the default compiler of the game code is not defined', str(stop.exception.code))
        self.scan('0c010000 0c020000 shc 5.1r13\n')
        with self.assertRaises(SystemExit, msg='ranges alone state no default'):
            compiler_scan.settled(self.cfile(), FLAGS)

    def test_a_file_with_no_address_is_compiled_with_the_repos_default(self):
        self.scan('default game codewarrior r9      # the game\n')
        said = compiler_scan.settled(self.cfile(), FLAGS)
        self.assertEqual((said['compiler'], said['release']), ('codewarrior', 'r9'))
        self.assertEqual(said['flags'], [], "another compiler takes none of SHC's flags")
        self.assertEqual(said['from'], 'compiler_scan.txt line 1', 'and says where it is written')

    def test_the_defaults_options_follow_it(self):
        self.scan('default game codewarrior r11b -inline off\n')
        self.assertEqual(compiler_scan.settled(self.cfile(), FLAGS)['flags'], ['-inline', 'off'])

    def test_a_default_shc_release_is_laid_over_the_builds_flags(self):
        self.scan('default game shc 5.1r13 -speed\n')
        said = compiler_scan.settled(self.cfile(), FLAGS)
        self.assertEqual((said['compiler'], said['release']), ('shc', '5.1r13'))
        self.assertEqual(said['flags'], ['-cpu=sh4', '-fpu=single', '-speed'], '-speed replaces -size, as a range does it')

    def test_an_address_no_range_speaks_for_gets_the_default(self):
        self.scan('default game codewarrior r9\n0c020000 0c030000 shc 5.1r13\n')
        got = compiler_scan.candidates(0x0C010000, None, FLAGS)
        self.assertEqual([(c['compiler'], c['release']) for c in got], [('codewarrior', 'r9')])

    def test_a_range_speaks_before_the_default(self):
        self.scan('default game codewarrior r9\n0c020000 0c030000 shc 5.1r13\n')
        said = compiler_scan.settled(self.cfile('/* @unit 0C020000-0C020040 */\n'), FLAGS)
        self.assertEqual((said['compiler'], said['release'], said['from']), ('shc', '5.1r13', 'compiler_scan.txt line 2'))

    def test_a_unit_header_speaks_before_the_default(self):
        self.scan('default game codewarrior r9\n')
        said = compiler_scan.settled(self.cfile('/* @unit 0C020000-0C020040 @shc 5.1r11 */\n'), FLAGS)
        self.assertEqual((said['compiler'], said['release']), ('shc', '5.1r11'))

    def test_the_ranges_and_hints_are_read_as_before(self):
        self.scan('default game codewarrior r9\ndefault sdk shc 5.1r13\n0c020000 0c030000 shc 5.1r13\nhint 0c020010 seen shc/5.1r13\n')
        self.assertEqual([(s, e) for s, e, _ in compiler_scan.ranges()], [(0x0C020000, 0x0C030000)])
        self.assertEqual(len(compiler_scan.hints()), 1)
        self.assertEqual(compiler_scan.default('game')['release'], 'r9')
        self.assertEqual(compiler_scan.default('sdk')['release'], '5.1r13')

    def test_no_default_line_is_none(self):
        self.assertIsNone(compiler_scan.default('game'))
        self.assertIsNone(compiler_scan.default('sdk'))

    def test_lines_that_cannot_be_read_end_the_run(self):
        for bad, why in (('default game codewarrior r9\ndefault game shc 5.1r13\n', 'two defaults of one kind'),
                         ('default game codewarrior\n', 'no release'), ('default game gcc 3.4\n', 'a compiler that is none of them'),
                         ('default codewarrior r9\n', 'a default that does not say what it is for'),
                         ('default port shc 5.1r13\n', 'a kind that is neither')):
            self.scan(bad)
            with self.assertRaises(SystemExit, msg=why) as stop:
                compiler_scan.settled(self.cfile(), FLAGS)
            self.assertIn('compiler_scan.txt line', str(stop.exception), why)


class Library(Repo):
    """The library code: the C under sdk/ and the addresses sdk.txt lists."""

    def lib(self, head=''):
        os.makedirs('sdk/kamui', exist_ok=True)
        with open('sdk/kamui/k.c', 'w') as fp:
            fp.write(head + 'int k(void) { return 0; }\n')
        return 'sdk/kamui/k.c'

    def test_library_c_never_takes_the_games_default(self):
        self.scan('default game codewarrior r9\n')
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.settled(self.lib(), FLAGS)
        self.assertIn('the default compiler of the sdk code is not defined', str(stop.exception.code))

    def test_library_c_takes_the_sdk_default(self):
        self.scan('default game codewarrior r9\ndefault sdk shc 5.1r13 -speed\n')
        said = compiler_scan.settled(self.lib(), FLAGS)
        self.assertEqual((said['compiler'], said['release'], said['from']), ('shc', '5.1r13', 'compiler_scan.txt line 2'))
        self.assertEqual(said['flags'], ['-cpu=sh4', '-fpu=single', '-speed'])
        self.assertEqual(compiler_scan.settled(self.cfile(), FLAGS)['compiler'], 'codewarrior', "the game's C keeps the game's")

    def test_the_sdk_default_alone_does_not_speak_for_the_game(self):
        self.scan('default sdk shc 5.1r13\n')
        with self.assertRaises(SystemExit):
            compiler_scan.settled(self.cfile(), FLAGS)
        self.assertEqual(compiler_scan.settled(self.lib(), FLAGS)['release'], '5.1r13')

    def test_a_library_path_from_anywhere_is_library(self):
        self.scan('default game codewarrior r9\ndefault sdk shc 5.1r13\n')
        self.lib()
        for path in ('./sdk/kamui/k.c', os.path.join(os.getcwd(), 'sdk', 'kamui', 'k.c')):
            self.assertEqual(compiler_scan.settled(path, FLAGS)['release'], '5.1r13', path)

    def test_an_address_sdk_txt_lists_is_library(self):
        self.scan('default game codewarrior r9\ndefault sdk shc 5.1r13\n')
        with open('sdk.txt', 'w') as fp:
            fp.write('# library code\nrange 8c200000 8c300000 the libraries\nfunc 8c010080 _divls\nhardware 8c210000 8c211000 maple\n')
        kind = lambda a: compiler_scan.candidates(a, None, FLAGS)[0]['compiler']
        self.assertEqual(kind(0x0C200000), 'shc', 'inside a range, in the other mirror')
        self.assertEqual(kind(0x8C010080), 'shc', 'a single library function')
        self.assertEqual(kind(0x0C300000), 'codewarrior', 'a range holds its start and not its end')
        self.assertEqual(kind(0x0C010084), 'codewarrior', 'a func line is that one address')

    def test_a_range_and_a_header_speak_before_the_sdk_default(self):
        self.scan('default sdk shc 5.1r13\n0c200000 0c201000 shc 5.1r11\n')
        self.assertEqual(compiler_scan.settled(self.lib('/* @unit 0C200000-0C200040 */\n'), FLAGS)['release'], '5.1r11')
        self.assertEqual(compiler_scan.settled(self.lib('/* @unit 0C300000-0C300040 @shc 5.0r32 */\n'), FLAGS)['release'], '5.0r32')


if __name__ == '__main__':
    unittest.main()
