#!/usr/bin/env python3
"""The comparer gives CodeWarrior SHC's built-ins before the file (scripts/tools/common/fcmp.py), as the build and the check do.

C that calls a built-in by SHC's name (_builtin_fsrra ...) compiles under CodeWarrior only with tools/common/cw_builtins.h
given first (-prefix). The comparison is of the code the build makes, so the comparer passes the same file.

The tools are copied with a table that knows a made-up CodeWarrior, and a stand-in for wibo records what it was given.
No game data, no compiler. Stdlib only.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BYTES = b'a made-up compiler'


class FcmpBuiltins(unittest.TestCase):
    def test_the_builtins_are_given_before_the_file(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = os.path.realpath(tmp.name)

        def write(name, data):
            path = os.path.join(repo, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(data)
            return path

        shutil.copytree(TOOLS, os.path.join(repo, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        row = 't1\tdriver\tmwshc.exe\t%s\n' % hashlib.sha256(BYTES).hexdigest()
        write('tools/common/codewarrior-releases.tsv', row.encode())
        write('sdk/bin/shc.exe', b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        write('sdk/cw/mwshc.exe', BYTES)
        write('.env', ('SDK_PATH="%s/sdk"\n' % repo).encode())
        write('src/u.c', b'/* @unit 0C010000-0C010040 */\nfloat f(float x) { return _builtin_fsrra(x); }\n')
        write('compiler_scan.txt', b'8c010000 8c020000 codewarrior t1\n')
        wibo = '#!/bin/sh\nfor a in "$@"; do printf "%%s\\n" "$a"; done >> "%s/ran.txt"\n' % repo
        os.chmod(write('fake/wibo', wibo.encode()), 0o755)
        env = dict(os.environ, PATH=os.path.join(repo, 'fake') + os.pathsep + os.environ['PATH'])
        for name in ('SDK_PATH', 'FCMP_DIR', 'DC_SDK_ROOT', 'MWCCWRAP'):
            env.pop(name, None)
        done = subprocess.run([sys.executable, 'tools/common/fcmp.py', 'src/u.c'], cwd=repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertTrue(os.path.exists(os.path.join(repo, 'ran.txt')), 'the compiler was not run: ' + done.stdout)
        with open(os.path.join(repo, 'ran.txt')) as f:
            ran = f.read().splitlines()
        self.assertIn('-prefix', ran)
        given = ran[ran.index('-prefix') + 1]
        self.assertEqual(given, 'Z:' + os.path.join(repo, 'tools', 'common', 'cw_builtins.h').replace('/', '\\'))
        self.assertLess(ran.index('-prefix'), ran.index('build/fc/u.c'), 'before the file')


if __name__ == '__main__':
    unittest.main()
