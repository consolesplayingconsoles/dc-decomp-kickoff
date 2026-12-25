#!/usr/bin/env python3
"""The comparer compiles a unit with what the unit is built with (scripts/tools/common/fcmp.py).

It asks the place the build and the check ask (scripts/tools/common/compiler_scan.py, settled): the header's release and
options, else the range's, laid over the build's flags. A stand-in for wibo records what the compiler would have been run
with; nothing is compiled.

    flags      a plain unit gets the build's flags; an option replaces the flag it contradicts; a range's options count
    release    `@shc <release>` runs the compiler under SDK_PATH that says it is that release; one not there is refused by name
    words      `@shc` and its release are never handed to the compiler as options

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


class FcmpCompiler(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='fcmp_compiler')
        self.addCleanup(shutil.rmtree, self.repo, True)
        for folder, release in (('bin', b'11'), ('old', b'04')):          # the repo's tools, and another compiler in the SDK
            os.makedirs(os.path.join(self.repo, 'sdk', folder))
            with open(os.path.join(self.repo, 'sdk', folder, 'shc.exe'), 'wb') as f:
                f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release' + release + b')')
        with open(os.path.join(self.repo, '.env'), 'w') as f:
            f.write('SDK_PATH="%s/sdk"\n' % self.repo)
        os.mkdir(os.path.join(self.repo, 'src'))
        os.mkdir(os.path.join(self.repo, 'fake'))
        wibo = os.path.join(self.repo, 'fake', 'wibo')
        with open(wibo, 'w') as f:                  # records its arguments, one per line, and makes nothing
            f.write('#!/bin/sh\nfor a in "$@"; do echo "$a"; done >> "%s/ran.txt"\n' % self.repo)
        os.chmod(wibo, os.stat(wibo).st_mode | stat.S_IEXEC)

    def ran(self, words='', scan=None):
        """(the words the compiler was run with, what the comparer printed) for a unit with these header words."""
        with open(os.path.join(self.repo, 'src', 'u.c'), 'w') as f:
            f.write('/* @unit 0C010000-0C010040%s */\nint f(void) { return 1; }\n' % (' ' + words if words else ''))
        with open(os.path.join(self.repo, 'compiler_scan.txt'), 'w') as f:
            f.write('default game shc 9.9r11\ndefault sdk shc 9.9r11\n' + (scan or ''))
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'])
        for name in ('SDK_PATH', 'FCMP_DIR'):
            env.pop(name, None)
        done = subprocess.run([sys.executable, FCMP, 'src/u.c'], cwd=self.repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        log = os.path.join(self.repo, 'ran.txt')
        return (open(log).read().split('\n') if os.path.exists(log) else []), done.stdout

    def test_a_plain_unit_gets_the_builds_flags(self):
        words, _ = self.ran()
        flags = open(os.path.join(TOOLS, '1-2-baseline', 'shc_flags.txt')).read().split()
        for flag in flags:
            if not flag.startswith('-include='):
                self.assertIn(flag, words, 'the build\'s flag %s' % flag)
        self.assertTrue(words[0].endswith('/sdk/bin/shc.exe'), 'the repo\'s own compiler, got %s' % words[0])

    def test_an_option_replaces_the_flag_it_contradicts(self):
        words, _ = self.ran('-speed -fpu=mixed')
        self.assertIn('-speed', words)
        self.assertNotIn('-size', words)
        self.assertNotIn('-fpu=single', words, 'mixed is the compiler\'s own mode: the build\'s -fpu=single is left out')
        self.assertNotIn('-fpu=mixed', words, 'and the word itself is not a compiler option')

    def test_a_ranges_options_count(self):
        words, _ = self.ran(scan='8c010000 8c020000 shc 9.9r04 -round=zero\n')
        self.assertIn('-round=zero', words)
        self.assertNotIn('-round=nearest', words)
        self.assertTrue(words[0].endswith('/sdk/old/shc.exe'), 'the range\'s release, got %s' % words[0])

    def test_a_release_named_runs_the_compiler_that_says_so(self):
        words, _ = self.ran('@shc 9.9r04')
        self.assertTrue(words and words[0].endswith('/sdk/old/shc.exe'), 'got %s' % words[:1])
        self.assertNotIn('@shc', words)
        self.assertNotIn('9.9r04', words, 'the release is not handed to the compiler as an option')

    def test_the_release_the_repos_compiler_says_it_is_runs_it(self):
        words, _ = self.ran('@shc 9.9r11')
        self.assertTrue(words and words[0].endswith('/sdk/bin/shc.exe'), 'the repo\'s own compiler, got %s' % words[:1])

    def test_another_release_is_refused_by_name(self):
        words, said = self.ran('@shc 5.0r26')
        self.assertEqual(words, [], 'nothing is compiled with another release in its name')
        self.assertIn('5.0r26', said)


if __name__ == '__main__':
    unittest.main()
