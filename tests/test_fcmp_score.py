#!/usr/bin/env python3
"""The comparer's score counts every instruction of a function (scripts/tools/common/fcmp.py --score).

The score is the number of instructions the C's code and the original's do not have in common; the searches that
reword a function keep the wording with the lower score. A function may hold a literal pool in the middle of its code,
with a branch over it. Both sides are read past such a pool, and the pool's words are no instructions on either side.

    whole       the same code with a pool in the middle scores 0, whatever the pool holds
    behind      a difference behind the pool is counted

A stand-in for wibo hands the comparer what the compiler, the assembler and the linker would have written: the
instruction words are written in the test. No game data, no compiler. Stdlib only.
"""
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
FCMP = os.path.join(TOOLS, 'common', 'fcmp.py')

# mov.l pool,r1; add #1,r1; bra over the pool; nop; the pool's long; rts; <the last word>
HEAD = (0xD101, 0x7101, 0xA002, 0x0009)
SOURCE = """          .SECTION    P,CODE,ALIGN=4
_f:                              ; function: f
          MOV.L       L10,R1
          ADD         #1,R1
          BRA         L11
          NOP
L10:
          .DATA.L     H'0DEAD000
L11:
          RTS
          %s
          .END
"""


def image(pool, last):
    return struct.pack('<4HI2H', *(HEAD + (pool, 0x000B, last)))


class FcmpScore(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='fcmp_score')
        self.addCleanup(shutil.rmtree, self.repo, True)
        os.makedirs(os.path.join(self.repo, 'sdk', 'bin'))
        for name in ('shc.exe', 'asmsh.exe', 'lnk.exe', 'elf2bin.exe'):
            with open(os.path.join(self.repo, 'sdk', 'bin', name), 'wb') as f:
                f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        for folder in ('src', 'fake', 'made'):
            os.mkdir(os.path.join(self.repo, folder))
        self.write('.env', 'SDK_PATH="%s/sdk"\n' % self.repo)
        self.write('compiler_scan.txt', 'default game shc 9.9r11\ndefault sdk shc 9.9r11\n')
        self.write('BASE', '0C010000\n')
        self.write('functions.txt', 'F 0c010000 16 f\n')
        self.write('src/u.c', '/* @unit 0C010000-0C010010 */\nint f(void) { return 1; }\n')
        self.write('made/u.obj', '')
        self.write('made/u.map', "_f                                H'0E100000\n")
        wibo = self.write('fake/wibo', '#!/bin/sh\ncp "%s"/made/* build/fc/\n' % self.repo)      # what the tools would write
        os.chmod(wibo, os.stat(wibo).st_mode | stat.S_IEXEC)

    def write(self, name, content):
        path = os.path.join(self.repo, name)
        with open(path, 'wb' if isinstance(content, bytes) else 'w') as f:
            f.write(content)
        return path

    def score(self, mine_last, mine_word, original):
        """The score the comparer prints for f: the C's last instruction and its word, against the original's bytes."""
        self.write('made/u.s', SOURCE % mine_last)
        self.write('made/u.bin', image(0x0DEAD000, mine_word))
        self.write('1ST_READ.BIN', original)
        env = dict(os.environ, PATH=os.path.join(self.repo, 'fake') + os.pathsep + os.environ['PATH'])
        for name in ('SDK_PATH', 'FCMP_DIR'):
            env.pop(name, None)
        done = subprocess.run([sys.executable, FCMP, 'src/u.c', '--score'], cwd=self.repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        found = re.search(r'^SCORE f (\d+)$', done.stdout, re.M)
        self.assertTrue(found, 'a SCORE line for f, got:\n%s' % done.stdout)
        return int(found.group(1))

    def test_the_same_code_with_a_pool_in_the_middle_scores_0(self):
        got = self.score('NOP', 0x0009, image(0x12345678, 0x0009))
        self.assertEqual(got, 0, 'six instructions on each side, all the same; the pool holds another long and is no instruction')

    def test_a_difference_behind_the_pool_is_counted(self):
        got = self.score('ADD         #1,R1', 0x7101, image(0x12345678, 0x0009))
        self.assertEqual(got, 2, 'the last instruction differs: one of the C\'s and one of the original\'s are not in common')


if __name__ == '__main__':
    unittest.main()
