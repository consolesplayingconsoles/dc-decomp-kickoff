#!/usr/bin/env python3
"""A link that fails is reported as one, whatever an earlier run left behind (scripts/tools/sim/equiv.py, compile_link).

The check compiles and links a file into build/equiv/<file>.elf, .bin and .map, and reads the last two back. A linker that
stops on an error writes none of them, and the files of an earlier run of the same file were still there: the check read that
older executable and judged the functions of code that is no longer the file's, or said they were not compiled.

    failed     a link that writes nothing: no executable is returned, and the linker's message is
    stale      the executable, the binary and the map of an earlier run are gone before the new run starts
    fresh      a link that writes its files is read as before

No game data, no compiler: a stand-in takes the container's place. Stdlib only.
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import equiv  # noqa: E402

STALE = b'the binary of an earlier run'


class Done(object):
    returncode = 0
    stdout = ''
    stderr = ''


class StaleLink(unittest.TestCase):
    def setUp(self):
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix='equiv_stale_link'))
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop('DC_SDK_ROOT', None)
        os.makedirs('sdk/bin')
        with open('sdk/bin/SHC.EXE', 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        os.environ['SDK_PATH'] = os.path.join(self.repo, 'sdk')
        with open('compiler_scan.txt', 'w') as f:
            f.write('default game shc 9.9r11\ndefault sdk shc 9.9r11\n')
        os.makedirs('src')
        with open('src/u.c', 'w') as f:
            f.write('int f(void) { return 1; }\n')
        os.makedirs('build/equiv')
        for kind, text in (('elf', b'an older executable'), ('bin', STALE), ('map', b"_f\n  H'0E100000\n")):
            with open('build/equiv/u.%s' % kind, 'wb') as f:
                f.write(text)

    def run_with(self, container):
        """compile_link with `container(me)` in the place of the container's run: me is the run's own name for its logs."""
        def stand_in(*args, **kwargs):
            container('u.%d' % os.getpid())
            return Done()
        with mock.patch.object(equiv.subprocess, 'run', stand_in):
            return equiv.compile_link('src/u.c', {})

    def test_a_link_that_writes_nothing_returns_no_executable_and_the_linkers_message(self):
        def failed(me):
            with open('build/equiv/%s.lnk.log' % me, 'w') as f:
                f.write('** 202 SYNTAX ERROR\n')
        code, said = self.run_with(failed)
        self.assertIsNone(code, 'the binary of an earlier run was read as this one')
        self.assertIn('202 SYNTAX ERROR', ' '.join(said), 'the linker said why')

    def test_the_files_of_an_earlier_run_are_gone_before_the_new_one_starts(self):
        seen = []

        def looks(me):
            seen.extend(k for k in ('elf', 'bin', 'map') if os.path.exists('build/equiv/u.%s' % k))
            with open('build/equiv/%s.lnk.log' % me, 'w') as f:
                f.write('** 202 SYNTAX ERROR\n')
        self.run_with(looks)
        self.assertEqual(seen, [], 'what the link and elf2bin write is theirs alone')

    def test_a_link_that_writes_its_files_is_read(self):
        def linked(me):
            with open('build/equiv/%s.lnk.log' % me, 'w') as f:
                f.write('')
            with open('build/equiv/u.bin', 'wb') as f:
                f.write(b'new code')
            with open('build/equiv/u.map', 'w') as f:
                f.write("_f\n  H'0E100000\n")
        code, syms = self.run_with(linked)
        self.assertEqual(code, b'new code')
        self.assertEqual(syms, {'_f': 0x0E100000})


if __name__ == '__main__':
    unittest.main()
