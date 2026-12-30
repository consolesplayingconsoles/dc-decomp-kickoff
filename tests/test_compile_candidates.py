#!/usr/bin/env python3
"""What a piece of C is compiled with (scripts/tools/common/compiler_scan.py, `candidates` and `merge`).

The build, the comparer and the equivalence check each compile C. They must agree on the compiler release and the flags, so
one place answers: who speaks for the code, and what the flags are once its options are laid over the build's own.

    who        the unit's header, else a range of compiler_scan.txt, else its hints and then the default, else the default
    header     `@shc <release>` names the release; the header's other words are not compiler options
    hints      a hint answers from its address to the end its note names; flags join, releases are tried in the order written
    merge      the build's flags and a unit's options as the compiler takes them: what an option leaves out, what a release
               rejects, the one -extra that counts; two options of a unit that contradict each other are refused
    settled    what the build and the check compile with: the header, a range or the default, never a hint
    release    a compiler program says its own release in its text; the compilers of a repo are those found under its SDK
    place      the folder of the compiler to run: the repo's own unless another release is named; one not there is refused
    root       DC_SDK_ROOT holds every release, each in a folder named after it
    verified   a release of the table is its shc.exe and its passes by their bytes; another that says so is refused
    asked      `compiler_scan.py --unit <file> <flags file> <sdk> <tools>`: that folder and the flags on two lines, for build.sh

Every header, range and hint here is made up. No game data, no compiler. Stdlib only.
"""
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402

DEFAULTS = ['-cpu=sh4', '-fpu=single', '-optimize=1', '-size', '-include=src']
SPEED = ['-cpu=sh4', '-fpu=single', '-optimize=1', '-include=src', '-speed']
MIXED = ['-cpu=sh4', '-optimize=1', '-size', '-include=src']
TO = '   # to 8c020000: find 3\n'
A = 0x0C010000
OWN = '9.9r11'                # the release the repo's default names
SAID = 'default game shc 9.9r11\ndefault sdk shc 9.9r11\n'


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='candidates')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.mkdir('src')
        self.scan('')

    def unit(self, words=''):
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040%s */\nint f(void) { return 1; }\n' % (' ' + words if words else ''))
        return 'src/u.c'

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as f:
            f.write(text + SAID)                    # the repo's two defaults, after the lines of the test

    def got(self, cfile=None):
        return [(c['release'], c['flags']) for c in compiler_scan.candidates(A, cfile, DEFAULTS)]


class Who(Repo):
    def test_nothing_said_is_the_default_alone(self):
        self.assertEqual(self.got(self.unit()), [(OWN, DEFAULTS)], 'the compiler the repo\'s default names, the flags as they are')

    def test_no_file_and_no_scan_is_the_default_alone(self):
        self.assertEqual(self.got(), [(OWN, DEFAULTS)])

    def test_a_range_is_the_one_candidate(self):
        self.scan('8c010000 8c020000 shc 5.1r08 -speed\n')
        self.assertEqual(self.got(self.unit()), [('5.1r08', SPEED)])

    def test_the_header_wins_over_a_range(self):
        self.scan('8c010000 8c020000 shc 5.1r08 -speed\n')
        self.assertEqual(self.got(self.unit('@shc 5.0r26')), [('5.0r26', DEFAULTS)],
                         'the header\'s release, and not the range\'s option')

    def test_a_header_with_only_an_option_wins_too(self):
        self.scan('8c010000 8c020000 shc 5.1r08\n')
        self.assertEqual(self.got(self.unit('-fpu=mixed')), [(OWN, MIXED)],
                         'a header that says anything about the compile is the whole answer')

    def test_a_range_wins_over_a_hint(self):
        self.scan('8c010000 8c020000 shc 5.1r08\nhint 8c010000 seen -extra=a=800   # to 8c020000: find 3\n')
        self.assertEqual(self.got(self.unit()), [('5.1r08', DEFAULTS)])

    def test_each_candidate_says_who_spoke(self):
        self.scan('8c010000 8c020000 shc 5.1r08\n')
        self.assertIn('compiler_scan.txt line 1', compiler_scan.candidates(A, None, DEFAULTS)[0]['from'])
        self.assertEqual(compiler_scan.candidates(A, self.unit('@shc 5.0r26'), DEFAULTS)[0]['from'], 'src/u.c')
        self.scan('')
        self.assertIn('compiler_scan.txt line 1', compiler_scan.candidates(A, None, DEFAULTS)[0]['from'], 'the default\'s line')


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
        self.assertEqual(self.got(self.unit()), [(OWN, DEFAULTS + ['-extra=a=800']), (OWN, DEFAULTS)])

    def test_two_flag_hints_join(self):
        self.scan('hint 8c010000 flags/pools -extra=a=800' + TO + 'hint 8c00f000 flags/nop -extra=a=400  # to 8c011000: find 1\n')
        self.assertEqual(self.got(self.unit()), [(OWN, DEFAULTS + ['-extra=a=c00']), (OWN, DEFAULTS)])

    def test_releases_are_tried_in_the_order_written(self):
        self.scan('hint 8c010000 releases/x shc/5.0r31 shc/5.0r32   # to 8c020000: find 2\n')
        self.assertEqual(self.got(self.unit()), [('5.0r31', DEFAULTS), ('5.0r32', DEFAULTS), (OWN, DEFAULTS)])

    def test_releases_carry_the_hinted_flags(self):
        self.scan('hint 8c010000 releases/x shc/5.0r31 shc/5.0r32' + TO + 'hint 8c010000 flags/pools -extra=a=800' + TO)
        hinted = DEFAULTS + ['-extra=a=800']
        self.assertEqual(self.got(self.unit()), [('5.0r31', hinted), ('5.0r32', hinted), (OWN, DEFAULTS)])

    def test_a_family_alone_changes_nothing(self):
        self.scan('hint 8c010000 family/shc shc' + TO + 'hint 8c010000 family/cw codewarrior' + TO)
        self.assertEqual(self.got(self.unit()), [(OWN, DEFAULTS)], 'a family names no release: compiled as the default')

    def test_a_hint_that_ends_before_the_address_does_not_answer(self):
        self.scan('hint 8c00f000 flags/pools -extra=a=800   # to 8c010000: find 3\n')
        self.assertEqual(self.got(self.unit()), [(OWN, DEFAULTS)], 'a hint holds its start and not its end')

    def test_a_hint_with_no_end_answers_for_its_address_only(self):
        self.scan('hint 8c00fffc seen-by-eye -extra=a=800   # mine\n')
        self.assertEqual(self.got(self.unit()), [(OWN, DEFAULTS)])
        self.scan('hint 8c010000 seen-by-eye -extra=a=800   # mine\n')
        self.assertEqual(self.got(self.unit())[0], (OWN, DEFAULTS + ['-extra=a=800']))


class Settled(Repo):
    def test_a_hint_is_not_an_answer(self):
        self.scan('hint 8c010000 flags/pools -extra=a=800' + TO)
        got = compiler_scan.settled(self.unit(), DEFAULTS)
        self.assertEqual((got['release'], got['flags']), (OWN, DEFAULTS),
                         'a guess orders what to try; it is not what a unit is built with')

    def test_the_range_around_the_unit_answers(self):
        self.scan('8c010000 8c020000 shc 5.1r04 -speed\n')
        got = compiler_scan.settled(self.unit(), DEFAULTS)
        self.assertEqual((got['release'], got['flags']), ('5.1r04', SPEED), 'the unit starts inside the range')

    def test_the_header_answers_first(self):
        self.scan('8c010000 8c020000 shc 5.1r04 -speed\n')
        got = compiler_scan.settled(self.unit('-fpu=mixed'), DEFAULTS)
        self.assertEqual((got['release'], got['flags']), (OWN, MIXED))

    def test_a_file_that_is_no_unit_is_the_default(self):
        self.scan('8c010000 8c020000 shc 5.1r04 -speed\n')
        with open('src/g.c', 'w') as f:
            f.write('int f(void) { return 1; }\n')
        got = compiler_scan.settled('src/g.c', DEFAULTS)
        self.assertEqual((got['release'], got['flags']), (OWN, DEFAULTS), 'it defines no function the game lists: the default')


R11 = b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)'
R04 = b'SH SERIES C/C++ Compiler Ver. 9.9(Release04)'


class Sdk(Repo):
    """A made-up SDK: the repo's tools in sdk/bin, another compiler in sdk/old. Their releases are made up too (9.9), so
    no table of real releases knows them."""
    def setUp(self):
        Repo.setUp(self)
        for folder, says in (('sdk/bin', R11), ('sdk/old', R04)):
            os.makedirs(folder)
            with open(os.path.join(folder, 'SHC.EXE'), 'wb') as f:
                f.write(b'MZ\x00\x01' + says + b'\x00\x02')


class Release(Sdk):
    def test_the_release_is_read_from_the_programs_text(self):
        self.assertEqual(compiler_scan.release_of('sdk/bin/SHC.EXE'), '9.9r11')
        self.assertEqual(compiler_scan.release_of('sdk/old/SHC.EXE'), '9.9r04')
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
                         [('9.9r04', os.path.join('sdk', 'old')), ('9.9r11', os.path.join('sdk', 'bin'))])


class Place(Sdk):
    def test_no_release_named_is_the_repos_own(self):
        self.assertEqual(compiler_scan.place(None, 'sdk', 'sdk/bin'), 'sdk/bin')

    def test_the_release_the_repos_own_says_it_is_is_the_repos_own(self):
        self.assertEqual(compiler_scan.place('9.9r11', 'sdk', 'sdk/bin'), 'sdk/bin')

    def test_another_release_is_found_under_the_sdk(self):
        self.assertEqual(compiler_scan.place('9.9r04', 'sdk', 'sdk/bin'), os.path.join('sdk', 'old'))

    def test_a_release_that_is_not_there_is_refused_with_those_that_are(self):
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.place('5.0r26', 'sdk', 'sdk/bin')
        for word in ('5.0r26', '9.9r04', '9.9r11'):
            self.assertIn(word, str(stop.exception))


class Root(Sdk):
    """DC_SDK_ROOT: one folder that holds every release, each in a folder named after it."""
    def release(self, folder, says=b'SH SERIES C/C++ Compiler Ver. 9.9(Release26)'):
        os.makedirs(folder)
        with open(os.path.join(folder, 'shc.exe'), 'wb') as f:
            f.write(says)

    def test_a_release_is_found_in_its_named_folder(self):
        for name in ('shc-v9.9r26', 'shc-v9.9r26-dl', 'katana-r9-shc-v9.9r26'):
            shutil.rmtree('all', True)
            self.release(os.path.join('all', name, 'bin'))
            self.assertEqual(compiler_scan.place('9.9r26', 'sdk', 'sdk/bin', 'all'), os.path.join('all', name, 'bin'))

    def test_the_folder_is_read_from_the_environment_or_the_env_file(self):
        self.release(os.path.join('all', 'shc-v9.9r26', 'bin'))
        was = os.environ.pop('DC_SDK_ROOT', None)
        self.addCleanup(lambda: os.environ.__setitem__('DC_SDK_ROOT', was) if was is not None else os.environ.pop('DC_SDK_ROOT', None))
        with open('.env', 'w') as f:
            f.write('SDK_PATH="x"\nDC_SDK_ROOT="all"\n')
        self.assertEqual(compiler_scan.place('9.9r26', 'sdk', 'sdk/bin'), os.path.join('all', 'shc-v9.9r26', 'bin'))
        os.environ['DC_SDK_ROOT'] = 'elsewhere'
        with self.assertRaises(SystemExit, msg='the environment wins over the file'):
            compiler_scan.place('9.9r26', 'sdk', 'sdk/bin')

    def test_a_folder_named_for_a_release_that_holds_another_is_not_it(self):
        self.release(os.path.join('all', 'shc-v9.9r26', 'bin'), b'SH SERIES C/C++ Compiler Ver. 9.9(Release27)')
        with self.assertRaises(SystemExit):
            compiler_scan.place('9.9r26', 'sdk', 'sdk/bin', 'all')


class Verified(Sdk):
    """A release of the table is its shc.exe and its passes, by their bytes."""
    def setUp(self):
        Sdk.setUp(self)
        for name in compiler_scan.PASSES:
            with open(os.path.join('sdk', 'old', name + '.exe'), 'wb') as f:
                f.write(b'pass ' + name.encode())
        was = dict(compiler_scan.RELEASES)
        self.addCleanup(lambda: (compiler_scan.RELEASES.clear(), compiler_scan.RELEASES.update(was)))
        compiler_scan.RELEASES['9.9r04'] = ('made up', compiler_scan._sha('sdk/old/SHC.EXE'),
                                            compiler_scan.passes_digest('sdk/old', '9.9r04'), (), ())

    def test_the_tables_releases_are_the_eleven(self):
        self.assertEqual(sorted(r for r in compiler_scan.RELEASES if not r.startswith('9.9')),
                         ['5.0r10', '5.0r26', '5.0r28', '5.0r31', '5.0r32', '5.1r01', '5.1r03', '5.1r04', '5.1r08', '5.1r11', '5.1r13'])

    def test_the_releases_own_bytes_are_taken(self):
        self.assertEqual(compiler_scan.place('9.9r04', 'sdk', 'sdk/bin'), os.path.join('sdk', 'old'))

    def test_another_shc_exe_that_says_the_release_is_refused(self):
        with open('sdk/old/SHC.EXE', 'ab') as f:
            f.write(b'patched')
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.place('9.9r04', 'sdk', 'sdk/bin')
        self.assertIn('shc.exe', str(stop.exception).lower())

    def test_a_pass_of_another_release_beside_it_is_refused(self):
        with open('sdk/old/shcgen.exe', 'wb') as f:
            f.write(b'the code generator of another release')
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.place('9.9r04', 'sdk', 'sdk/bin')
        self.assertIn('passes', str(stop.exception))

    def test_a_release_the_table_does_not_have_is_taken_at_its_word(self):
        self.assertEqual(compiler_scan.place('9.9r11', 'sdk', 'sdk/old'), os.path.join('sdk', 'bin'))


class Table(Sdk):
    """What is known of each release is data: a table beside the script, one row per release."""
    def table(self, *rows):
        with open('t.tsv', 'w') as f:
            f.write('# release\tversion text\tshc.exe\tpasses\twithout\trejects\n' + ''.join('\t'.join(r) + '\n' for r in rows))
        return compiler_scan.releases('t.tsv')

    def test_a_row_is_a_release(self):
        got = self.table(('9.9r04', 'Ver. 9.9(Release04)', 'aa', 'bb', '-', '-'))
        self.assertEqual(got, {'9.9r04': ('Ver. 9.9(Release04)', 'aa', 'bb', (), ())})

    def test_a_row_names_the_passes_the_release_ships_without_and_the_options_it_rejects(self):
        got = self.table(('9.9r10', 'text', 'aa', 'bb', 'shcpp,shcprep', '-round=nearest,-x'))
        self.assertEqual(got['9.9r10'][3:], (('shcpp', 'shcprep'), ('-round=nearest', '-x')))

    def test_the_table_beside_the_script_is_the_one_read(self):
        path = os.path.join(os.path.dirname(compiler_scan.__file__), 'shc-releases.tsv')
        self.assertEqual(compiler_scan.releases(path), compiler_scan.RELEASES)

    def test_the_script_holds_no_release_of_its_own(self):
        with open(compiler_scan.__file__.replace('.pyc', '.py')) as f:
            text = f.read()
        self.assertIsNone(re.search(r"[0-9a-f]{64}", text), 'a checksum belongs in the table')
        self.assertNotIn("'5.0r10'", text, 'what one release does belongs in its row')

    def test_an_option_a_release_rejects_is_left_out(self):
        compiler_scan.RELEASES['9.9r04'] = ('made up', 'aa', 'bb', (), ('-optimize=1',))
        self.addCleanup(compiler_scan.RELEASES.pop, '9.9r04')
        self.assertEqual(compiler_scan.merge(DEFAULTS, [], 'u', release='9.9r04'), [f for f in DEFAULTS if f != '-optimize=1'])

    def test_a_rejected_name_ending_in_equals_leaves_out_every_value_of_it(self):
        compiler_scan.RELEASES['9.9r04'] = ('made up', 'aa', 'bb', (), ('-fpu=',))
        self.addCleanup(compiler_scan.RELEASES.pop, '9.9r04')
        self.assertEqual(compiler_scan.merge(DEFAULTS, ['-fpu=double'], 'u', release='9.9r04'),
                         [f for f in DEFAULTS if f != '-fpu=single'], 'the build\'s value and the unit\'s are both left out')

    def test_release_5_0r10_takes_no_fpu_and_no_round_option(self):
        got = compiler_scan.merge(['-cpu=sh4', '-fpu=single', '-round=nearest', '-size'], ['-round=zero'], 'u', release='5.0r10')
        self.assertEqual(got, ['-cpu=sh4', '-size'])

    def test_a_pass_a_release_ships_without_is_not_asked_of_it(self):
        compiler_scan.RELEASES['9.9r04'] = ('made up', 'aa', 'bb', ('shcpp',), ())
        self.addCleanup(compiler_scan.RELEASES.pop, '9.9r04')
        for name in compiler_scan.PASSES:
            with open(os.path.join('sdk', 'old', name + '.exe'), 'wb') as f:
                f.write(b'pass')
        whole = compiler_scan.passes_digest('sdk/old', '9.9r04')
        os.remove('sdk/old/shcpp.exe')
        self.assertEqual(compiler_scan.passes_digest('sdk/old', '9.9r04'), whole)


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
        code, lines = self.ask(self.unit('@shc 9.9r04 -speed @data 0C020000-0C020010'))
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
    def merged(self, *options, **more):
        return compiler_scan.merge(DEFAULTS, list(options), 'a made-up unit', **more)

    def test_speed_leaves_size_out(self):
        self.assertEqual(self.merged('-speed'), SPEED)

    def test_nosize_leaves_size_out_and_is_not_passed(self):
        self.assertEqual(self.merged('-nosize'), ['-cpu=sh4', '-fpu=single', '-optimize=1', '-include=src'],
                         'the compiler has no -nosize: the word means no -size')

    def test_fpu_mixed_leaves_fpu_single_out_and_is_not_passed(self):
        self.assertEqual(self.merged('-fpu=mixed'), MIXED, 'mixed is the compiler\'s own mode with no -fpu option')

    def test_another_value_goes_after_the_builds_and_the_last_counts(self):
        self.assertEqual(self.merged('-fpu=double'), DEFAULTS + ['-fpu=double'], 'the compiler takes the last one')
        self.assertEqual(self.merged('-optimize=0'), DEFAULTS + ['-optimize=0'])

    def test_a_new_option_goes_last(self):
        self.assertEqual(self.merged('-noinline'), DEFAULTS + ['-noinline'])

    def test_an_option_already_there_is_not_written_twice(self):
        self.assertEqual(self.merged('-size'), DEFAULTS)

    def test_round_zero_leaves_round_nearest_out(self):
        got = compiler_scan.merge(DEFAULTS + ['-round=nearest'], ['-round=zero'], 'u')
        self.assertEqual(got, DEFAULTS + ['-round=zero'])

    def test_cpu_sh3_leaves_out_what_only_the_sh4_takes(self):
        got = compiler_scan.merge(['-cpu=sh4', '-fpu=single', '-division=cpu', '-round=nearest', '-size'], ['-cpu=sh3'], 'u')
        self.assertEqual(got, ['-size', '-cpu=sh3'])

    def test_release_5_0r10_does_not_take_round_nearest(self):
        got = compiler_scan.merge(['-cpu=sh4', '-round=nearest'], [], 'u', release='5.0r10')
        self.assertEqual(got, ['-cpu=sh4'])
        self.assertEqual(compiler_scan.merge(['-cpu=sh4', '-round=nearest'], [], 'u', release='5.1r04'), ['-cpu=sh4', '-round=nearest'])

    def test_the_units_extra_is_the_one_that_counts(self):
        self.assertEqual(compiler_scan.merge(DEFAULTS + ['-extra=a=800'], ['-extra=a=400'], 'u'), DEFAULTS + ['-extra=a=400'],
                         'the compiler keeps only the last -extra: a unit that wants both bits writes a=c00')

    def test_noextra_leaves_every_extra_out_and_is_not_passed(self):
        self.assertEqual(compiler_scan.merge(DEFAULTS + ['-extra=a=400'], ['-noextra'], 'u'), DEFAULTS)

    def test_includes_and_defines_add_up(self):
        more = ['-include=sdk', '-define=A=1', '-define=B=2']
        self.assertEqual(self.merged(*more), DEFAULTS + more)

    def test_two_options_of_a_unit_that_contradict_are_refused_and_named(self):
        pairs = (('-speed', '-size'), ('-fpu=single', '-fpu=double'), ('-noextra', '-extra=a=400'), ('-inline=10', '-noinline'),
                 ('-extra=a=400', '-extra=a=800'))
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
