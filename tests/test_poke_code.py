"""A test case never changes the game's code (scripts/tools/5-generated/unpoke_code.py). On the console the code is read-only,
so a case that gives a word of it a made-up value tests something that cannot happen: a constant the original reads from a
literal pool is then whatever the case drew, and C that reads it wrong can pass. The code is what functions.txt lists (each
function with its pool, in any mirror), known from the step the cases are first drawn in, with layout.txt's `code` region
added when the repo has one. Every writer of a case's memory hands it over to be stripped. No game data, no compiler: a temp
repo with a function list. Stdlib only.
"""
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
WRITERS = ('5-generated/gen_equiv/gen_drv.py', '5-generated/gen_equiv/draw_cases.py', '6-agentic/casesearch.py', '6-agentic/fuzzcases.py')


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='poke_code')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        self.addCleanup(sys.path.__setitem__, slice(None), list(sys.path))
        modules = dict(sys.modules)
        self.addCleanup(lambda: (sys.modules.clear(), sys.modules.update(modules)))
        os.chdir(self.repo)
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 16 f\nF 8c010020 32 g\nD 8c010100 64 table\n')
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        import unpoke_code
        self.u = unpoke_code


class Area(Repo):
    def test_a_repo_with_no_layout_protects_the_functions_it_lists(self):
        self.assertFalse(os.path.exists('layout.txt'))
        self.assertEqual(self.u.strip({'0C010008': '11223344'}), {}, 'a word inside a listed function')

    def test_another_functions_pool_is_code_too(self):
        self.assertEqual(self.u.strip({'0C010038': 'aabbccdd'}), {}, 'the last word of g, its pool')

    def test_any_mirror_of_the_address_is_the_same_code(self):
        self.assertEqual(self.u.strip({'8C010008': '11223344', 'AC010024': '55'}), {})

    def test_memory_that_is_not_code_is_left_as_drawn(self):
        poke = {'0C800000': '00' * 64, '0C010100': 'ff' * 8, '0C010010': '0102030405060708'}
        self.assertEqual(self.u.strip(poke), poke, 'RAM, a listed data piece, and the gap between two functions')

    def test_a_block_that_runs_into_the_code_keeps_the_part_before_it(self):
        self.assertEqual(self.u.strip({'0C00FFF8': '0102030405060708' + 'ee' * 8}), {'0C00FFF8': '0102030405060708'})

    def test_a_block_across_a_function_keeps_both_sides(self):
        got = self.u.strip({'0C00FFFC': 'a1a2a3a4' + 'ee' * 16 + 'b1b2b3b4'})
        self.assertEqual(got, {'0C00FFFC': 'a1a2a3a4', '0C010010': 'b1b2b3b4'})

    def test_the_layouts_code_region_is_code_as_well(self):
        with open('layout.txt', 'w') as f:
            f.write('game 0C010000 0C020000\ncode 0C030000 0C040000\n')
        self.assertEqual(self.u.strip({'0C030010': '11223344', '0C050000': '55667788'}), {'0C050000': '55667788'})

    def test_in_code_says_whether_any_byte_of_a_span_is_code(self):
        self.assertTrue(self.u.in_code(0x8C01000E, 4), 'its first two bytes are the end of f')
        self.assertFalse(self.u.in_code(0x0C010010, 16), 'the gap between f and g')

    def test_a_changed_function_list_is_read_again(self):
        self.assertEqual(self.u.strip({'0C010050': '11223344'}), {'0C010050': '11223344'})
        with open('functions.txt', 'a') as f:
            f.write('F 8c010050 8 h\n')
        self.assertEqual(self.u.strip({'0C010050': '11223344'}), {})


class Writers(Repo):
    def test_a_directed_case_does_not_set_a_word_of_another_function(self):
        import directed
        directed.CTX['range'] = (0x0C010000, 0x0C010010)
        self.addCleanup(directed.CTX.__setitem__, 'range', None)
        self.assertIsNone(directed.apply({}, ('mem', 0x0C010038, 4, 0), 5), "g's pool: code, not an input")
        self.assertIsNone(directed.apply({}, ('fmem', 0x8C010038, 4, 0), 5))
        self.assertEqual(directed.apply({}, ('mem', 0x0C800000, 4, 0), 5), {'poke': {'0C800000': '05000000'}})

    def test_every_writer_of_a_cases_memory_hands_it_to_be_stripped(self):
        for path in WRITERS:
            text = open(os.path.join(TOOLS, path)).read()
            self.assertIn('unpoke_code.strip(', text, '%s strips the memory it draws' % path)
            self.assertIsNone(re.search(r"layout\.region\('code'\)", text), '%s has no code region of its own' % path)


if __name__ == '__main__':
    unittest.main()
