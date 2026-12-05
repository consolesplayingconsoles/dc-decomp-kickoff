#!/usr/bin/env python3
"""A C library function of the game named game_<name> is still that library function to the tools that know it by name. A native
port's setup names the game's own copies so (apart from the host's C library); the decomp's tools go on treating them alike.
No game data, no compiler. Stdlib only.

    place      scripts/tools/5-generated/sdk_place.py by_name: game_malloc goes with the compiler runtime, as malloc does;
               a game function that merely starts with game_ (game_tick) says no library
    printf     scripts/tools/5-generated/gen_equiv/gen_core.py printf_like: game_sprintf takes a format and a variable list,
               as sprintf does; game_tick does not
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')


def ask(module, expr):
    """the value of expr with the tool module imported, in a process of its own, in an empty repo"""
    tmp = tempfile.mkdtemp(prefix='game_prefix')
    with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
        f.write(b'\x09\x00' * 64)
    with open(os.path.join(tmp, 'BASE'), 'w') as f:
        f.write('8C010000\n')
    with open(os.path.join(tmp, 'functions.txt'), 'w') as f:
        f.write('F 8c010000 128 stubfn\n')
    code = 'import sys; sys.path.insert(0, %r); import toolpath; import %s as m; print(%s)' % (TOOLS, module, expr)
    r = subprocess.run([sys.executable, '-c', code], cwd=tmp, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


class GamePrefix(unittest.TestCase):
    def test_place(self):
        self.assertEqual(ask('sdk_place', "[m.by_name(n) for n in ('malloc', 'game_malloc', 'game_tick')]"),
                         "['runtime', 'runtime', None]")

    def test_printf(self):
        self.assertEqual(ask('gen_core', "[m.printf_like(n) for n in ('sprintf', 'game_sprintf', 'nlPrintf', 'game_tick')]"),
                         '[True, True, True, False]')


if __name__ == '__main__':
    unittest.main()
