"""C that reads the game's code (scripts/tools/common/consistency.py, code_reads): a constant taken from an address inside a
listed function, or from the literal pool after one. The value is right while the original executable is in memory and is
anything once the code moves, so the report lists each function that does it, with the addresses. It is listed, not counted and
never dropped: the function keeps its pass. A temp repo with a function list. No game data, no compiler. Stdlib only."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common', 'consistency.py')

# f 8c010000-8c010010, its pool to 8c010020; g 8c010020-8c010030, a gap to the data entry at 8c010040; h 8c020000, nothing after it
LIST = 'F 8c010000 16 f\nF 8c010020 16 g\nD 8c010040 64 table\nF 8c020000 16 h\n'


class CodeReads(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='consistency_codereads')
        self.addCleanup(shutil.rmtree, self.repo, True)
        for d in ('src', 'state', 'tests/hand'):
            os.makedirs(os.path.join(self.repo, d))
        self.write('functions.txt', LIST)
        self.write('tests/equivalent.txt', 'f\n')
        self.write('tests/hand/f.json', '[]\n')

    def write(self, name, text):
        with open(os.path.join(self.repo, name), 'w') as fp:
            fp.write(text)

    def run_tool(self, body, *args):
        self.write('src/hand.c', 'int f(int a4)\n{\n    int t0;\n    %s\n}\n' % body)
        return subprocess.run([sys.executable, TOOL] + list(args), cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, timeout=120).stdout

    def listed(self, body):
        return [l for l in self.run_tool(body).splitlines() if l.startswith('reads code: ')]

    def test_a_read_inside_another_function_is_listed_with_its_address(self):
        got = self.listed('return *(int *)0x8C010024;')
        self.assertEqual(len(got), 1, got)
        for word in ('f in src/hand.c', '8C010024', 'g'):
            self.assertIn(word, got[0])

    def test_a_read_in_the_pool_after_a_function_is_listed(self):
        self.assertEqual(len(self.listed('return (int)*(float *)(0x8C010014);')), 1)

    def test_any_mirror_is_the_same_code(self):
        self.assertEqual(len(self.listed('return *(int *)0xC010014;')), 1)

    def test_a_table_read_is_listed_by_its_base(self):
        self.assertEqual(len(self.listed('return *(int *)((0x8C010014 + (a4 << 2)));')), 1)

    def test_one_line_for_a_function_with_every_address(self):
        got = self.listed('t0 = *(int *)0x8C010014;\n    return t0 + *(int *)0x8C010018 + *(int *)0x8C010014;')
        self.assertEqual(len(got), 1, got)
        self.assertEqual((got[0].count('8C010014'), got[0].count('8C010018')), (1, 1))

    def test_a_listed_data_entry_is_not_code(self):
        self.assertEqual(self.listed('return *(int *)0x8C010044;'), [])

    def test_data_far_after_the_last_function_is_not_its_pool(self):
        self.assertEqual(self.listed('return *(int *)0x8C030000;'), [])

    def test_an_address_the_c_stores_to_is_a_variable(self):
        self.assertEqual(self.listed('*(int *)0x8C010038 = a4;\n    return *(int *)0x8C010038;'), [])

    def test_a_constant_that_is_no_address_of_a_read_is_not_listed(self):
        self.assertEqual(self.listed('t0 = 0x8C010014;\n    return t0 & 0x8C010024;'), [])

    def test_a_comment_is_not_a_read(self):
        self.assertEqual(self.listed('/* *(int *)0x8C010014 */\n    return a4;'), [])

    def test_it_is_not_counted_and_never_dropped(self):
        body = 'return *(int *)0x8C010014;'
        self.assertIn('\nconsistent\n', self.run_tool(body))
        self.run_tool(body, '--fix')
        self.assertIn('int f(', open(os.path.join(self.repo, 'src/hand.c')).read())
        self.assertEqual(open(os.path.join(self.repo, 'tests/equivalent.txt')).read(), 'f\n')


if __name__ == '__main__':
    unittest.main()
