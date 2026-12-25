#!/usr/bin/env python3
"""When the matching build compiles a C unit again (template/build.sh). An object is kept from one build to the next; it is
made again when anything it was made from is newer: the unit, a header in src/, the flags, what compiler_scan.txt says of
the compiler, and for a CodeWarrior unit the built-ins it is given and the reader of its object. The line that decides is
taken from build.sh and run in bash on made-up files. No game data, no compiler. Stdlib only.

    kept       nothing newer than the object: not compiled
    unit       the C file newer: compiled (as before)
    scan       compiler_scan.txt newer: compiled
    flags      the flags file newer: compiled
    builtins   tools/common/cw_builtins.h newer: compiled
    reader     tools/common/cw_object.py newer: compiled
    absent     a repo with no compiler_scan.txt: not compiled for that
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD, NEW = 1000000000, 1000000100


class Recompile(unittest.TestCase):
    def setUp(self):
        text = open(os.path.join(ROOT, 'template', 'build.sh')).read()
        m = re.search(r'^\s*(if \[ ! -f "\$o" \] \|\| \[ "src/\$name\.c" -nt "\$o" \].*; then)$', text, re.M)
        self.assertTrue(m, 'the line of build.sh that decides whether a unit is compiled')
        self.line = m.group(1)
        self.repo = tempfile.mkdtemp(prefix='recompile')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.files = {'unit': 'src/u.c', 'scan': 'compiler_scan.txt', 'flags': 'tools/1-2-baseline/shc_flags.txt',
                      'builtins': 'tools/common/cw_builtins.h', 'reader': 'tools/common/cw_object.py', 'object': 'build/obj/c_u.obj'}
        for path in self.files.values():
            self.put(path, OLD)
        os.utime(os.path.join(self.repo, 'src'), (OLD, OLD))
        self.put(self.files['object'], OLD + 50)

    def put(self, path, when):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'w').close()
        os.utime(full, (when, when))
        if path.startswith('src/'):
            os.utime(os.path.dirname(full), (OLD, OLD))

    def compiled(self):
        script = 'R=.; name=u; o=build/obj/c_u.obj; ff="$R/tools/1-2-baseline/shc_flags.txt"\n%s echo yes; else echo no; fi\n' % self.line
        return subprocess.run(['bash', '-c', script], cwd=self.repo, stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()

    def test_nothing_newer_keeps_the_object(self):
        self.assertEqual(self.compiled(), 'no')

    def test_a_newer_unit_is_compiled(self):
        self.put(self.files['unit'], NEW)
        self.assertEqual(self.compiled(), 'yes')

    def test_a_newer_compiler_file_compiles_it_again(self):
        self.put(self.files['scan'], NEW)
        self.assertEqual(self.compiled(), 'yes')

    def test_newer_flags_compile_it_again(self):
        self.put(self.files['flags'], NEW)
        self.assertEqual(self.compiled(), 'yes')

    def test_newer_builtins_compile_it_again(self):
        self.put(self.files['builtins'], NEW)
        self.assertEqual(self.compiled(), 'yes')

    def test_a_newer_reader_compiles_it_again(self):
        self.put(self.files['reader'], NEW)
        self.assertEqual(self.compiled(), 'yes')

    def test_a_repo_with_no_compiler_file_keeps_the_object(self):
        os.remove(os.path.join(self.repo, self.files['scan']))
        self.assertEqual(self.compiled(), 'no')


if __name__ == '__main__':
    unittest.main()
