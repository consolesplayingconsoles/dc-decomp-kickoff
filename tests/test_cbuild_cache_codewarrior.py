#!/usr/bin/env python3
"""A cached object of a CodeWarrior file is not reused once what made it has changed (scripts/tools/8-build/cbuild.py, object_key).

The build from C keeps each file's object and restores it when nothing the object depends on has changed. For a CodeWarrior
file that is more than the C, its headers and the options: the compiler's program, the header of SHC's built-ins given before
the source (scripts/tools/common/cw_builtins.h) and the reader that turns CodeWarrior's object into assembly source
(scripts/tools/common/cw_object.py). A change to any of them used to restore the old object, so a build said to hold a fix
held none of it.

    header     a change to the built-ins header gives the file another key
    reader     so does a change to the reader of the object
    program    so does another compiler program at the same place
    shc        a file SHC compiles keeps its key through all three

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


class CacheKey(unittest.TestCase):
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
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix='cbuild_cw_cache'))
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

    def keys(self):
        own = self.cbuild.settings(['plain', 'theirs'], FLAGS)
        out = {}
        for stem in ('plain', 'theirs'):
            text = open('build/cbuild/src/%s.c' % stem, 'rb').read()
            out[stem] = self.cbuild.object_key(stem, text, own, FLAGS, '', 'the-compiler')
        return out

    def beside(self):
        """Copies of the two files of the tools, for the test to change."""
        os.makedirs('beside')
        reads = []
        for name, text in (('cw_builtins.h', '/* built-ins */\n'), ('cw_object.py', '# reader\n')):
            with open(os.path.join('beside', name), 'w') as f:
                f.write(text)
            reads.append(os.path.join(self.repo, 'beside', name))
        patch = mock.patch.object(self.cbuild, 'CW_READS', reads)
        patch.start()
        self.addCleanup(patch.stop)
        return reads

    def test_a_change_to_the_builtins_header_gives_a_codewarrior_file_another_key(self):
        header, _ = self.beside()
        before = self.keys()
        with open(header, 'a') as f:
            f.write('static inline int _builtin_new(void) { return 0; }\n')
        after = self.keys()
        self.assertNotEqual(before['theirs'], after['theirs'], 'the object was compiled with the header as it was')
        self.assertEqual(before['plain'], after['plain'], 'SHC is not given that header')

    def test_a_change_to_the_reader_of_the_object_gives_it_another_key(self):
        _, reader = self.beside()
        before = self.keys()
        with open(reader, 'a') as f:
            f.write('# reads it another way\n')
        after = self.keys()
        self.assertNotEqual(before['theirs'], after['theirs'], 'the cached assembly source was written by the reader as it was')
        self.assertEqual(before['plain'], after['plain'])

    def test_another_compiler_program_gives_it_another_key(self):
        self.beside()
        before = self.keys()
        with open('sdk/cw/mwshc.exe', 'wb') as f:
            f.write(BYTES + b' of another build')
        compiler_scan = sys.modules['compiler_scan']
        with mock.patch.object(compiler_scan, 'CODEWARRIOR',
                               {'t1': ('driver', 'mwshc.exe', hashlib.sha256(BYTES + b' of another build').hexdigest())}):
            after = self.keys()
        self.assertNotEqual(before['theirs'], after['theirs'], 'the same place, another program')
        self.assertEqual(before['plain'], after['plain'])

    def test_the_same_inputs_give_the_same_key(self):
        self.beside()
        self.assertEqual(self.keys(), self.keys(), 'or nothing would ever be restored')


if __name__ == '__main__':
    unittest.main()
