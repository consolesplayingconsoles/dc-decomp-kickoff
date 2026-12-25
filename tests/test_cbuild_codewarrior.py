#!/usr/bin/env python3
"""The build from C compiles a CodeWarrior unit with CodeWarrior (scripts/tools/8-build/cbuild.py, settings and the compile step).

The check compiles a unit in a CodeWarrior range with the CodeWarrior of the user's SDK (scripts/tools/sim/equiv.py). The
build does the same, or it would hold code nobody checked: CodeWarrior with its own options, its object read into assembly
source (scripts/tools/common/cw_object.py), the source assembled where the link looks for the file's object. Stand-ins for
wibo and python3 record what would have been run; nothing is compiled.

    settings   a file in a CodeWarrior range: CodeWarrior's program as the container sees it, its own options with the
               range's after them and the build's folders of headers; none of SHC's flags
    compile    the compile step runs CodeWarrior, then the reader, then the assembler, in that order, and SHC not at all
    include    the check gives CodeWarrior the folder of the unit's headers too

No game data, no compiler. Stdlib only.
"""
import hashlib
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
BYTES = b'a made-up compiler program'


class CbuildCodeWarrior(unittest.TestCase):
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
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix='cbuild_codewarrior'))
        self.addCleanup(shutil.rmtree, self.repo, True)
        os.chdir(self.repo)
        open('layout.txt', 'w').write('game 0C020000 0C030000\n')
        open('functions.txt', 'w').write('F 0c020000 16 f\nF 0c020010 16 g\n')
        open('BASE', 'w').write('0C020000\n')
        open('1ST_READ.BIN', 'wb').write(b'\x09\x00' * 0x40)
        open('compiler_scan.txt', 'w').write('default game shc 9.9r11\ndefault sdk shc 9.9r11\n8c020000 8c020010 codewarrior t1 -inline off\n')
        os.makedirs('sdk/bin')
        with open('sdk/bin/shc.exe', 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        os.makedirs('sdk/cw')
        with open('sdk/cw/mwshc.exe', 'wb') as f:
            f.write(BYTES)
        os.environ['SDK_PATH'] = os.path.join(self.repo, 'sdk')
        os.environ.pop('DC_SDK_ROOT', None)
        os.makedirs('build/cbuild/src')
        for stem, head in (('plain', ''), ('theirs', '/* @unit 0C020000-0C020010 */\n')):
            with open('build/cbuild/src/%s.c' % stem, 'w') as f:
                f.write(head + 'int %s(void) { return 1; }\n' % ('f' if head else 'g'))      # g: outside the range
        sys.path.insert(0, os.path.join(TOOLS, '8-build'))
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        import compiler_scan
        table = mock.patch.object(compiler_scan, 'CODEWARRIOR', {'t1': ('driver', 'mwshc.exe', hashlib.sha256(BYTES).hexdigest())})
        table.start()
        self.addCleanup(table.stop)
        import cbuild
        import equiv
        self.cbuild, self.equiv = cbuild, equiv

    def test_a_file_in_a_codewarrior_range_is_set_to_codewarriors_program(self):
        program, _, plain = self.cbuild.settings(['plain', 'theirs'], FLAGS)['theirs']
        self.assertEqual(program, 'cw:/sdk/cw/mwshc.exe', 'marked as CodeWarrior, where the container has it')
        self.assertEqual(plain, '', 'there is no second try without the optimizer for CodeWarrior')

    def test_its_flags_are_codewarriors_then_the_ranges_then_the_folders_of_headers(self):
        flags = self.cbuild.settings(['theirs'], FLAGS)['theirs'][1]
        self.assertEqual(flags, self.equiv.CW_FLAGS + ' -inline off -Ibuild/cbuild/src -Isrc')
        self.assertNotIn('-cpu=sh4', flags, "none of SHC's flags")

    def test_the_compile_step_runs_codewarrior_the_reader_and_the_assembler(self):
        os.mkdir('fake')
        for name in ('wibo', 'python3'):                # each records its name and arguments on one line, and makes nothing
            with open('fake/' + name, 'w') as f:
                f.write('#!/bin/sh\nprintf "%%s\\n" "%s $*" >> "%s/ran.txt"\n' % (name, self.repo))
            os.chmod('fake/' + name, os.stat('fake/' + name).st_mode | stat.S_IEXEC)
        stems = ['plain', 'theirs']
        self.cbuild.write_settings(self.cbuild.settings(stems, FLAGS))
        open('build/cbuild/list.txt', 'w').write('\n'.join(stems) + '\n')
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'], REL='bin', TW='Z:\\sdk\\bin',
                   FLAGS=FLAGS, FLAGS_PLAIN='', OBJD='obj', PIECES='0', LIST='build/cbuild/list.txt')
        subprocess.run(['bash', '-c', self.cbuild.COMPILE], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ran = [l for l in open('ran.txt').read().splitlines() if 'theirs' in l]
        self.assertEqual(len(ran), 3, ran)
        self.assertTrue(ran[0].startswith('wibo /sdk/cw/mwshc.exe -lang c '), ran[0])
        self.assertTrue(ran[0].endswith(' -o build/cbuild/obj/theirs.o build/cbuild/src/theirs.c'), ran[0])
        self.assertEqual(ran[1], 'python3 -I /cwtools/cw_object.py build/cbuild/obj/theirs.o build/cbuild/obj/theirs.s')
        self.assertTrue(ran[2].startswith('wibo /sdk/bin/asmsh.exe build\\cbuild\\obj\\theirs.s -object=build\\cbuild\\obj\\theirs.obj'), ran[2])
        self.assertFalse([l for l in ran if 'shc.exe' in l and 'mwshc' not in l], 'SHC does not compile it')
        self.assertTrue([l for l in open('ran.txt').read().splitlines() if 'plain.c' in l and '/sdk/bin/shc.exe' in l],
                        'every other file is compiled as before')

    def test_the_reader_is_given_the_sections_the_build_gives_shc(self):
        """Each part of the game is compiled into a section of its own, constants beside the code: a CodeWarrior object left
        in P and C is not where the link puts that part."""
        os.mkdir('fake')
        for name in ('wibo', 'python3'):
            with open('fake/' + name, 'w') as f:
                f.write('#!/bin/sh\nprintf "%%s\\n" "%s $*" >> "%s/ran.txt"\n' % (name, self.repo))
            os.chmod('fake/' + name, os.stat('fake/' + name).st_mode | stat.S_IEXEC)
        flags = FLAGS + ' -section=p=PB2,c=PB2,d=D,b=B'
        self.cbuild.write_settings(self.cbuild.settings(['theirs'], flags))
        open('build/cbuild/list.txt', 'w').write('theirs\n')
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'], REL='bin', TW='Z:\\sdk\\bin',
                   FLAGS=flags, FLAGS_PLAIN='', OBJD='obj2', PIECES='0', LIST='build/cbuild/list.txt')
        subprocess.run(['bash', '-c', self.cbuild.COMPILE], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ran = open('ran.txt').read().splitlines()
        self.assertEqual(ran[1], 'python3 -I /cwtools/cw_object.py build/cbuild/obj2/theirs.o build/cbuild/obj2/theirs.s p=PB2,c=PB2,d=D,b=B')
        self.assertNotIn('-section', ran[0], "SHC's option is not CodeWarrior's")

    def plugin(self):
        """The file's range names a release whose compiler is a plugin, which is in the SDK."""
        import compiler_scan
        table = mock.patch.object(compiler_scan, 'CODEWARRIOR', {'t2': ('plugin', 'MW C-C++ SH.dll', hashlib.sha256(BYTES).hexdigest())})
        table.start()
        self.addCleanup(table.stop)
        os.makedirs('sdk/cw/Plugins')
        with open('sdk/cw/Plugins/MW C-C++ SH.dll', 'wb') as f:
            f.write(BYTES)
        with open('compiler_scan.txt', 'w') as f:
            f.write('8c020000 8c030000 codewarrior t2\n')
        return compiler_scan

    def test_a_plugin_is_marked_as_one_and_given_the_plugins_options(self):
        scan = self.plugin()
        program, flags, _ = self.cbuild.settings(['theirs'], FLAGS)['theirs']
        self.assertEqual(program, 'cwp:/sdk/cw/Plugins/MW C-C++ SH.dll')
        self.assertEqual(flags, scan.CODEWARRIOR_PLUGIN_FLAGS + ' -Ibuild/cbuild/src -Isrc')

    def test_the_compile_step_runs_a_plugin_through_the_wrapper(self):
        self.plugin()
        os.mkdir('fake')
        for name in ('wibo', 'python3'):                # each records its name and arguments on one line, and makes nothing
            with open('fake/' + name, 'w') as f:
                f.write('#!/bin/sh\nprintf "%%s\\n" "%s $*" >> "%s/ran.txt"\n' % (name, self.repo))
            os.chmod('fake/' + name, os.stat('fake/' + name).st_mode | stat.S_IEXEC)
        open('w.exe', 'w').close()
        self.cbuild.write_settings(self.cbuild.settings(['theirs'], FLAGS))
        open('build/cbuild/list.txt', 'w').write('theirs\n')
        wrapper = os.path.join(self.repo, 'w.exe')
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'], REL='bin', TW='Z:\\sdk\\bin',
                   FLAGS=FLAGS, FLAGS_PLAIN='', OBJD='obj', PIECES='0', LIST='build/cbuild/list.txt', MWCCWRAP=wrapper)
        subprocess.run(['bash', '-c', self.cbuild.COMPILE], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ran = open('ran.txt').read().splitlines()
        self.assertTrue(ran[0].startswith('wibo %s -dll /sdk/cw/Plugins/MW C-C++ SH.dll -pragma cplusplus off -lang c ' % wrapper), ran[0])
        self.assertTrue(ran[0].endswith(' -o build/cbuild/obj/theirs.o build/cbuild/src/theirs.c'), ran[0])
        self.assertIn('cw_object.py', ran[1])

    def test_a_wrapper_that_is_not_there_fails_the_file_and_nothing_is_compiled(self):
        self.plugin()
        self.cbuild.write_settings(self.cbuild.settings(['theirs'], FLAGS))
        open('build/cbuild/list.txt', 'w').write('theirs\n')
        env = dict(os.environ, REL='bin', TW='Z:\\sdk\\bin', FLAGS=FLAGS, FLAGS_PLAIN='', OBJD='obj', PIECES='0',
                   LIST='build/cbuild/list.txt', MWCCWRAP='/nowhere/w.exe')
        done = subprocess.run(['bash', '-c', self.cbuild.COMPILE], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True)
        self.assertIn('FAIL theirs', done.stdout)
        self.assertIn('/nowhere/w.exe', open('build/cbuild/log/theirs.log').read())

    def test_the_check_gives_codewarrior_the_folder_of_the_units_headers(self):
        os.mkdir('src')
        shutil.copy('build/cbuild/src/theirs.c', 'src/theirs.c')
        said = self.equiv.codewarrior_steps('src/theirs.c', 'theirs.1', '/sdk/cw/mwshc.exe', 'bin', [])
        self.assertIn(' -Isrc -prefix "Z:\\cwtools\\cw_builtins.h" -o build/equiv/theirs.o src/theirs.c ', said)


if __name__ == '__main__':
    unittest.main()
