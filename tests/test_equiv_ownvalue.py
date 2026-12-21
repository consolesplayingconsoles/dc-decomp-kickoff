#!/usr/bin/env python3
"""A stored address of the file's own function or data is compared by name (scripts/tools/sim/equiv.py, same).
No game data, no compiler. Stdlib only.

The compiled C runs at a scratch address, so a function or a table of its own file sits somewhere else than in the game. The
check already takes that into account for the target of a call, its arguments and the address of a write. The value was left
out: C that stores a pointer to a function or to data of its own file (a callback handed to a list, a table's address put in a
struct) wrote the scratch address where the original wrote the game's, and correct C was rejected.

    memory    a 4-byte write of the scratch address of an own name equals the original's write of the game's address
    device    the same for a 4-byte value sent to a device
    other     a value that is not the address of an own name is compared as it is
    narrow    a write of another size is compared as it is
"""
import os
import sys
import tempfile
import unittest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(SKILL, 'scripts', 'tools')

GAME, SCRATCH = 0x0C012340, 0x0E100020          # one name of the file: where the game has it, where the compiled C has it
BACK = {SCRATCH: GAME}


def run(writes=(), devices=()):
    return {'error': None, 'out': {'r0': '00000000', 'fr0': '00000000'}, 'calls': [], 'writes': [list(w) for w in writes],
            'devices': [list(d) for d in devices], 'cache': [], 'sr': None}


class TestOwnValue(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self.restore_modules, modules)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: F401
        sys.modules.pop('equiv', None)
        import equiv
        self.same = lambda a, b: equiv.same(a, b, ['r0', 'fr0'], BACK)

    @staticmethod
    def restore_modules(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]

    def test_stored_address_of_an_own_name(self):
        good, why = self.same(run(writes=[('0C800000', 4, '%08X' % GAME)]), run(writes=[('0C800000', 4, '%08X' % SCRATCH)]))
        self.assertTrue(good, 'the C stores its own name where the original stores the game\'s: %s' % why)

    def test_address_of_an_own_name_sent_to_a_device(self):
        good, why = self.same(run(devices=[('w', 'A05F8000', 4, '%08X' % GAME)]), run(devices=[('w', 'A05F8000', 4, '%08X' % SCRATCH)]))
        self.assertTrue(good, 'the C sends its own name where the original sends the game\'s: %s' % why)

    def test_another_value_is_compared_as_it_is(self):
        good, _ = self.same(run(writes=[('0C800000', 4, '%08X' % GAME)]), run(writes=[('0C800000', 4, '0E100024')]))
        self.assertFalse(good, 'a scratch address that is no name of the file is not the game\'s address')
        good, _ = self.same(run(writes=[('0C800000', 4, '00000001')]), run(writes=[('0C800000', 4, '00000002')]))
        self.assertFalse(good, 'two different numbers stay different')

    def test_a_narrow_write_is_compared_as_it_is(self):
        good, _ = self.same(run(writes=[('0C800000', 2, '2340')]), run(writes=[('0C800000', 2, '0020')]))
        self.assertFalse(good, 'half an address is not mapped')


if __name__ == '__main__':
    unittest.main()
