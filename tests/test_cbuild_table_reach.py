"""cbuild.tables: a table the C reads as members of its first address is as long as the farthest member.

The original keeps a float, a pointer its code loads, then more floats; the C names the first address and reads the others as
`((struct o8_float *)0x0C020040)->v`. The table used to end at the pointer (the next address the code loads), so the build moved
the first float alone and the C read what came after it in the new place."""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')

C = """float f(void)
{
    return ((struct o0_float *)0x0C020040)->v + ((struct o8_float *)0x0C020040)->v;
}
"""


class TestTableReach(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        self.addCleanup(sys.path.__setitem__, slice(None), list(sys.path))
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        modules = dict(sys.modules)
        state = {n: dict(vars(m)) for n, m in modules.items() if (getattr(m, '__file__', None) or '').startswith(SCRIPTS)}

        def restore():
            for name in list(sys.modules):
                if name not in modules:
                    del sys.modules[name]
            sys.modules.update(modules)
            for name, saved in state.items():
                vars(modules[name]).clear()
                vars(modules[name]).update(saved)
        self.addCleanup(restore)
        for name in list(state):
            del sys.modules[name]          # the tools read the game's files when imported: this test's folder

    def tables(self, c, g):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        os.chdir(tmp)
        open('layout.txt', 'w').write('game 0C020000 0C030000\n')
        open('functions.txt', 'w').write('F 0c020000 %d f\nF %08x 16 g\n' % (g - 0x0C020000, g))
        open('BASE', 'w').write('0C020000\n')
        code = bytearray(b'\x09\x00' * 0x100)
        code[0:2] = b'\x10\xd1'                 # mov.l @(0x0C020044,pc),r1: the code loads the word after the first float
        code[0x38:0x3A] = b'\x0b\x00'           # rts
        open('1ST_READ.BIN', 'wb').write(bytes(code))
        os.makedirs('src')
        open('src/x.c', 'w').write(c)
        sys.path.insert(0, os.path.join(TOOLS, '8-build'))
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        import cbuild
        return cbuild.tables('src')[0]

    def test_table_runs_to_the_farthest_member(self):
        self.assertEqual([(s, e) for s, e, n, a in self.tables(C, 0x0C020100)], [(0x0C020040, 0x0C02004C)])

    def test_member_past_the_function_is_refused(self):
        with self.assertRaises(SystemExit) as e:
            self.tables(C, 0x0C020048)           # the next function starts inside what the C reads
        self.assertIn('0C020040', str(e.exception))


if __name__ == '__main__':
    unittest.main()
