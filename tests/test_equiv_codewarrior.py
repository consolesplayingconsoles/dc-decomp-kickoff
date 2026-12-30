#!/usr/bin/env python3
"""The check compiles a CodeWarrior unit with CodeWarrior (scripts/tools/sim/equiv.py).

A unit in a CodeWarrior range is compiled by the CodeWarrior of the user's SDK, never by SHC: a pass says nothing of the code
another compiler makes. Its object is read into assembly source (scripts/tools/common/cw_object.py) and goes on through the
assembler and the linker every other unit goes through.

    which      the compiler of a file: codewarrior for a unit in a CodeWarrior range, shc for any other
    where      the program as the container that compiles sees it: under /sdk, or under /sdkroot for the folder of releases
    steps      the compile: CodeWarrior with its own options and the range's after them, the object read into source, the
               source assembled where the linker looks for the unit's object
    line       the line of the function's entry names CodeWarrior and its release

No game data, no compiler. Stdlib only.
"""
import hashlib
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402
import equiv  # noqa: E402

BYTES = b'a made-up compiler program'
TABLE = {'t1': ('driver', 'mwshc.exe', hashlib.sha256(BYTES).hexdigest()),
         't2': ('plugin', 'MW C-C++ SH.dll', hashlib.sha256(BYTES).hexdigest())}


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix='equiv_codewarrior'))
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.mkdir('src')
        table = mock.patch.object(compiler_scan, 'CODEWARRIOR', TABLE)
        table.start()
        self.addCleanup(table.stop)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop('DC_SDK_ROOT', None)
        os.makedirs('sdk/bin')
        with open('sdk/bin/SHC.EXE', 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        os.environ['SDK_PATH'] = os.path.join(self.repo, 'sdk')

    def unit(self, entry='codewarrior t1 -inline off'):
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040 */\nint f(void) { return 1; }\n')
        with open('compiler_scan.txt', 'w') as f:
            f.write('default game shc 9.9r11\ndefault sdk shc 9.9r11\n' + ('8c010000 8c020000 %s\n' % entry if entry else ''))
        return 'src/u.c'

    def program(self, folder, name='mwshc.exe'):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), 'wb') as f:
            f.write(BYTES)


class Which(Repo):
    def test_a_unit_in_a_codewarrior_range_is_codewarriors(self):
        self.assertEqual(equiv.compiler_of(self.unit()), 'codewarrior')

    def test_any_other_file_is_shcs(self):
        self.assertEqual(equiv.compiler_of(self.unit(entry='')), 'shc')


class Where(Repo):
    def test_a_program_under_the_sdk_is_under_sdk(self):
        self.program('sdk/cw/Tools')
        self.assertEqual(equiv.codewarrior_at('t1'), ('/sdk/cw/Tools/mwshc.exe', []))

    def test_a_program_of_the_folder_of_releases_is_under_sdkroot_and_mounted(self):
        self.program('all/r11b/Tools')
        os.environ['DC_SDK_ROOT'] = os.path.join(self.repo, 'all')
        at, mounts = equiv.codewarrior_at('t1')
        self.assertEqual(at, '/sdkroot/r11b/Tools/mwshc.exe')
        self.assertEqual(mounts, ['-v', os.path.join(self.repo, 'all') + ':/sdkroot:ro'])

    def test_a_program_that_is_not_there_ends_the_run_by_name(self):
        with self.assertRaises(SystemExit) as stop:
            equiv.codewarrior_at('t1')
        self.assertIn('CodeWarrior t1', str(stop.exception))


class Steps(Repo):
    def steps(self):
        return equiv.codewarrior_steps(self.unit(), 'u.1', '/sdk/cw/Tools/mwshc.exe', 'bin', ['-inline', 'off'])

    def test_codewarrior_compiles_the_file_to_an_object(self):
        said = self.steps()
        self.assertIn('wibo "/sdk/cw/Tools/mwshc.exe" ', said)
        self.assertIn(' -o build/equiv/u.o src/u.c ', said)

    def test_its_own_options_come_first_and_the_ranges_after_them(self):
        said = self.steps()
        for option in equiv.CW_FLAGS.split():
            self.assertIn(' %s ' % option, said)
        self.assertLess(said.index(equiv.CW_FLAGS), said.index(' -inline off '), "the range's options are read last")
        self.assertNotIn('-cpu=sh4', said.split('asmsh')[0], "none of SHC's flags reach CodeWarrior")

    def test_the_object_is_read_into_source_and_assembled_as_the_units_object(self):
        said = self.steps()
        self.assertIn('python3 -I /cwtools/cw_object.py build/equiv/u.o build/equiv/u.s', said)
        self.assertIn('asmsh.exe" "build\\equiv\\u.s" -object="build\\equiv\\u.obj"', said)
        self.assertLess(said.index('mwshc.exe'), said.index('cw_object.py'))
        self.assertLess(said.index('cw_object.py'), said.index('asmsh.exe'))


class Line(Repo):
    def test_the_entry_names_codewarrior_and_its_release(self):
        self.assertEqual(equiv.proved_with(self.unit()), 'compiled with `codewarrior` t1, `%s -inline off`' % equiv.CW_FLAGS)


if __name__ == '__main__':
    unittest.main()
