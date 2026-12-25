#!/usr/bin/env python3
"""The comparer compiles a CodeWarrior unit with CodeWarrior (scripts/tools/common/fcmp.py).

A unit in a CodeWarrior range is compared as CodeWarrior compiles it, never as SHC would: the comparison is of the code the
build makes. CodeWarrior comes with the user's SDK; when it is not there the comparer stops and names it, and compiles
nothing in its place. A stand-in for wibo records what would have been run.

    refused    CodeWarrior is not in the SDK: the comparer says which, and no compiler is run

No game data, no compiler. Stdlib only.
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
FCMP = os.path.join(TOOLS, 'common', 'fcmp.py')


class FcmpCodeWarrior(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='fcmp_codewarrior')
        self.addCleanup(shutil.rmtree, self.repo, True)
        os.makedirs(os.path.join(self.repo, 'sdk', 'bin'))
        with open(os.path.join(self.repo, 'sdk', 'bin', 'shc.exe'), 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        with open(os.path.join(self.repo, '.env'), 'w') as f:
            f.write('SDK_PATH="%s/sdk"\n' % self.repo)
        os.mkdir(os.path.join(self.repo, 'src'))
        os.mkdir(os.path.join(self.repo, 'fake'))
        wibo = os.path.join(self.repo, 'fake', 'wibo')
        with open(wibo, 'w') as f:                  # records its arguments, one per line, and makes nothing
            f.write('#!/bin/sh\nfor a in "$@"; do echo "$a"; done >> "%s/ran.txt"\n' % self.repo)
        os.chmod(wibo, os.stat(wibo).st_mode | stat.S_IEXEC)
        with open(os.path.join(self.repo, 'src', 'u.c'), 'w') as f:
            f.write('/* @unit 0C010000-0C010040 */\nint f(void) { return 1; }\n')
        with open(os.path.join(self.repo, 'compiler_scan.txt'), 'w') as f:
            f.write('8c010000 8c020000 codewarrior r11b\n')

    def test_codewarrior_that_is_not_there_is_named_and_nothing_is_compiled(self):
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'])
        for name in ('SDK_PATH', 'FCMP_DIR', 'DC_SDK_ROOT'):
            env.pop(name, None)
        done = subprocess.run([sys.executable, FCMP, 'src/u.c'], cwd=self.repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertIn('CodeWarrior r11b', done.stdout)
        self.assertNotIn('SHC r11b', done.stdout, 'it is not looked for as an SHC release')
        self.assertFalse(os.path.exists(os.path.join(self.repo, 'ran.txt')), 'no compiler was run in its place')


if __name__ == '__main__':
    unittest.main()
