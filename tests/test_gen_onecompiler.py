#!/usr/bin/env python3
"""The generator checks and writes the functions of one compiler together (scripts/tools/5-generated/gen_equiv/gen_pipe.py
compatible_groups). A C file is compiled by one compiler, and the range of compiler_scan.txt a function's address is in says
which built it: a batch checked in one scratch file, and a file written, hold functions of one compiler only. No compiler,
no game data. Stdlib only.

    split      functions of two compilers go to two groups, each in the order given
    one        functions of one compiler stay in one group
    nothing    a repo with its two defaults and no range groups as before
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x8C010000

SCRIPT = r'''
import sys
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core, gen_pipe
def item(n):
    return (n, 'int %s(void)\n{\n    return 0;\n}' % n, [{'r4': 0}], {})
print(';'.join(','.join(i[0] for i in g) for g in gen_pipe.compatible_groups([item(n) for n in sys.argv[1:]])))
'''


class OneCompiler(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='gen_onecompiler')
        self.addCleanup(shutil.rmtree, self.repo, True)
        open(os.path.join(self.repo, '1ST_READ.BIN'), 'wb').write(b'\x0b\x00\x09\x00' * 0x40)
        open(os.path.join(self.repo, 'BASE'), 'w').write('%08X\n' % BASE)
        open(os.path.join(self.repo, 'functions.txt'), 'w').write(
            'F %08x 4 cw_one\nF %08x 4 cw_two\nF %08x 4 plain_one\nF %08x 4 plain_two\n' % (BASE, BASE + 4, BASE + 0x80, BASE + 0x84))
        open(os.path.join(self.repo, 'compiler_scan.txt'), 'w').write('default game shc 5.1r13\ndefault sdk shc 5.1r13\n')
        for d in ('src', 'tests', 'build'):
            os.makedirs(os.path.join(self.repo, d))
        shutil.copytree(TOOLS, os.path.join(self.repo, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))

    def groups(self, *names):
        r = subprocess.run([sys.executable, '-B', '-c', SCRIPT] + list(names), cwd=self.repo, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True)
        return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stdout

    def scan(self):
        with open(os.path.join(self.repo, 'compiler_scan.txt'), 'a') as fp:
            fp.write('%08x %08x codewarrior r9\n' % (BASE, BASE + 0x40))

    def test_functions_of_two_compilers_go_to_two_groups(self):
        self.scan()
        self.assertEqual(self.groups('cw_one', 'plain_one', 'cw_two', 'plain_two'), 'cw_one,cw_two;plain_one,plain_two')

    def test_functions_of_one_compiler_stay_together(self):
        self.scan()
        self.assertEqual(self.groups('plain_two', 'plain_one'), 'plain_two,plain_one')

    def test_a_repo_with_its_defaults_alone_groups_as_before(self):
        self.assertEqual(self.groups('cw_one', 'plain_one', 'cw_two', 'plain_two'), 'cw_one,plain_one,cw_two,plain_two')


if __name__ == '__main__':
    unittest.main()
