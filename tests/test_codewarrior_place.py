#!/usr/bin/env python3
"""An entry that names CodeWarrior is compiled with CodeWarrior, found in the user's SDK (scripts/tools/common/compiler_scan.py).

A compiler is never replaced by another: what one compiler proves or builds says nothing of the code another makes. CodeWarrior
is in no archive the tools fetch from: it comes with the Katana SDK the user supplies (the command-line tools of one release,
the compiler plugin of another), and is known by its bytes, as an SHC release is.

    entry      a CodeWarrior range gives the compiler and the release it names, with its own options and none of SHC's
    place      the program of a release: the file of that name and those bytes under SDK_PATH or the folder of releases
    refused    a release whose program is not there, or is there with other bytes, ends the run and names it

No game data, no compiler. Stdlib only.
"""
import hashlib
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402

BYTES = b'a made-up compiler program'
TABLE = {'t1': ('driver', 'mwshc.exe', hashlib.sha256(BYTES).hexdigest())}


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='codewarrior_place')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.mkdir('src')
        for key in ('SDK_PATH', 'DC_SDK_ROOT'):
            was = os.environ.pop(key, None)
            if was is not None:
                self.addCleanup(os.environ.__setitem__, key, was)

    def program(self, folder, data=BYTES, name='MWSHC.EXE'):
        os.makedirs(folder)
        with open(os.path.join(folder, name), 'wb') as f:
            f.write(data)
        return os.path.join(self.repo, folder)


class Entry(Repo):
    def unit(self):
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040 */\nint f(void) { return 1; }\n')
        with open('compiler_scan.txt', 'w') as f:
            f.write('8c010000 8c020000 codewarrior t1 -O4\n')
        return compiler_scan.settled('src/u.c', ['-cpu=sh4', '-size'])

    def test_the_compiler_and_the_release_are_the_entrys(self):
        said = self.unit()
        self.assertEqual((said['compiler'], said['release']), ('codewarrior', 't1'), 'CodeWarrior is not swapped for another')

    def test_the_flags_are_its_own_and_none_of_shcs(self):
        self.assertEqual(self.unit()['flags'], ['-O4'], "SHC's flags mean nothing to CodeWarrior")


class Place(Repo):
    def test_the_program_is_found_under_the_sdk_whatever_the_case_of_its_name(self):
        there = self.program('sdk/any/where/Tools')
        self.assertEqual(compiler_scan.place_codewarrior('t1', os.path.join(self.repo, 'sdk'), table=TABLE),
                         os.path.join(there, 'MWSHC.EXE'))

    def test_the_program_is_found_in_the_folder_of_releases(self):
        os.mkdir('sdk')
        there = self.program('all/r11b/Tools')
        self.assertEqual(compiler_scan.place_codewarrior('t1', os.path.join(self.repo, 'sdk'), os.path.join(self.repo, 'all'),
                                                         table=TABLE), os.path.join(there, 'MWSHC.EXE'))

    def test_a_plugin_named_with_spaces_or_underscores_is_the_same_file(self):
        table = {'t2': ('plugin', 'MW C-C++ SH.dll', hashlib.sha256(BYTES).hexdigest())}
        there = self.program('sdk/Plugins', name='MW_C-C++_SH.dll')
        self.assertEqual(compiler_scan.place_codewarrior('t2', os.path.join(self.repo, 'sdk'), table=table),
                         os.path.join(there, 'MW_C-C++_SH.dll'))


class Refused(Repo):
    def refusal(self, release='t1'):
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.place_codewarrior(release, os.path.join(self.repo, 'sdk'), table=TABLE)
        return str(stop.exception)

    def test_a_program_that_is_not_there_ends_the_run_by_name(self):
        os.mkdir('sdk')
        said = self.refusal()
        self.assertIn('CodeWarrior t1', said)
        self.assertIn('mwshc.exe', said)

    def test_a_program_with_other_bytes_is_not_that_release(self):
        self.program('sdk/Tools', data=b'another program of the same name')
        self.assertIn('CodeWarrior t1', self.refusal())

    def test_a_release_the_table_does_not_know_ends_the_run_by_name(self):
        os.mkdir('sdk')
        self.assertIn('CodeWarrior r77', self.refusal('r77'))


class Table(unittest.TestCase):
    def test_the_table_knows_the_command_line_tools_and_the_plugin(self):
        kinds = {release: row[0] for release, row in compiler_scan.CODEWARRIOR.items()}
        self.assertEqual(kinds, {'r11b': 'driver', 'r9': 'plugin'})

    def test_each_row_names_a_program_and_its_bytes(self):
        for release, (_, name, sha) in compiler_scan.CODEWARRIOR.items():
            self.assertTrue(name.lower().endswith(('.exe', '.dll')), release)
            self.assertEqual(len(sha), 64, release)


if __name__ == '__main__':
    unittest.main()
