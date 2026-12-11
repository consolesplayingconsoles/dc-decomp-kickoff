#!/usr/bin/env python3
"""A callee whose address has several names is judged by all of them when a case fills through the word at SP
(scripts/tools/sim/equiv.py stack_fills). No game data, no compiler. Stdlib only.

functions.txt gives an address one name and symbols.txt may give it others (C carried from another game calls it by the name it
had there). The definition is under one of them. Asked by the last name alone, a callee defined with a stack argument looked
like one with no definition that reads no stack word, the fill was refused, and every case of its caller was set aside.

    a definition that reads a stack word, and a second name      the fill is made
    a definition that reads none, and a second name              no fill, as before
    two names, no definition, the code reads a stack word        the fill is made, whichever name is asked
    two names, no definition, the code reads none                no fill
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
SRC = (b'int five(int a4, int a5, int a6, int a7, int a8)\n{\n    return a4 + a5 + a6 + a7 + a8;\n}\n'
       b'int one(int a4)\n{\n    return a4;\n}\n')
SCRIPT = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/sim']
import toolpath, equiv
table = {'five': 0x0C010100, 'one': 0x0C010200, 'bare_a': 0x0C010300, 'none_a': 0x0C010400,
         'five_other': 0x0C010100, 'one_other': 0x0C010200, 'bare_b': 0x0C010300, 'none_b': 0x0C010400}
sf = equiv.stack_fills(table, reads=lambda n: {'bare_a': 1}.get(n, 0))
for n in ('five', 'one', 'bare_a', 'none_a'):
    print(n, sf(table[n]))
'''


class TestStackFillNames(unittest.TestCase):
    def test_every_name_of_the_address_is_asked(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        os.makedirs(os.path.join(tmp, 'src'))
        for name, data in (('BASE', b'0C010000\n'), ('functions.txt', b''), (os.path.join('src', 't.c'), SRC)):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, '-c', SCRIPT], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        got = dict(l.split(' ', 1) for l in r.stdout.strip().split('\n') if ' ' in l)
        self.assertEqual(got, {'five': 'True', 'one': 'False', 'bare_a': 'True', 'none_a': 'False'}, r.stdout)


if __name__ == '__main__':
    unittest.main()
