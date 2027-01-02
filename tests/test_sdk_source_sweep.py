#!/usr/bin/env python3
"""The sweep of scripts/tools/1-2-baseline/sdk_source.py (`--sweep`): the SDK's own source is compiled under every release
that can have built the game, and the releases are told apart by how many of a source file's functions each reproduces.
The source is the library's original C, so the count is a fair measure of which compiler built that library.
No game data, no compiler. Stdlib only.

    candidates   the releases tried: those of the table, none built after the game's date
    hinted       and, where the rules left hints in the library's code, only the releases those hints name
    tried        while a release is tried it stands in for the repo's default for library code; a range still wins
    told         the count of each release, and the source files where the releases do not agree
    hints        a source file the releases tell apart gives one hint line at its first function, naming the releases
                 that reproduce the most of it; a file they all reproduce alike gives none
    written      the hint lines replace those of an earlier sweep in compiler_scan.txt; every other line stays
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path[:0] = [os.path.join(TOOLS, '5-generated'), TOOLS]
import toolpath  # noqa: E402,F401
import compiler_scan  # noqa: E402
import sdk_source  # noqa: E402

BUILT = {'old': '1999-03-01', 'mid': '1999-07-01', 'new': '2000-06-01'}      # made-up releases; 'plain' has no build date
ORDER = ['old', 'mid', 'new', 'plain']

# what each release reproduced: {release: {function: source file}}
FOUND = {'old': {'a1': 'a.c', 'b1': 'b.c'},
         'mid': {'a1': 'a.c', 'a2': 'a.c', 'b1': 'b.c'},
         'plain': {'a1': 'a.c', 'a2': 'a.c', 'b1': 'b.c'}}


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='sdk_sweep')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        self.addCleanup(setattr, sdk_source, 'TRY', None)

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(text)


class Candidates(unittest.TestCase):
    def test_with_no_date_every_release_is_tried(self):
        self.assertEqual(sdk_source.candidates(None, ORDER, BUILT), ORDER)

    def test_a_release_built_after_the_games_date_is_not_tried(self):
        self.assertEqual(sdk_source.candidates('2000-01-20', ORDER, BUILT), ['old', 'mid', 'plain'])

    def test_a_release_with_no_build_date_is_tried(self):
        self.assertIn('plain', sdk_source.candidates('1998-01-01', ORDER, BUILT), 'nothing is known against it')


class Hinted(Repo):
    def test_only_the_releases_the_hints_name_are_tried(self):
        self.assertEqual(sdk_source.candidates('2000-01-20', ORDER, BUILT, {'mid', 'new'}), ['mid'])

    def test_with_no_release_named_the_date_alone_decides(self):
        self.assertEqual(sdk_source.candidates('2000-01-20', ORDER, BUILT, set()), ['old', 'mid', 'plain'])

    def test_the_releases_named_are_those_of_the_hints_in_library_code(self):
        with open('sdk.txt', 'w') as fp:
            fp.write('range 8c030000 8c040000 library\n')
        self.scan('default sdk shc 5.1r08\nhint 8c020000 float-from-pool shc/5.0r32    # game code\n'
                  'hint 8c030010 float-built shc/5.1r03 shc/5.1r04    # library\nhint 8c030020 macl-saved -macsave=1    # an option\n')
        self.assertEqual(sdk_source.hinted(), {'5.1r03', '5.1r04'})

    def test_with_no_hint_in_library_code_no_release_is_named(self):
        self.scan('default sdk shc 5.1r08\nhint 8c020000 float-built shc/5.1r03\n')
        self.assertEqual(sdk_source.hinted(), set())


class Tried(Repo):
    def test_the_release_tried_stands_in_for_the_default(self):
        self.scan('default sdk shc 5.0r32 -speed\n')
        sdk_source.TRY = '5.1r03'
        compiler, release, flags = sdk_source.compiler_of(0x8C020000)
        self.assertEqual((compiler, release), ('shc', '5.1r03'))
        self.assertIn('-speed', flags, "the default's options stay")

    def test_a_range_still_wins_over_the_release_tried(self):
        self.scan('default sdk shc 5.0r32\n8c020000 8c030000 shc 5.1r04\n')
        sdk_source.TRY = '5.1r03'
        self.assertEqual(sdk_source.compiler_of(0x8C020010)[1], '5.1r04')
        self.assertEqual(sdk_source.compiler_of(0x8C040000)[1], '5.1r03')

    def test_with_no_release_tried_the_default_is_as_it_was(self):
        self.scan('default sdk shc 5.0r32\n')
        self.assertEqual(sdk_source.compiler_of(0x8C020000)[1], '5.0r32')


class Told(unittest.TestCase):
    def test_the_count_of_each_release(self):
        counts, _ = sdk_source.told(FOUND)
        self.assertEqual(counts, {'old': 2, 'mid': 3, 'plain': 3})

    def test_a_file_the_releases_do_not_agree_on_is_listed_with_each_count(self):
        _, apart = sdk_source.told(FOUND)
        self.assertEqual(apart, [('a.c', {'old': 1, 'mid': 2, 'plain': 2})])

    def test_a_file_every_release_reproduces_alike_is_not_listed(self):
        _, apart = sdk_source.told(FOUND)
        self.assertNotIn('b.c', [f for f, _ in apart])

    def test_the_same_count_of_other_functions_is_not_agreement(self):
        found = {'old': {'a1': 'a.c'}, 'mid': {'a2': 'a.c'}}
        _, apart = sdk_source.told(found)
        self.assertEqual(apart, [('a.c', {'old': 1, 'mid': 1})])


class Hints(Repo):
    FIRST = {'a.c': 0x8C020000, 'b.c': 0x8C030000}

    def test_a_file_told_apart_gives_one_hint_naming_the_releases_that_reproduce_most(self):
        lines = sdk_source.sweep_hints(FOUND, self.FIRST)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith('hint 8c020000 sdk-source shc/mid shc/plain '), lines[0])
        self.assertIn('a.c', lines[0])
        self.assertIn('old 1', lines[0], 'the count of the release that reproduces less is in the note')

    def test_releases_that_agree_everywhere_give_no_hint(self):
        same = {'old': {'b1': 'b.c'}, 'mid': {'b1': 'b.c'}}
        self.assertEqual(sdk_source.sweep_hints(same, self.FIRST), [])

    def test_the_hint_is_one_compiler_scan_reads(self):
        found = {'5.1r03': {'a1': 'a.c'}, '5.1r04': {'a1': 'a.c', 'a2': 'a.c'}}
        self.scan(''.join(line + '\n' for line in sdk_source.sweep_hints(found, self.FIRST)))
        hints = compiler_scan.hints()
        self.assertEqual(len(hints), 1)
        self.assertEqual(hints[0][1]['options'], ['shc/5.1r04'])

    def test_written_hints_replace_those_of_an_earlier_sweep_and_keep_the_rest(self):
        self.scan('dated 2000-01-20\ndefault sdk shc 5.1r08\nhint 8c020000 sdk-source shc/5.1r03    # a.c: old\n'
                  'hint 8c050000 float-built shc/5.1r08    # to 8c050010: find 1, against 0\n')
        found = {'5.1r03': {'a1': 'a.c'}, '5.1r04': {'a1': 'a.c', 'a2': 'a.c'}}
        self.assertEqual(sdk_source.write_sweep(sdk_source.sweep_hints(found, self.FIRST)), 1)
        with open('compiler_scan.txt') as fp:
            text = fp.read()
        self.assertIn('dated 2000-01-20\n', text)
        self.assertIn('default sdk shc 5.1r08\n', text)
        self.assertIn('hint 8c050000 float-built', text, "another tool's hint stays")
        self.assertNotIn('a.c: old', text, "the earlier sweep's hint is replaced")
        self.assertEqual(text.count('sdk-source'), 1)


class Names(unittest.TestCase):
    def test_the_comparison_of_a_sweep_does_not_take_the_place_of_the_container_run(self):
        """The module has one function that runs a command in the container (run) and one that does the whole comparison
        (compare): the second under the name of the first leaves every compile without its container."""
        import inspect
        self.assertEqual(list(inspect.signature(sdk_source.run).parameters)[:2], ['sdk', 'cmd'])
        self.assertEqual(list(inspect.signature(sdk_source.compare).parameters), ['argv', 'write'])


if __name__ == '__main__':
    unittest.main()
