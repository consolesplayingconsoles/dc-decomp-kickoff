#!/usr/bin/env python3
"""A compiler cannot have built a game it is younger than (scripts/tools/common/compiler_scan.py and
scripts/tools/1-2-baseline/compiler_rules.py). A library can be in a game before the SDK that brings it is out, so a
library's date rules nothing out; a compiler is another company's product and has to exist before it compiles anything.

The repo states the game's date, one line of compiler_scan.txt: `dated <YYYY-MM-DD>`. Each release has the day it was
built (the `built` column of shc-releases.tsv). Only the impossible is removed: a release built after that date. The
rest is shown with its dates and left to the reader. A repo that states no date, and a release with no build date, are
as they were. Every date, rule and piece of code here is made up. No game data, no compiler. Stdlib only.

    table      every release of the table has its build date
    dated      the line is read; a repo without it has no date; a line that is no date is refused
    refused    a default or a range naming a release built after the date ends the run, with both dates
    stands     an earlier release, a release with no build date, and any release in a repo with no date
    engine     a later release is left out of what a rule says; a rule left with no release is reported as
               contradicted and is not written as a hint; the dates are printed beside what the rules say
"""
import os
import re
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402
import compiler_rules  # noqa: E402

BUILT = {'old': '1999-03-01', 'new': '2000-06-01'}      # two made-up releases; `plain` has no build date
GAME = '2000-01-20'
RULE = '''find     60?3 0009
over     0x100
says     %s
from     a made-up game
'''


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_dates')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        patch = mock.patch.object(compiler_scan, 'BUILT', BUILT, create=True)
        patch.start()
        self.addCleanup(patch.stop)

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(text)

    def refused(self, call):
        with self.assertRaises(SystemExit) as stop:
            call()
        return str(stop.exception)


class Table(unittest.TestCase):
    def test_every_release_has_its_build_date(self):
        for release in compiler_scan.RELEASES:
            self.assertRegex(compiler_scan.BUILT.get(release, ''), r'^\d{4}-\d{2}-\d{2}$',
                             'the day %s was built, as YYYY-MM-DD' % release)

    def test_a_later_release_was_built_later(self):
        self.assertLess(compiler_scan.BUILT['5.0r10'], compiler_scan.BUILT['5.1r13'], 'the dates order as the releases do')


class Dated(Repo):
    def test_a_repo_that_says_nothing_has_no_date(self):
        self.scan('default game shc new\n')
        self.assertIsNone(compiler_scan.dated(), 'no dated line: no date')

    def test_no_file_no_date(self):
        self.assertIsNone(compiler_scan.dated(), 'no compiler_scan.txt: no date')

    def test_the_line_is_read(self):
        self.scan('dated %s    # the disc header\ndefault game shc old\n' % GAME)
        self.assertEqual(compiler_scan.dated(), GAME, 'the date the repo states')

    def test_a_line_that_is_no_date_is_refused(self):
        self.scan('dated January\n')
        self.assertIn('YYYY-MM-DD', self.refused(compiler_scan.dated), 'the refusal says how a date is written')

    def test_a_second_date_is_refused(self):
        self.scan('dated %s\ndated 1999-12-03\n' % GAME)
        self.assertIn('line 2', self.refused(compiler_scan.dated), 'a game has one date: the second line is named')

    def test_the_other_lines_are_still_read(self):
        self.scan('dated %s\ndefault game shc old\n8c010000 8c020000 shc plain\n' % GAME)
        self.assertEqual(compiler_scan.default('game')['release'], 'old', 'the default beside the date')
        self.assertEqual(len(compiler_scan.ranges()), 1, 'the range beside the date')


class Refused(Repo):
    def test_a_default_built_after_the_date(self):
        self.scan('dated %s\ndefault game shc new\n' % GAME)
        said = self.refused(lambda: compiler_scan.default('game'))
        for part in ('line 2', 'new', BUILT['new'], GAME):
            self.assertIn(part, said, 'the refusal names the line, the release and both dates')

    def test_a_range_built_after_the_date(self):
        self.scan('8c010000 8c020000 shc new\ndated %s\n' % GAME)
        said = self.refused(compiler_scan.ranges)
        for part in ('line 1', 'new', BUILT['new'], GAME):
            self.assertIn(part, said, 'the refusal names the line, the release and both dates')


class Stands(Repo):
    def test_a_release_built_before_the_date(self):
        self.scan('dated %s\ndefault game shc old\n' % GAME)
        self.assertEqual(compiler_scan.default('game')['release'], 'old', 'an earlier release is the repo\'s to name')

    def test_a_release_built_on_the_date(self):
        self.scan('dated %s\ndefault game shc old\n' % BUILT['old'])
        self.assertEqual(compiler_scan.default('game')['release'], 'old', 'only a release built after the date is out')

    def test_a_release_with_no_build_date(self):
        self.scan('dated %s\ndefault game shc plain\n8c010000 8c020000 codewarrior r9\n' % GAME)
        self.assertEqual(compiler_scan.default('game')['release'], 'plain', 'nothing is known against it')
        self.assertEqual(len(compiler_scan.ranges()), 1, 'a compiler the table has no date for stands')

    def test_a_repo_with_no_date(self):
        self.scan('default game shc new\n')
        self.assertEqual(compiler_scan.default('game')['release'], 'new', 'no date stated: as it was')


class Engine(Repo):
    def setUp(self):
        super().setUp()
        with open('BASE', 'w') as f:
            f.write('8c010000\n')
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(struct.pack('<6H', 0x6043, 0x0009, 0x6043, 0x0009, 0x000B, 0x0009))
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 12 f\n')

    def rules(self, says):
        os.makedirs('rules/releases', exist_ok=True)
        with open('rules/releases/made-up.rule', 'w') as f:
            f.write(RULE % says)
        return compiler_rules.load('rules')

    def stretch(self, lines):
        return next(line for line in lines if line.startswith('8c010000-'))

    def test_a_later_release_is_left_out_of_the_candidates(self):
        self.scan('dated %s\n' % GAME)
        line = self.stretch(compiler_rules.report(self.rules('shc/old shc/new')))
        self.assertIn('shc/old', line, 'the release built before the date stays a candidate')
        self.assertNotIn('shc/new', line, 'the release built after the date is not one')

    def test_a_flag_beside_a_later_release_stays(self):
        self.scan('dated %s\n' % GAME)
        line = self.stretch(compiler_rules.report(self.rules('-x=1 shc/old shc/new')))
        self.assertIn('-x=1 shc/old', line, 'what the rule says of the options is not about the date')

    def test_a_rule_left_with_no_release_is_contradicted(self):
        self.scan('dated %s\n' % GAME)
        line = self.stretch(compiler_rules.report(self.rules('shc/new')))
        for part in ('contradicted', 'shc/new', BUILT['new'], GAME):
            self.assertIn(part, line, 'the stretch is reported with the release and both dates')

    def test_a_contradicted_rule_writes_no_hint(self):
        self.scan('dated %s\n' % GAME)
        self.assertEqual(compiler_rules.write_hints(self.rules('shc/new')), 0, 'no hint for a release that cannot be')
        self.assertEqual(compiler_scan.hints(), [], 'nothing is put in compiler_scan.txt for it')
        self.assertEqual(compiler_scan.dated(), GAME, 'the date stays in the file')

    def test_a_hint_names_only_the_releases_that_can_be(self):
        self.scan('dated %s\n' % GAME)
        compiler_rules.write_hints(self.rules('shc/old shc/new'))
        (_, hint), = compiler_scan.hints()
        self.assertEqual(hint['options'], ['shc/old'], 'the later release is not written as a candidate')

    def test_the_dates_are_printed(self):
        self.scan('dated %s\n' % GAME)
        lines = compiler_rules.report(self.rules('shc/old shc/new shc/plain'))
        dates = '\n'.join(line for line in lines if not re.match(r'[0-9a-f]{8}-', line))
        for part in (GAME, 'shc/old', BUILT['old'], 'shc/new', BUILT['new']):
            self.assertIn(part, dates, 'the game\'s date and the build date of each release a rule named')
        self.assertIn('shc/plain', dates, 'a release with no build date is named as such')

    def test_a_repo_with_no_date_is_as_it_was(self):
        lines = compiler_rules.report(self.rules('shc/old shc/new'))
        self.assertEqual(len(lines), 1, 'one line for the stretch and nothing about dates')
        self.assertIn('shc/old shc/new', lines[0], 'every release the rule names')
        self.assertEqual(compiler_rules.write_hints(self.rules('shc/new')), 1, 'and its hints are written')


if __name__ == '__main__':
    unittest.main()
