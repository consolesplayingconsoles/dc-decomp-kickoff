#!/usr/bin/env python3
"""retcheck: a prototype is not a use of the value. A file that only declares a function and calls it as a statement reads no
result; assigned, returned, compared or passed calls do. No game data. Stdlib only."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
# the tool reads the game's files from the current folder when it is imported: stand-ins in a temporary one. It is imported for this
# module's tests (setUpModule) and taken out again after them (tearDownModule): imported while the tests are collected, it stayed
# in sys.modules bound to this folder, and the tests that import it for a folder of their own got this one's BASE and bytes
_SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
_state = {}


def setUpModule():
    global retcheck
    _state.update(cwd=os.getcwd(), path=list(sys.path), modules=dict(sys.modules), tmp=tempfile.TemporaryDirectory())
    for name in [n for n, m in sys.modules.items() if (getattr(m, '__file__', None) or '').startswith(_SCRIPTS)]:
        del sys.modules[name]
    os.chdir(_state['tmp'].name)
    with open('1ST_READ.BIN', 'wb') as f:
        f.write(b'\x09\x00' * 64)
    with open('BASE', 'w') as f:
        f.write('8C010000\n')
    with open('functions.txt', 'w') as f:
        f.write('F 8c010000 128 stubfn\n')
    sys.path[:0] = [os.path.join(ROOT, '8-build'), ROOT]
    import toolpath  # noqa: F401
    import retcheck
    os.chdir(_state['cwd'])


def tearDownModule():
    for name in list(sys.modules):
        if name not in _state['modules']:
            del sys.modules[name]
    sys.modules.update(_state['modules'])
    sys.path[:] = _state['path']
    _state['tmp'].cleanup()


class Prototype(unittest.TestCase):
    def test_declarations_and_statements_use_nothing(self):
        text = ('int f(int, int);\nextern int f(int a4);\nunsigned int f(void);\nchar *f(int);\n'
                'void g(void)\n{\n    f(1, 2);\n}\n')
        self.assertFalse(retcheck.used_value('f', text))

    def test_values_read(self):
        for line in ('    x = f(1);', '    return f(1);', '    return (f(1));', '    if (f(1)) {', '    h(f(1));',
                     '    x = y * f(1);'):
            self.assertTrue(retcheck.used_value('f', 'int f(int);\n' + line + '\n'), line)


if __name__ == '__main__':
    unittest.main()
