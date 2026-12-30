#!/usr/bin/env python3
"""The build from C compiles a file with what its original in src/ says (scripts/tools/8-build/cbuild.py, settings and own_setting).

The build works on copies (build/cbuild/src/) and writes declarations above the first line of one whose code names an address
of the game. The check compiled the original, so the original answers for the compiler and the flags, whatever the copy looks like.

    rewritten  the copy's first line is a declaration: the release and the options are those of the original's header
    ranges     the same when a range of compiler_scan.txt speaks for the unit
    merge      such a file is still told apart, so it is not merged with others
    added      a file of the build with no original (a merged one, a mod's) answers for itself

No game data, no compiler. Stdlib only.
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')
FLAGS = '-cpu=sh4 -size -include=src'
BODY = 'int f(void) { return *(int *)0x0C020100; }\n'
SCAN = 'default game shc 9.9r11\ndefault sdk shc 9.9r11\n'


class OriginalHeader(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        self.addCleanup(sys.path.__setitem__, slice(None), list(sys.path))
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        modules = dict(sys.modules)
        self.addCleanup(lambda: (sys.modules.clear(), sys.modules.update(modules)))
        for name in [n for n, m in sys.modules.items() if (getattr(m, '__file__', None) or '').startswith(SCRIPTS)]:
            del sys.modules[name]              # the tools read the game's files when imported: this test's folder
        repo = tempfile.mkdtemp(prefix='cbuild_original')
        self.addCleanup(shutil.rmtree, repo, True)
        os.chdir(repo)
        self.write('layout.txt', 'game 0C020000 0C030000\n')
        self.write('functions.txt', 'F 0c020000 16 f\n')
        self.write('BASE', '0C020000\n')
        self.write('compiler_scan.txt', SCAN)
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(b'\x09\x00' * 0x200)
        self.write('sdk/bin/shc.exe', 'Ver. 9.9(Release11)')
        self.write('sdk/old/shc.exe', 'Ver. 9.9(Release04)')
        os.environ['SDK_PATH'] = os.path.join(repo, 'sdk')
        sys.path.insert(0, os.path.join(TOOLS, '8-build'))
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        import cbuild
        import mbuild
        self.cbuild, self.mbuild = cbuild, mbuild

    def write(self, path, text):
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'w') as f:
            f.write(text)

    def built(self, text):
        """the original in src/, and its copy as the build rewrites it"""
        self.write('src/u.c', text)
        copy, used = self.mbuild.rewrite_literals(text, 0x0C020000, 0x0C020400)
        self.assertTrue(used and copy.startswith('extern'), 'the copy starts with a declaration')
        self.write('build/cbuild/src/u.c', copy)
        return self.cbuild.settings(['u'], FLAGS).get('u')

    def test_the_header_of_the_original_speaks_for_a_rewritten_copy(self):
        got = self.built('/* @unit 0C020000-0C020010 @shc 9.9r04 -speed */\n' + BODY)
        self.assertIsNotNone(got, 'not compiled as every other file')
        self.assertEqual(got[0], '/sdk/old')
        self.assertIn('-speed', got[1].split())
        self.assertNotIn('-size', got[1].split())

    def test_a_range_speaks_for_a_rewritten_copy(self):
        self.write('compiler_scan.txt', '0c020000 0c020800 shc 9.9r04\n' + SCAN)
        self.write('functions.txt', '')                 # the unit's range alone says where it is
        got = self.built('/* @unit 0C020000-0C020010 */\n' + BODY)
        self.assertIsNotNone(got)
        self.assertEqual(got[0], '/sdk/old')

    def test_a_rewritten_copy_is_not_merged_with_others(self):
        self.built('/* @unit 0C020000-0C020010 -speed */\n' + BODY)
        self.assertTrue(self.cbuild.own_setting('u'))

    def test_a_file_with_no_original_answers_for_itself(self):
        self.write('build/cbuild/src/added.c', '/* @unit 0C020000-0C020010 -speed */\n' + BODY)
        self.assertIn('-speed', self.cbuild.settings(['added'], FLAGS)['added'][1].split())


if __name__ == '__main__':
    unittest.main()
