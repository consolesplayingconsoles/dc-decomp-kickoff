#!/usr/bin/env python3
"""What a compiler rule can know that is not a candidate list (scripts/tools/1-2-baseline/compiler_rules.py).

Some knowledge is negative: a thing in the game shows that certain releases cannot have built it, and says nothing for
any other. Written as candidates it would name releases nobody looked at. And some knowledge is not in a stretch of
instructions: a function by its name, which speaks for the whole game. Every rule, name and piece of code here is made
up. No game data, no compiler. Stdlib only.

    includes   the key for what the code can have been built with; `says` is still read as the same key
    excludes   the key for what cannot have built it: releases only; a rule has one of the two
    named      the probe that finds a function by its name
    game       the scope that decides once for all of the game's code
    own code   what a rule over the game excludes is not taken from library code (sdk.txt)
    acts       an excluded release is left out of what the other rules include there, in the lines and in the hints;
               a rule left with no release is reported as contradicted by the rule that excludes it and writes no hint
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402
import compiler_rules  # noqa: E402

WORDS = '''find     60?3 0009
over     0x100
%s
from     a made-up game
'''
NAMED = '''find     probe named lib_new
over     game
excludes %s
from     a made-up game
'''


class Keys(unittest.TestCase):
    def refused(self, text):
        with self.assertRaises(SystemExit) as stop:
            compiler_rules.parse(text, 'made-up')
        return str(stop.exception)

    def test_includes_is_read(self):
        rule = compiler_rules.parse(WORDS % 'includes shc/a shc/b', 'made-up')
        self.assertEqual(compiler_rules.included(rule), ['shc/a', 'shc/b'], 'what the rule includes')

    def test_says_is_read_as_includes(self):
        rule = compiler_rules.parse(WORDS % 'says     shc/a -x=1', 'made-up')
        self.assertEqual(compiler_rules.included(rule), ['shc/a', '-x=1'], 'the older spelling gives the same rule')

    def test_both_spellings_in_one_rule_are_refused(self):
        self.assertIn('includes', self.refused(WORDS % 'says shc/a\nincludes shc/b'))

    def test_excludes_is_read(self):
        rule = compiler_rules.parse(WORDS % 'excludes shc/a shc/b', 'made-up')
        self.assertEqual(rule['excludes'], ['shc/a', 'shc/b'], 'the releases that cannot be')
        self.assertEqual(compiler_rules.included(rule), [], 'and it includes nothing')

    def test_excludes_takes_releases_only(self):
        for bad in ('-x=1', 'shc'):
            self.assertIn('excludes', self.refused(WORDS % ('excludes ' + bad)), '%s is no release to exclude' % bad)

    def test_a_rule_with_both_is_refused(self):
        self.assertIn('excludes', self.refused(WORDS % 'includes shc/a\nexcludes shc/b'))

    def test_a_rule_with_neither_is_refused(self):
        self.assertIn('includes', self.refused(WORDS % ''))

    def test_over_game_is_read(self):
        self.assertEqual(compiler_rules.parse(NAMED % 'shc/a', 'made-up')['over'], 'game')

    def test_the_named_probe_takes_names(self):
        rule = compiler_rules.parse(NAMED % 'shc/a', 'made-up')
        self.assertEqual(rule['find'][0], {'probe': 'named', 'args': ['lib_new']})


class Repo(unittest.TestCase):
    """Three functions: `f` and `g` show the words of WORDS, `lib_new` is only a name."""
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_excludes')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        with open('BASE', 'w') as f:
            f.write('8c010000\n')
        show = (0x6043, 0x0009, 0x000B, 0x0009)
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(struct.pack('<8H', *show + show) + b'\0' * 0x1F0 + struct.pack('<2H', 0x000B, 0x0009))
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 8 f\nF 8c010008 8 g\nF 8c010200 4 lib_new\n')

    def rules(self, words, named=None, name='lib_new'):
        os.makedirs('rules/releases', exist_ok=True)
        with open('rules/releases/words.rule', 'w') as f:
            f.write(WORDS % words)
        if named:
            with open('rules/releases/named.rule', 'w') as f:
                f.write((NAMED % named).replace('lib_new', name))
        return compiler_rules.load('rules')

    def line(self, lines, rule):
        return next(x for x in lines if ('releases/' + rule) in x)


class Named(Repo):
    def test_a_function_of_that_name_is_found(self):
        found = compiler_rules.report(self.rules('includes shc/a', 'shc/b'))
        self.assertIn('find 1', self.line(found, 'named'), 'the one function with the name')

    def test_no_function_of_that_name_decides_nothing(self):
        found = compiler_rules.report(self.rules('includes shc/a', 'shc/b', name='lib_other'))
        self.assertEqual([x for x in found if 'releases/named' in x], [], 'the rule is silent')


class Game(Repo):
    def test_the_stretch_is_all_of_the_games_code(self):
        line = self.line(compiler_rules.report(self.rules('includes shc/a', 'shc/b')), 'named')
        self.assertTrue(line.startswith('8c010000-8c010204'), 'from the first function to the end of the last: ' + line)

    def test_its_line_says_what_it_excludes(self):
        line = self.line(compiler_rules.report(self.rules('includes shc/a', 'shc/b shc/c')), 'named')
        self.assertIn('excludes shc/b shc/c', line)


class Acts(Repo):
    def test_an_excluded_release_is_left_out_of_what_another_rule_includes(self):
        line = self.line(compiler_rules.report(self.rules('includes shc/a shc/b', 'shc/b')), 'words')
        self.assertIn('shc/a', line, 'the release nothing excludes stays')
        self.assertNotIn('shc/b', line, 'the excluded one is not a candidate')

    def test_an_option_beside_it_stays(self):
        line = self.line(compiler_rules.report(self.rules('includes -x=1 shc/a shc/b', 'shc/b')), 'words')
        self.assertIn('-x=1 shc/a', line)

    def test_a_rule_left_with_no_release_is_contradicted_by_the_rule(self):
        line = self.line(compiler_rules.report(self.rules('includes shc/b', 'shc/b')), 'words')
        for part in ('contradicted', 'releases/named', 'shc/b'):
            self.assertIn(part, line, 'the stretch is reported with the rule that excludes and the release')

    def test_with_no_such_function_nothing_is_left_out(self):
        line = self.line(compiler_rules.report(self.rules('includes shc/a shc/b', 'shc/b', name='lib_other')), 'words')
        self.assertIn('shc/a shc/b', line)

    def test_a_hint_names_only_what_is_left(self):
        compiler_rules.write_hints(self.rules('includes shc/a shc/b', 'shc/b'))
        self.assertEqual([h['options'] for _, h in compiler_scan.hints()], [['shc/a']],
                         'one hint, of the rule that includes, without the excluded release')

    def test_a_contradicted_rule_writes_no_hint(self):
        self.assertEqual(compiler_rules.write_hints(self.rules('includes shc/b', 'shc/b')), 0)

    def test_the_rule_that_excludes_writes_no_hint_of_its_own(self):
        compiler_rules.write_hints(self.rules('includes shc/a', 'shc/b'))
        self.assertEqual([h['quirk'] for _, h in compiler_scan.hints()], ['releases/words'],
                         'a hint is a list of candidates, and it has none')


class GameCodeOnly(Repo):
    """A rule over the game knows the game's own code: what it excludes is not taken from library code (sdk.txt), which a
    library's own files, built apart and maybe earlier, are left to the rules that read them."""
    def library(self):
        with open('sdk.txt', 'w') as f:
            f.write('range 8c010000 8c010100 a made-up library\n')

    def test_a_library_stretch_keeps_what_its_rule_includes(self):
        self.library()
        line = self.line(compiler_rules.report(self.rules('includes shc/a shc/b', 'shc/b')), 'words')
        self.assertIn('shc/a shc/b', line, 'the excluded release stays a candidate for library code')

    def test_a_library_stretch_is_not_contradicted(self):
        self.library()
        line = self.line(compiler_rules.report(self.rules('includes shc/b', 'shc/b')), 'words')
        self.assertNotIn('contradicted', line)

    def test_its_hint_keeps_the_release(self):
        self.library()
        compiler_rules.write_hints(self.rules('includes shc/a shc/b', 'shc/b'))
        self.assertEqual([h['options'] for _, h in compiler_scan.hints()], [['shc/a', 'shc/b']])


if __name__ == '__main__':
    unittest.main()
