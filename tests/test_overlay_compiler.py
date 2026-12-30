#!/usr/bin/env python3
"""What an overlay's C is compiled with (scripts/tools/common/compiler_scan.py, template/build.sh). An overlay is built and
checked in its own folder, overlays/<name>/, while the repo states its default compilers once, in compiler_scan.txt at its
root: C of an overlay that nothing in its folder speaks for takes them. The root's ranges are addresses of the main
executable, so they never speak for an overlay. No game data, no compiler. Stdlib only.

    default    no file in the overlay's folder: the root's default
    ranges     a range of the root around the unit's address: not the overlay's
    own        a range or a default in the overlay's own compiler_scan.txt: that one
    neither    no default anywhere: the run ends, saying so
    outside    a folder of a repo that has no overlays.tsv is no overlay: nothing is looked up
    rebuilt    the root's file newer than an object of the overlay: compiled again
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools'))
import toolpath  # noqa: E402,F401
import compiler_scan  # noqa: E402

DEFAULTS = 'default game shc 5.1r13\ndefault sdk shc 5.0r26\n'


class OverlayCompiler(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='overlay_compiler')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        self.put('overlays.tsv', 'stage\t0c900000\n')
        self.put('overlays/stage/src/u.c', '/* @unit 0C900000-0C900010 */\nint f(int a)\n{\n    return a;\n}\n')
        os.chdir(os.path.join(self.repo, 'overlays', 'stage'))

    def put(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w') as fp:
            fp.write(text)

    def release(self):
        return compiler_scan.settled('src/u.c', ['-cpu=sh4'])['release']

    def test_the_default_of_the_repo_speaks_for_an_overlay(self):
        self.put('compiler_scan.txt', DEFAULTS)
        self.assertEqual(self.release(), '5.1r13')

    def test_a_range_of_the_main_executable_does_not(self):
        self.put('compiler_scan.txt', DEFAULTS + '0c800000 0ca00000 shc 5.1r08\n')
        self.assertEqual(self.release(), '5.1r13')

    def test_a_range_of_the_overlay_speaks_for_it(self):
        self.put('compiler_scan.txt', DEFAULTS)
        self.put('overlays/stage/compiler_scan.txt', '0c900000 0c900100 shc 5.1r11\n')
        self.assertEqual(self.release(), '5.1r11')

    def test_a_default_of_the_overlay_wins_over_the_repo(self):
        self.put('compiler_scan.txt', DEFAULTS)
        self.put('overlays/stage/compiler_scan.txt', 'default game shc 5.1r11\n')
        self.assertEqual(self.release(), '5.1r11')

    def test_with_no_default_anywhere_the_run_ends(self):
        with self.assertRaises(SystemExit) as stop:
            self.release()
        self.assertIn('the default compiler of the game code is not defined', str(stop.exception.code))

    def test_a_folder_that_is_no_overlay_looks_nowhere_else(self):
        self.put('compiler_scan.txt', DEFAULTS)
        os.remove(os.path.join(self.repo, 'overlays.tsv'))
        with self.assertRaises(SystemExit):
            self.release()

    def test_a_newer_file_of_the_repo_compiles_the_overlay_again(self):
        self.put('compiler_scan.txt', DEFAULTS)
        with open(os.path.join(ROOT, 'template', 'build.sh')) as fp:
            m = re.search(r'^\s*(if \[ ! -f "\$o" \] \|\| \[ "src/\$name\.c" -nt "\$o" \].*; then)$', fp.read(), re.M)
        self.assertTrue(m, 'the line of build.sh that decides whether a unit is compiled')
        self.put('overlays/stage/build/obj/c_u.obj', '')
        old, new = 1000000000, 1000000100
        for path in ('src/u.c', 'src', 'build/obj/c_u.obj'):
            os.utime(path, (old, old))
        script = 'R=../..; name=u; o=build/obj/c_u.obj; ff=none\n%s echo yes; else echo no; fi\n' % m.group(1)
        said = []
        for when in (old, new):
            os.utime(os.path.join(self.repo, 'compiler_scan.txt'), (when, when))
            said.append(subprocess.run(['bash', '-c', script], stdout=subprocess.PIPE, universal_newlines=True).stdout.strip())
        self.assertEqual(said, ['no', 'yes'], 'kept while the file is older, compiled when it is newer')


if __name__ == '__main__':
    unittest.main()
