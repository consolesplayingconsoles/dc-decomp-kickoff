#!/usr/bin/env python3
"""The build from C compiles each file the way it was proven (scripts/tools/8-build/cbuild.py, settings and the compile step).

The check compiles a unit with the release and the options its header or its range names (scripts/tools/common/compiler_scan.py,
settled). A build that compiled it with the flags of every other file would hold code nobody checked. So the build asks the
same place for each file, and a file with a setting of its own is never merged with others. A stand-in for wibo records what
the compiler would have been run with; nothing is compiled.

    settings   the files that are not compiled as every other: their compiler's folder and their flags, over the build's flags
    compile    the compile step runs each of those with its own compiler and flags, and every other file as before
    own        a file with a setting of its own is told apart, for the step that merges files

No game data, no compiler. Stdlib only.
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')
FLAGS = '-cpu=sh4 -fpu=single -size -include=build\\\\cbuild\\\\src,src'


class CbuildSettings(unittest.TestCase):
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
        self.repo = tempfile.mkdtemp(prefix='cbuild_settings')
        self.addCleanup(shutil.rmtree, self.repo, True)
        os.chdir(self.repo)
        open('layout.txt', 'w').write('game 0C020000 0C030000\n')
        open('functions.txt', 'w').write('F 0c020000 16 f\n')
        open('BASE', 'w').write('0C020000\n')
        open('compiler_scan.txt', 'w').write('default game shc 9.9r11\ndefault sdk shc 9.9r11\n')
        open('1ST_READ.BIN', 'wb').write(b'\x09\x00' * 0x40)
        for folder, release in (('bin', b'11'), ('old', b'04')):
            os.makedirs(os.path.join('sdk', folder))
            with open(os.path.join('sdk', folder, 'shc.exe'), 'wb') as f:
                f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release' + release + b')')
        os.environ['SDK_PATH'] = os.path.join(self.repo, 'sdk')
        os.makedirs('build/cbuild/src')
        for stem, words in (('gen_a', None), ('plain', ''), ('fast', ' -speed'), ('older', ' @shc 9.9r04 -fpu=mixed')):
            with open('build/cbuild/src/%s.c' % stem, 'w') as f:
                f.write(('' if words is None else '/* @unit 0C020000-0C020010%s */\n' % words) + 'int f(void) { return 1; }\n')
        sys.path.insert(0, os.path.join(TOOLS, '8-build'))
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        import cbuild
        self.cbuild = cbuild

    def test_only_the_files_with_a_setting_of_their_own_are_listed(self):
        got = self.cbuild.settings(['gen_a', 'plain', 'fast', 'older'], FLAGS)
        self.assertEqual(sorted(got), ['fast', 'older'], 'a file with no header word about the compile is compiled as every other')

    def test_an_option_is_laid_over_the_builds_flags(self):
        folder, flags, _ = self.cbuild.settings(['fast'], FLAGS)['fast']
        self.assertEqual(folder, '/sdk/bin', 'the repo\'s own compiler, where the container has it')
        self.assertEqual(flags, '-cpu=sh4 -fpu=single -include=build\\\\cbuild\\\\src,src -speed', 'the build\'s include stays')

    def test_a_release_is_the_folder_of_the_compiler_that_says_so(self):
        folder, flags, _ = self.cbuild.settings(['older'], FLAGS)['older']
        self.assertEqual(folder, '/sdk/old')
        self.assertNotIn('-fpu=single', flags.split(), 'mixed: the build\'s -fpu=single is left out')
        self.assertNotIn('-fpu=mixed', flags.split())

    def test_the_flags_without_the_optimizer_follow(self):
        _, flags, plain = self.cbuild.settings(['fast'], FLAGS + ' -goptimize', FLAGS)['fast']
        self.assertIn('-goptimize', flags.split())
        self.assertNotIn('-goptimize', plain.split())
        self.assertIn('-speed', plain.split())

    def test_the_compile_step_runs_each_file_its_own_way(self):
        os.mkdir('fake')
        with open('fake/wibo', 'w') as f:               # records its arguments on one line, and makes nothing
            f.write('#!/bin/sh\nprintf "%%s\\n" "$SHC_LIB $*" >> "%s/ran.txt"\n' % self.repo)
        os.chmod('fake/wibo', os.stat('fake/wibo').st_mode | stat.S_IEXEC)
        stems = ['plain', 'fast', 'older']
        self.cbuild.write_settings(self.cbuild.settings(stems, FLAGS))
        open('build/cbuild/list.txt', 'w').write('\n'.join(stems) + '\n')
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'], REL='bin', TW='Z:\\sdk\\bin',
                   FLAGS=FLAGS, FLAGS_PLAIN='', OBJD='obj', PIECES='0', LIST='build/cbuild/list.txt')
        subprocess.run(['bash', '-c', self.cbuild.COMPILE], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ran = {}
        for line in open('ran.txt').read().splitlines():
            for stem in stems:
                if '\\%s.c' % stem in line:
                    ran[stem] = line.split()
        self.assertEqual(sorted(ran), sorted(stems), 'every file was compiled')
        self.assertEqual(ran['plain'][:2], ['Z:\\sdk\\bin', '/sdk/bin/shc.exe'])
        self.assertIn('-size', ran['plain'])
        self.assertEqual(ran['fast'][:2], ['Z:\\sdk\\bin', '/sdk/bin/shc.exe'])
        self.assertIn('-speed', ran['fast'])
        self.assertNotIn('-size', ran['fast'])
        self.assertEqual(ran['older'][:2], ['Z:\\sdk\\old', '/sdk/old/shc.exe'], 'the compiler and its own folder for its headers')
        self.assertNotIn('-fpu=single', ran['older'])

    def test_a_file_with_a_setting_of_its_own_is_told_apart(self):
        self.assertEqual([s for s in ('gen_a', 'plain', 'fast', 'older') if self.cbuild.own_setting(s)], ['fast', 'older'])


if __name__ == '__main__':
    unittest.main()
