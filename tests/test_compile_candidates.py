#!/usr/bin/env python3
"""What a piece of C is compiled with (scripts/tools/common/compiler_scan.py, `candidates` and `merge`).

The build, the comparer and the equivalence check each compile C. They must agree on the compiler release and the flags, so
one place answers: who speaks for the code, and what the flags are once its options are laid over the build's own.

    who        the unit's header, else a range of compiler_scan.txt, else its hints and then the default, else the default
    header     `@shc <release>` names the release; the header's other words are not compiler options
    hints      a hint answers from its address to the end its note names; flags join, releases are tried in the order written
    merge      an option replaces the flag it contradicts; `-extra=a=` values join as bits; two that contradict are refused
    settled    what the build and the check compile with: the header, a range or the default, never a hint
    release    a compiler program says its own release in its text; the compilers of a repo are those found under its SDK
    place      the folder of the compiler to run: the repo's own unless another release is named; one not there is refused
    asked      `compiler_scan.py --unit <file> <flags file> <sdk> <tools>`: that folder and the flags on two lines, for build.sh

Every header, range and hint here is made up. No game data, no compiler. Stdlib only.
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402

DEFAULTS = ['-cpu=sh4', '-fpu=single', '-optimize=1', '-size', '-include=src']
SPEED = ['-cpu=sh4', '-fpu=single', '-optimize=1', '-speed', '-include=src']
MIXED = ['-cpu=sh4', '-fpu=mixed', '-optimize=1', '-size', '-include=src']
TO = '   # to 8c020000: find 3\n'
A = 0x0C010000


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='candidates')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.mkdir('src')

    def unit(self, words=''):
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040%s */\nint f(void) { return 1; }\n' % (' ' + words if words else ''))
        return 'src/u.c'

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as f:
            f.write(text)

    def got(self, cfile=None):
        return [(c['release'], c['flags']) for c in compiler_scan.candidates(A, cfile, DEFAULTS)]


class Who(Repo):
    def test_nothing_said_is_the_default_alone(self):
        self.assertEqual(self.got(self.unit()), [(None, DEFAULTS)], 'the repo\'s compiler and flags, as they are')

    def test_no_file_and_no_scan_is_the_default_alone(self):
        self.assertEqual(self.got(), [(None, DEFAULTS)])

    def test_a_range_is_the_one_candidate(self):
        self.scan('8c010000 8c020000 shc 5.1r08 -speed\n')
        self.assertEqual(self.got(self.unit()), [('5.1r08', SPEED)])

    def test_the_header_wins_over_a_range(self):
        self.scan('8c010000 8c020000 shc 5.1r08 -speed\n')
        self.assertEqual(self.got(self.unit('@shc 5.0r26')), [('5.0r26', DEFAULTS)],
                         'the header\'s release, and not the range\'s option')

    def test_a_header_with_only_an_option_wins_too(self):
        self.scan('8c010000 8c020000 shc 5.1r08\n')
        self.assertEqual(self.got(self.unit('-fpu=mixed')), [(None, MIXED)],
                         'a header that says anything about the compile is the whole answer')

    def test_a_range_wins_over_a_hint(self):
        self.scan('8c010000 8c020000 shc 5.1r08\nhint 8c010000 seen -extra=a=800   # to 8c020000: find 3\n')
        self.assertEqual(self.got(self.unit()), [('5.1r08', DEFAULTS)])

    def test_each_candidate_says_who_spoke(self):
        self.scan('8c010000 8c020000 shc 5.1r08\n')
        self.assertIn('compiler_scan.txt line 1', compiler_scan.candidates(A, None, DEFAULTS)[0]['from'])
        self.assertEqual(compiler_scan.candidates(A, self.unit('@shc 5.0r26'), DEFAULTS)[0]['from'], 'src/u.c')
        os.remove('compiler_scan.txt')
        self.assertEqual(compiler_scan.candidates(A, None, DEFAULTS)[0]['from'], 'default')


class Header(Repo):
    def test_the_other_words_are_not_compiler_options(self):
        got = self.got(self.unit('@data 0C020000-0C020010 @ddata 0C030000-0C030004 +synth16 +egflags @shc 5.1r11 -speed'))
        self.assertEqual(got, [('5.1r11', SPEED)],
                         'the data pieces and the + words are the build\'s; @shc and its release are not passed to the compiler')

    def test_a_header_with_data_pieces_only_says_nothing_about_the_compile(self):
        self.scan('8c010000 8c020000 shc 5.1r08\n')
        self.assertEqual(self.got(self.unit('@data 0C020000-0C020010 +synth16')), [('5.1r08', DEFAULTS)], 'so the range answers')

    def test_shc_without_a_release_is_refused(self):
        with self.assertRaises(SystemExit):
            self.got(self.unit('-speed @shc'))


class Hints(Repo):
    def test_a_flag_hint_is_tried_first_and_the_default_next(self):
        self.scan('hint 8c010000 flags/pools -extra=a=800   # to 8c020000: find 3, against 0\n')
        self.assertEqual(self.got(self.unit()), [(None, DEFAULTS + ['-extra=a=800']), (None, DEFAULTS)])

    def test_two_flag_hints_join(self):
        self.scan('hint 8c010000 flags/pools -extra=a=800' + TO + 'hint 8c00f000 flags/nop -extra=a=400  # to 8c011000: find 1\n')
        self.assertEqual(self.got(self.unit()), [(None, DEFAULTS + ['-extra=a=c00']), (None, DEFAULTS)])

    def test_releases_are_tried_in_the_order_written(self):
        self.scan('hint 8c010000 releases/x shc/5.0r31 shc/5.0r32   # to 8c020000: find 2\n')
        self.assertEqual(self.got(self.unit()), [('5.0r31', DEFAULTS), ('5.0r32', DEFAULTS), (None, DEFAULTS)])

    def test_releases_carry_the_hinted_flags(self):
        self.scan('hint 8c010000 releases/x shc/5.0r31 shc/5.0r32' + TO + 'hint 8c010000 flags/pools -extra=a=800' + TO)
        hinted = DEFAULTS + ['-extra=a=800']
        self.assertEqual(self.got(self.unit()), [('5.0r31', hinted), ('5.0r32', hinted), (None, DEFAULTS)])

    def test_a_family_alone_changes_nothing(self):
        self.scan('hint 8c010000 family/shc shc' + TO + 'hint 8c010000 family/cw codewarrior' + TO)
        self.assertEqual(self.got(self.unit()), [(None, DEFAULTS)], 'a family names no release: compiled as the default')

    def test_a_hint_that_ends_before_the_address_does_not_answer(self):
        self.scan('hint 8c00f000 flags/pools -extra=a=800   # to 8c010000: find 3\n')
        self.assertEqual(self.got(self.unit()), [(None, DEFAULTS)], 'a hint holds its start and not its end')

    def test_a_hint_with_no_end_answers_for_its_address_only(self):
        self.scan('hint 8c00fffc seen-by-eye -extra=a=800   # mine\n')
        self.assertEqual(self.got(self.unit()), [(None, DEFAULTS)])
        self.scan('hint 8c010000 seen-by-eye -extra=a=800   # mine\n')
        self.assertEqual(self.got(self.unit())[0], (None, DEFAULTS + ['-extra=a=800']))


class Settled(Repo):
    def test_a_hint_is_not_an_answer(self):
        self.scan('hint 8c010000 flags/pools -extra=a=800' + TO)
        got = compiler_scan.settled(self.unit(), DEFAULTS)
        self.assertEqual((got['release'], got['flags']), (None, DEFAULTS),
                         'a guess orders what to try; it is not what a unit is built with')

    def test_the_range_around_the_unit_answers(self):
        self.scan('8c010000 8c020000 shc 5.1r04 -speed\n')
        got = compiler_scan.settled(self.unit(), DEFAULTS)
        self.assertEqual((got['release'], got['flags']), ('5.1r04', SPEED), 'the unit starts inside the range')

    def test_the_header_answers_first(self):
        self.scan('8c010000 8c020000 shc 5.1r04 -speed\n')
        got = compiler_scan.settled(self.unit('-fpu=mixed'), DEFAULTS)
        self.assertEqual((got['release'], got['flags']), (None, MIXED))

    def test_a_file_that_is_no_unit_is_the_default(self):
        self.scan('8c010000 8c020000 shc 5.1r04 -speed\n')
        with open('src/g.c', 'w') as f:
            f.write('int f(void) { return 1; }\n')
        got = compiler_scan.settled('src/g.c', DEFAULTS)
        self.assertEqual((got['release'], got['flags']), (None, DEFAULTS), 'no @unit line: no address of its own to look up')


R11 = b'SH SERIES C/C++ Compiler Ver. 5.1(Release11)'
R04 = b'SH SERIES C/C++ Compiler Ver. 5.1(Release04)'


class Sdk(Repo):
    """A made-up SDK: the repo's tools in sdk/bin (release 11), another compiler in sdk/old (release 4)."""
    def setUp(self):
        Repo.setUp(self)
        for folder, says in (('sdk/bin', R11), ('sdk/old', R04)):
            os.makedirs(folder)
            with open(os.path.join(folder, 'SHC.EXE'), 'wb') as f:
                f.write(b'MZ\x00\x01' + says + b'\x00\x02')


class Release(Sdk):
    def test_the_release_is_read_from_the_programs_text(self):
        self.assertEqual(compiler_scan.release_of('sdk/bin/SHC.EXE'), '5.1r11')
        self.assertEqual(compiler_scan.release_of('sdk/old/SHC.EXE'), '5.1r04')
        with open('x.exe', 'wb') as f:
            f.write(b'SH SERIES C Compiler Ver. 5.0(Release10)')
        self.assertEqual(compiler_scan.release_of('x.exe'), '5.0r10')

    def test_a_program_that_does_not_say_has_no_release(self):
        with open('x.exe', 'wb') as f:
            f.write(b'nothing of the kind')
        self.assertIsNone(compiler_scan.release_of('x.exe'))
        self.assertIsNone(compiler_scan.release_of('not-there.exe'))

    def test_the_compilers_of_an_sdk_are_those_found_under_it(self):
        self.assertEqual(sorted(compiler_scan.compilers('sdk')),
                         [('5.1r04', os.path.join('sdk', 'old')), ('5.1r11', os.path.join('sdk', 'bin'))])


class Place(Sdk):
    def test_no_release_named_is_the_repos_own(self):
        self.assertEqual(compiler_scan.place(None, 'sdk', 'sdk/bin'), 'sdk/bin')

    def test_the_release_the_repos_own_says_it_is_is_the_repos_own(self):
        self.assertEqual(compiler_scan.place('5.1r11', 'sdk', 'sdk/bin'), 'sdk/bin')

    def test_another_release_is_found_under_the_sdk(self):
        self.assertEqual(compiler_scan.place('5.1r04', 'sdk', 'sdk/bin'), os.path.join('sdk', 'old'))

    def test_a_release_that_is_not_there_is_refused_with_those_that_are(self):
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.place('5.0r26', 'sdk', 'sdk/bin')
        for word in ('5.0r26', '5.1r04', '5.1r11'):
            self.assertIn(word, str(stop.exception))


class Asked(Sdk):
    TOOL = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common', 'compiler_scan.py')

    def ask(self, cfile):
        import subprocess
        with open('flags.txt', 'w') as f:
            f.write('-cpu=sh4 -fpu=single\n-optimize=1 -size -include=src\n')
        done = subprocess.run([sys.executable, self.TOOL, '--unit', cfile, 'flags.txt', 'sdk', 'sdk/bin'], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        return done.returncode, done.stdout.split('\n')

    def test_a_plain_unit_is_the_repos_compiler_and_the_files_flags(self):
        code, lines = self.ask(self.unit())
        self.assertEqual((code, lines[0], lines[1]), (0, 'sdk/bin', '-cpu=sh4 -fpu=single -optimize=1 -size'),
                         'the flags file\'s -include is the build\'s to write')

    def test_a_release_and_an_option(self):
        code, lines = self.ask(self.unit('@shc 5.1r04 -speed @data 0C020000-0C020010'))
        self.assertEqual((code, lines[0], lines[1]), (0, os.path.join('sdk', 'old'), '-cpu=sh4 -fpu=single -optimize=1 -speed'))

    def test_a_release_that_is_not_there_is_an_error_exit(self):
        code, lines = self.ask(self.unit('@shc 5.0r26'))
        self.assertNotEqual(code, 0)
        self.assertIn('[ERROR]', lines[0])

    def test_two_options_that_contradict_are_an_error_exit(self):
        code, lines = self.ask(self.unit('-speed -size'))
        self.assertNotEqual(code, 0)
        self.assertIn('[ERROR]', lines[0])


class Merge(unittest.TestCase):
    def merged(self, *options):
        return compiler_scan.merge(DEFAULTS, list(options), 'a made-up unit')

    def test_a_value_replaces_the_default_value_in_place(self):
        self.assertEqual(self.merged('-fpu=mixed'), MIXED)

    def test_speed_replaces_size(self):
        self.assertEqual(self.merged('-speed'), SPEED)

    def test_nosize_replaces_size(self):
        self.assertEqual(self.merged('-nosize'), ['-cpu=sh4', '-fpu=single', '-optimize=1', '-nosize', '-include=src'])

    def test_a_new_option_goes_last(self):
        self.assertEqual(self.merged('-noinline'), DEFAULTS + ['-noinline'])

    def test_an_option_already_there_is_not_written_twice(self):
        self.assertEqual(self.merged('-size'), DEFAULTS)

    def test_extra_values_join_as_bits(self):
        self.assertEqual(compiler_scan.merge(DEFAULTS + ['-extra=a=400'], ['-extra=a=800'], 'u'), DEFAULTS + ['-extra=a=c00'])
        self.assertEqual(self.merged('-extra=a=400', '-extra=a=1800'), DEFAULTS + ['-extra=a=1c00'])

    def test_noextra_replaces_extra_from_below(self):
        self.assertEqual(compiler_scan.merge(DEFAULTS + ['-extra=a=400'], ['-noextra'], 'u'), DEFAULTS + ['-noextra'])

    def test_no_and_its_option_replace_each_other(self):
        self.assertEqual(compiler_scan.merge(DEFAULTS + ['-noinline'], ['-inline=10'], 'u'), DEFAULTS + ['-inline=10'])

    def test_includes_and_defines_add_up(self):
        more = ['-include=sdk', '-define=A=1', '-define=B=2']
        self.assertEqual(self.merged(*more), DEFAULTS + more)

    def test_two_options_that_contradict_are_refused_and_named(self):
        pairs = (('-speed', '-size'), ('-fpu=single', '-fpu=double'), ('-noextra', '-extra=a=400'), ('-inline=10', '-noinline'))
        for pair in pairs:
            with self.assertRaises(SystemExit, msg='%s with %s' % pair) as stop:
                self.merged(*pair)
            for word in pair + ('a made-up unit',):
                self.assertIn(word, str(stop.exception), 'the refusal names both options and whose they are')

    def test_the_defaults_are_not_changed(self):
        before = list(DEFAULTS)
        self.merged('-speed', '-fpu=mixed')
        self.assertEqual(DEFAULTS, before)


if __name__ == '__main__':
    unittest.main()
