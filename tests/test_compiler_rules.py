#!/usr/bin/env python3
"""The compiler rules engine (scripts/tools/1-2-baseline/compiler_rules.py): it reads rules, one file each, counts what
each one looks for in a game's code, stretch by stretch, and says where a rule decides and what it says there. The
rules are written elsewhere and grow; what a rule file means must not move under them. Every rule and every piece of
code here is made up. No game data, no compiler. Stdlib only.

    rule       a rule file's lines: find, against, over, when, says, from; the file's name is the rule's name
    folder     a folder gives every rule under it, named by its path; one file gives one rule
    refused    a line that cannot be read is refused with the rule's name and the line number
    words      an instruction word with any digit, the same digit in two places, a word that must not follow
    place      in a delay slot, or not in one
    code       a word the function's code never reaches (its pool) is not an instruction
    stretch    a rule decides for a stretch of code when its `when` holds there; stretches side by side are one
    needs      a rule that names another decides only inside the stretches that one decided for
    file       `over file`: a rule counts and decides per original source file, as far as the code shows one
    write      --write: a hint line of compiler_scan.txt for each stretch; what was there stays, a second run adds nothing
    probes     what a word cannot say: where functions start, a float read from the pool
    gap        where a function starts when a pool lies between it and the function before
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path: sim/, common/, the steps)
import compiler_rules  # noqa: E402

BASE = 0x0C010000
RULE = '''# a made-up rule
find     60?3 0009      not in a delay slot
against  60?3 !0009     not in a delay slot
over     0x100
when     find >= 2 and against <= 0
says     -made-up=1 shc/5.1r11
from     a made-up game
'''


def code(*words):
    return struct.pack('<%dH' % len(words), *words)


def one(find, extra=''):
    """A rule that decides wherever its pattern shows once."""
    return compiler_rules.parse('find %s\nover 0x100\n%ssays -x\nfrom a made-up game\n' % (find, extra), 'r')


def finds(rule, words, funcs=None):
    """How many times the rule's pattern shows in one function made of these words (0 when the rule does not decide)."""
    exe = code(*words)
    out = compiler_rules.scan([rule], exe, BASE, funcs or [(BASE, len(exe), 'f')])
    return sum(r[3] for r in out)


class Rule(unittest.TestCase):
    def test_fields(self):
        r = compiler_rules.parse(RULE, 'flags/made-up')
        self.assertEqual(r['name'], 'flags/made-up', 'the name it was read under')
        self.assertEqual(r['over'], 0x100, 'the stretch it counts over')
        self.assertEqual(r['says'], ['-made-up=1', 'shc/5.1r11'], 'every option it says, in order')
        self.assertEqual(r['from'], 'a made-up game', 'where it was learned')
        self.assertEqual((len(r['find']), len(r['against'])), (1, 1), 'one pattern for and one against')

    def test_says_a_family(self):
        r = compiler_rules.parse('find 60?3\nsays shc\nfrom a made-up game\n', 'family/made-up')
        self.assertEqual(r['says'], ['shc'], 'a compiler alone: the family, with no release named')

    def test_two_find_lines_count_together(self):
        r = one('60?3 0009\nfind 7001')
        self.assertEqual(finds(r, [0x6043, 0x0009, 0x7001, 0x000B, 0x0009]), 2, 'both patterns are counted as find')

    def test_when_defaults_to_one_find(self):
        self.assertEqual(finds(one('7001'), [0x7001, 0x000B, 0x0009]), 1, 'without a when line, one find decides')

    def test_refused(self):
        tail = 'says -x\nfrom a made-up game\n'
        for text, what in (('find 60?3\nbogus 1\n' + tail, 'a key it does not know'),
                           ('says -x\nfrom a made-up game\n', 'no find line'),
                           ('find 60?3\nfrom a made-up game\n', 'no says line'),
                           ('find 60?3\nsays -x\n', 'no from line'),
                           ('find 60?\n' + tail, 'a word that is not four digits'),
                           ('find 60?3 somewhere odd\n' + tail, 'a place it does not know'),
                           ('find 60?3\nwhen find is big\n' + tail, 'a when it cannot read'),
                           ('find 60?3\nover many\n' + tail, 'an over that is not a number'),
                           ('find probe no-such-probe\n' + tail, 'a probe it does not have'),
                           ('find 60?3\nsays plain\nfrom a made-up game\n', 'an option that is no flag and no compiler'),
                           ('find 60?3\nsays zig/1.0\nfrom a made-up game\n', 'a compiler it does not know')):
            with self.assertRaises(SystemExit, msg=what) as e:
                compiler_rules.parse(text, 'flags/bad')
            self.assertIn('flags/bad', str(e.exception), 'the refusal names the rule (%s)' % what)

    def test_refusal_names_the_line(self):
        with self.assertRaises(SystemExit) as e:
            compiler_rules.parse('# a comment\nfind 60?3\nbogus 1\nsays -x\nfrom a made-up game\n', 'flags/bad')
        self.assertIn('line 3', str(e.exception), 'the line that cannot be read')


class Folder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='compiler_rules')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for p in ('flags/a.rule', 'flags/b.rule', 'releases/c.rule', 'README.md'):
            os.makedirs(os.path.dirname(os.path.join(self.tmp, p)), exist_ok=True)
            open(os.path.join(self.tmp, p), 'w').write(RULE)

    def test_folder_gives_every_rule(self):
        self.assertEqual([r['name'] for r in compiler_rules.load(self.tmp)], ['flags/a', 'flags/b', 'releases/c'],
                         'every .rule file under the folder, named by its path, and nothing else')

    def test_sub_folder(self):
        self.assertEqual([r['name'] for r in compiler_rules.load(os.path.join(self.tmp, 'flags'))], ['a', 'b'],
                         'only that folder')

    def test_one_file(self):
        self.assertEqual([r['name'] for r in compiler_rules.load(os.path.join(self.tmp, 'releases', 'c.rule'))], ['c'],
                         'one file is one rule, named by the file')

    def test_no_rule_is_refused(self):
        with self.assertRaises(SystemExit):
            compiler_rules.load(os.path.join(self.tmp, 'nothing-here'))


class Words(unittest.TestCase):
    def test_any_digit(self):
        self.assertEqual(finds(one('60?3'), [0x6043, 0x6053, 0x6143, 0x000B, 0x0009]), 2, '? is any digit, the rest must be equal')

    def test_same_letter_same_digit(self):
        r = one('fn9d fnn0')
        self.assertEqual(finds(r, [0xF29D, 0xF220, 0x000B, 0x0009]), 1, 'n is the same digit everywhere')
        self.assertEqual(finds(r, [0xF29D, 0xF230, 0x000B, 0x0009]), 0, 'another digit in one place is no match')

    def test_word_that_must_not_follow(self):
        r = one('60?3 !0009')
        self.assertEqual(finds(r, [0x6043, 0x7001, 0x000B, 0x0009]), 1, 'followed by another word')
        self.assertEqual(finds(r, [0x6043, 0x0009, 0x000B, 0x0009]), 0, 'followed by the word it must not be')

    def test_words_in_a_row(self):
        self.assertEqual(finds(one('60?3 0009'), [0x6043, 0x7001, 0x0009, 0x000B, 0x0009]), 0, 'the words are one after the other')


class Place(unittest.TestCase):
    WORDS = [0x6043, 0x000B, 0x6043]        # mov r4,r0; rts; mov r4,r0 in the delay slot

    def test_not_in_a_delay_slot(self):
        self.assertEqual(finds(one('60?3 not in a delay slot'), self.WORDS), 1, 'the one before the rts')

    def test_in_a_delay_slot(self):
        self.assertEqual(finds(one('60?3 in a delay slot'), self.WORDS), 1, 'the one after the rts')

    def test_no_place_is_anywhere(self):
        self.assertEqual(finds(one('60?3'), self.WORDS), 2, 'both')


class Code(unittest.TestCase):
    def test_pool_is_not_code(self):
        self.assertEqual(finds(one('60?3'), [0x000B, 0x0009, 0x6043, 0x6043]), 0,
                         'words after the last instruction are the pool, whatever they look like')

    def test_outside_every_function(self):
        self.assertEqual(finds(one('60?3'), [0x000B, 0x0009, 0x6043, 0x000B, 0x0009], [(BASE, 4, 'f')]), 0,
                         'code no function owns is not read')

    def test_other_mirror(self):
        exe = code(0x6043, 0x000B, 0x0009)
        out = compiler_rules.scan([one('60?3')], exe, 0x8C010000, [(0x0C010000, len(exe), 'f')])
        self.assertEqual([(r[0], r[3]) for r in out], [(0x8C010000, 1)],
                         'a function listed in the other mirror is read, and reported in the mirror of the base')


class Stretch(unittest.TestCase):
    def game(self, *blocks):
        """Functions 0x100 apart, each `mov r4,r0`, an optional nop, `rts`, `nop`."""
        exe, funcs = bytearray(0x100 * len(blocks)), []
        for k, block in enumerate(blocks):
            at = 0x100 * k
            for nop in block:
                w = code(0x6043, 0x0009, 0x000B, 0x0009) if nop else code(0x6043, 0x000B, 0x0009)
                exe[at:at + len(w)] = w
                funcs.append((BASE + at, len(w), 'f%x' % at))
                at += 0x10
        return bytes(exe), funcs

    def test_decides_where_when_holds(self):
        exe, funcs = self.game([1, 1, 1], [1], [0, 0])
        out = compiler_rules.scan([compiler_rules.parse(RULE, 'r')], exe, BASE, funcs)
        self.assertEqual([r[:2] for r in out], [(BASE, BASE + 0x100)], 'only the stretch with two finds and none against')
        self.assertEqual(out[0][2]['name'], 'r', 'the rule that decided')
        self.assertEqual(out[0][3:], (3, 0), 'what was counted there: find, against')

    def test_one_against_stops_it(self):
        exe, funcs = self.game([1, 1, 1, 0])
        self.assertEqual(compiler_rules.scan([compiler_rules.parse(RULE, 'r')], exe, BASE, funcs), [], 'against <= 0 does not hold')

    def test_stretches_side_by_side_are_one(self):
        exe, funcs = self.game([1, 1], [1, 1, 1], [0], [1, 1])
        out = compiler_rules.scan([compiler_rules.parse(RULE, 'r')], exe, BASE, funcs)
        self.assertEqual([(r[0], r[1], r[3]) for r in out], [(BASE, BASE + 0x200, 5), (BASE + 0x300, BASE + 0x400, 2)],
                         'two stretches in a row are one line, with their counts added')

    def test_part_of_the_game(self):
        exe, funcs = self.game([1, 1], [1, 1])
        out = compiler_rules.scan([compiler_rules.parse(RULE, 'r')], exe, BASE, funcs, BASE + 0x100, BASE + 0x200)
        self.assertEqual([r[:2] for r in out], [(BASE + 0x100, BASE + 0x200)], 'only functions that start in the part asked for')


class Needs(unittest.TestCase):
    """A rule that is only true of code another rule has decided for."""
    game = Stretch.game

    def rules(self, over='0x100', needs='needs base\n'):
        base = compiler_rules.parse('find 60?3 0009\nover %s\nwhen find >= 2\nsays -base\nfrom a made-up game\n' % over, 'base')
        top = compiler_rules.parse('find 000b\nover 0x100\n%ssays -top\nfrom a made-up game\n' % needs, 'top')
        return [base, top]

    def decided(self, rules, exe, funcs, name='top'):
        return [r[:2] for r in compiler_rules.scan(rules, exe, BASE, funcs) if r[2]['name'] == name]

    def test_needs_is_read(self):
        self.assertEqual(self.rules()[1]['needs'], ['base'], 'the rule it needs, by name')

    def test_decides_only_where_the_needed_rule_does(self):
        exe, funcs = self.game([1, 1], [0, 0], [1, 1])
        self.assertEqual(self.decided(self.rules(), exe, funcs), [(BASE, BASE + 0x100), (BASE + 0x200, BASE + 0x300)],
                         'the middle stretch has its own finds but the needed rule did not decide there')

    def test_without_needs_it_decides_alone(self):
        exe, funcs = self.game([1, 1], [0, 0], [1, 1])
        self.assertEqual(self.decided(self.rules(needs=''), exe, funcs), [(BASE, BASE + 0x300)], 'every stretch with a find')

    def test_needed_rule_over_a_wider_stretch(self):
        exe, funcs = self.game([1, 1], [0, 0], [0], [0])
        self.assertEqual(self.decided(self.rules(over='0x200'), exe, funcs), [(BASE, BASE + 0x200)],
                         'a stretch inside one the needed rule decided for, whatever the sizes')

    def test_needed_rule_over_a_narrower_stretch(self):
        exe, funcs = self.game([1, 1], [0, 0])
        rules = self.rules()
        rules[1]['over'] = 0x200
        self.assertEqual(self.decided(rules, exe, funcs), [], 'the needed rule decided for half of the stretch only')

    def test_the_needed_rule_is_still_reported(self):
        exe, funcs = self.game([1, 1], [0, 0])
        self.assertEqual(self.decided(self.rules(), exe, funcs, 'base'), [(BASE, BASE + 0x100)], 'needing a rule does not hide it')

    def test_needed_rule_not_read_is_refused(self):
        exe, funcs = self.game([1, 1])
        with self.assertRaises(SystemExit) as e:
            compiler_rules.scan(self.rules()[1:], exe, BASE, funcs)
        self.assertIn('base', str(e.exception), 'the refusal names the rule that is missing')

    def test_rules_that_need_each_other_are_refused(self):
        exe, funcs = self.game([1, 1])
        rules = self.rules()
        rules[0]['needs'] = ['top']
        with self.assertRaises(SystemExit):
            compiler_rules.scan(rules, exe, BASE, funcs)


class OverFile(unittest.TestCase):
    """`over file`: a rule counts and decides for one original source file at a time, as far as the code shows where a file is
    (functions tied by a `bsr`, a branch or a shared pool)."""
    # A: bsr C, nop, rts, nop.  B: rts, nop.  C: rts, nop.  A calls C, so A, B and C are one file.  D and E: rts, nop, alone.
    WORDS = [0xB004, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009]
    FUNCS = [(BASE, 8, 'A'), (BASE + 8, 4, 'B'), (BASE + 12, 4, 'C'), (BASE + 16, 4, 'D'), (BASE + 20, 4, 'E')]

    def rule(self, when, name='r', extra=''):
        return compiler_rules.parse('find 000b\nover file\nwhen %s\n%ssays -x\nfrom a made-up game\n' % (when, extra), name)

    def scan(self, *rules):
        return compiler_rules.scan(list(rules), code(*self.WORDS), BASE, self.FUNCS)

    def test_over_file_is_read(self):
        self.assertEqual(self.rule('find >= 1')['over'], 'file', 'over takes the word file as well as a number of bytes')

    def test_counts_one_file_together(self):
        out = self.scan(self.rule('find >= 3'))
        self.assertEqual([(r[0], r[1], r[3]) for r in out], [(BASE, BASE + 16, 3)],
                         'the three functions of one file are counted together, and the stretch is the file')

    def test_files_are_not_counted_together(self):
        self.assertEqual(self.scan(self.rule('find == 2')), [], 'D and E are a file each: their finds are never added to decide')

    def test_files_side_by_side_are_one_line(self):
        out = self.scan(self.rule('find == 1'))
        self.assertEqual([(r[0], r[1], r[3]) for r in out], [(BASE + 16, BASE + 24, 2)],
                         'D and E each decide and are printed as one stretch, counts added; the file before them does not')

    def test_needs_inside_a_file(self):
        base = compiler_rules.parse('find b???\nover file\nsays -base\nfrom a made-up game\n', 'base')
        top = self.rule('find >= 1', 'top', 'needs base\n')
        out = [r[:2] for r in self.scan(base, top) if r[2]['name'] == 'top']
        self.assertEqual(out, [(BASE, BASE + 16)], 'only the file the needed rule decided for')

    def test_bytes_still_count_by_block(self):
        r = compiler_rules.parse('find 000b\nover 0x100\nwhen find >= 5\nsays -x\nfrom a made-up game\n', 'r')
        self.assertEqual([x[:2] for x in self.scan(r)], [(BASE, BASE + 0x100)],
                         'a number of bytes is a block of addresses, as before')


class Probes(unittest.TestCase):
    def test_where_functions_start(self):
        exe = code(*([0x000B, 0x0009] * 0x40))
        funcs = [(BASE + a, 4, 'f%x' % a) for a in (0x00, 0x20, 0x40, 0x64)]
        on = compiler_rules.scan([one('probe start-on 32')], exe, BASE, funcs)
        off = compiler_rules.scan([one('probe start-off 32')], exe, BASE, funcs)
        self.assertEqual((on[0][3], off[0][3]), (3, 1), 'functions that start on a multiple of 32, and those that do not')

    def test_float_read_from_the_pool(self):
        # mova pool,r0; fmov.s @r0,fr2; rts; nop; then the pool: 2.0
        exe = code(0xC701, 0xF208, 0x000B, 0x0009) + struct.pack('<I', 0x40000000)
        funcs = [(BASE, len(exe), 'f')]
        self.assertEqual(compiler_rules.scan([one('probe pool-float 40000000 bf800000')], exe, BASE, funcs)[0][3], 1,
                         'a float loaded through r0 whose pool long is one of those named')
        self.assertEqual(compiler_rules.scan([one('probe pool-float 3f000000')], exe, BASE, funcs), [],
                         'another float is not counted')


class AfterGap(unittest.TestCase):
    """Where a function starts when something lies between it and the code of the function before it: a pool."""
    # A: rts, nop.  A pool and padding up to 0x20.  B at 0x20.  C right after B.  A pool.  D at 0x30.
    FUNCS = [(BASE, 4, 'A'), (BASE + 0x20, 4, 'B'), (BASE + 0x24, 4, 'C'), (BASE + 0x30, 4, 'D')]

    def count(self, probe):
        exe = bytearray(0x40)
        for a, _, _ in self.FUNCS:
            exe[a - BASE:a - BASE + 4] = code(0x000B, 0x0009)
        out = compiler_rules.scan([one('probe ' + probe)], bytes(exe), BASE, self.FUNCS)
        return [(r[0], r[3]) for r in out]

    def test_after_a_gap_on_a_multiple(self):
        self.assertEqual(self.count('after-gap-on 32'), [(BASE, 1)], 'B follows a gap and starts on 32; A has nothing before it')

    def test_after_a_gap_off_it(self):
        self.assertEqual(self.count('after-gap-off 32'), [(BASE, 1)], 'D follows a gap and does not start on 32')

    def test_no_gap_is_not_counted(self):
        self.assertEqual(self.count('after-gap-on 4'), [(BASE, 2)], 'C starts right after B: only B and D follow a gap')


class Run(unittest.TestCase):
    def test_prints_where_a_rule_decides(self):
        repo = tempfile.mkdtemp(prefix='compiler_rules')
        self.addCleanup(shutil.rmtree, repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(repo)
        open('BASE', 'w').write('8c010000\n')
        open('1ST_READ.BIN', 'wb').write(code(0x6043, 0x0009, 0x6043, 0x0009, 0x000B, 0x0009))
        open('functions.txt', 'w').write('F 8c010000 12 f\n')
        os.makedirs('rules/flags')
        open('rules/flags/made-up.rule', 'w').write(RULE)
        lines = compiler_rules.report(compiler_rules.load('rules'))
        self.assertEqual(len(lines), 1, 'one line for the one stretch')
        for part in ('8c010000', '8c010100', 'flags/made-up', 'find 2', 'against 0', '-made-up=1 shc/5.1r11', 'a made-up game'):
            self.assertIn(part, lines[0], 'the line says the stretch, the rule, the counts, what it says and where it is from')


class WriteHints(unittest.TestCase):
    """--write: each stretch a rule decides for becomes a hint line of compiler_scan.txt, which the tools that compile read."""
    def setUp(self):
        import compiler_scan
        self.scan_file = compiler_scan
        self.repo = tempfile.mkdtemp(prefix='compiler_rules')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        with open('BASE', 'w') as f:
            f.write('8c010000\n')
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(code(0x6043, 0x0009, 0x6043, 0x0009, 0x000B, 0x0009))
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 12 f\n')
        self.rule(RULE)

    def rule(self, text):
        os.makedirs('rules/flags', exist_ok=True)
        with open('rules/flags/made-up.rule', 'w') as f:
            f.write(text)

    def text(self):
        with open('compiler_scan.txt') as f:
            return f.read()

    def test_one_hint_a_stretch(self):
        self.assertEqual(compiler_rules.write_hints(compiler_rules.load('rules')), 1, 'how many hints it wrote')
        (address, hint), = self.scan_file.hints()
        self.assertEqual(address, 0x0C010000, 'at the start of the stretch')
        self.assertEqual((hint['quirk'], hint['options']), ('flags/made-up', ['-made-up=1', 'shc/5.1r11']),
                         'the rule is the quirk, what it says are the options')
        for part in ('8c010100', 'find 2', 'against 0'):
            self.assertIn(part, hint['note'], 'the note says where the stretch ends and what was counted')

    def test_what_was_there_stays(self):
        mine = '# by hand\n8c010000 8c020000 shc 5.1r13    # the game\nhint 8c010004 seen-by-eye shc/5.0r32   # mine\n'
        with open('compiler_scan.txt', 'w') as f:
            f.write(mine)
        compiler_rules.write_hints(compiler_rules.load('rules'))
        self.assertTrue(self.text().startswith(mine), 'ranges, hints written by hand and comments are kept as they were')
        self.assertEqual([h['quirk'] for _, h in self.scan_file.hints()], ['flags/made-up', 'seen-by-eye'], 'both hints are read')
        self.assertEqual(self.scan_file.entry(0x8C010008)['release'], '5.1r13', 'the range still answers')

    def test_second_run_changes_nothing(self):
        compiler_rules.write_hints(compiler_rules.load('rules'))
        first = self.text()
        compiler_rules.write_hints(compiler_rules.load('rules'))
        self.assertEqual(self.text(), first, 'the hints of a rule are replaced, not added again')

    def test_rule_that_decides_no_more_loses_its_hints(self):
        compiler_rules.write_hints(compiler_rules.load('rules'))
        self.rule(RULE.replace('find >= 2', 'find >= 99'))
        self.assertEqual(compiler_rules.write_hints(compiler_rules.load('rules')), 0, 'nothing to write')
        self.assertEqual(self.scan_file.hints(), [], 'the hint of the earlier run is gone')

    def test_asked_for_on_the_command_line(self):
        compiler_rules.main(['rules', '--write'])
        self.assertEqual(len(self.scan_file.hints()), 1, '--write writes the hints')

    def test_not_written_unless_asked(self):
        compiler_rules.main(['rules'])
        self.assertFalse(os.path.exists('compiler_scan.txt'), 'without --write nothing is written')


if __name__ == '__main__':
    unittest.main()
