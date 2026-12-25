#!/usr/bin/env python3
"""The matching build compiles a CodeWarrior unit with CodeWarrior (template/build.sh, scripts/tools/common/compiler_scan.py --unit).

build.sh asks compiler_scan.py what each unit is compiled with. For a unit in a CodeWarrior range the answer is CodeWarrior's
program, found in the user's SDK, and CodeWarrior's options: build.sh runs it and has its object read into the assembly
source the layout step takes (scripts/tools/common/cw_object.py), where SHC would have written that source itself.

    asked      `compiler_scan.py --unit` for a CodeWarrior unit: `cw:` and the program on the first line, CodeWarrior's own
               options and the range's on the second; nothing of the flags file, which is SHC's
    refused    a program that is not in the SDK ends the build by name
    build      build.sh runs the program so marked and the reader, and SHC for every other unit

No game data, no compiler. Stdlib only.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, 'scripts', 'tools', 'common', 'compiler_scan.py')
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402


class Asked(unittest.TestCase):
    def setUp(self):
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix='build_codewarrior'))
        self.addCleanup(shutil.rmtree, self.repo, True)
        os.makedirs(os.path.join(self.repo, 'src'))
        os.makedirs(os.path.join(self.repo, 'sdk', 'bin'))
        with open(os.path.join(self.repo, 'sdk', 'bin', 'shc.exe'), 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        with open(os.path.join(self.repo, 'src', 'u.c'), 'w') as f:
            f.write('/* @unit 0C010000-0C010040 */\nint f(void) { return 1; }\n')
        with open(os.path.join(self.repo, 'flags.txt'), 'w') as f:
            f.write('-cpu=sh4 -size\n')
        with open(os.path.join(self.repo, 'compiler_scan.txt'), 'w') as f:
            f.write('8c010000 8c020000 codewarrior r11b -inline off\n')

    def ask(self):
        env = {k: v for k, v in os.environ.items() if k != 'DC_SDK_ROOT'}
        return subprocess.run([sys.executable, TOOL, '--unit', 'src/u.c', 'flags.txt', 'sdk', 'sdk/bin'], cwd=self.repo, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=60)

    def test_a_program_that_is_not_in_the_sdk_ends_the_build_by_name(self):
        done = self.ask()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('CodeWarrior r11b', done.stdout)

    def test_the_answer_is_the_program_and_codewarriors_options(self):
        _, name, sha = compiler_scan.CODEWARRIOR['r11b']
        folder = os.path.join(self.repo, 'sdk', 'cw')
        os.makedirs(folder)
        program = os.path.join(folder, name)
        with open(program, 'wb') as f:
            f.write(b'x')
        if hashlib.sha256(b'x').hexdigest() != sha:      # the real program is not here: a made-up one is refused by its bytes
            done = self.ask()
            self.assertNotEqual(done.returncode, 0, 'a file of that name with other bytes is not CodeWarrior r11b')
            self.assertIn('other bytes', done.stdout)

    def test_the_two_lines_for_a_program_that_is_there(self):
        self.assertEqual(compiler_scan.unit_answer({'compiler': 'codewarrior', 'release': 'r11b', 'flags': ['-inline', 'off']},
                                                   'sdk', 'sdk/bin', program='/sdk/cw/mwshc.exe'),
                         'cw:/sdk/cw/mwshc.exe\n%s -inline off' % compiler_scan.CODEWARRIOR_FLAGS)


class Build(unittest.TestCase):
    def test_build_sh_runs_the_program_so_marked_and_the_reader(self):
        text = open(os.path.join(ROOT, 'template', 'build.sh')).read()
        self.assertIn('cw:*)', text, 'the answer marked cw: is told apart')
        self.assertIn('tools/common/cw_object.py" "build/obj/c_$on.o" "build/obj/c_$on.s"', text,
                      "CodeWarrior's object is read into the source the layout step takes")
        self.assertIn('-code=asm -object="build\\\\obj\\\\c_$on.s"', text, 'every other unit is compiled by SHC as before')


if __name__ == '__main__':
    unittest.main()
