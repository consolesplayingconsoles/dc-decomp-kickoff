#!/usr/bin/env python3
"""A float read whose value nothing uses is written in a form every compiler takes, and the tools that look for such a read find it.

The original sometimes reads a word and uses it for nothing (a dummy read, the load of a restored register, the word pushed for a
call). The generator writes such a read as a statement of its own, `*(volatile int *)(x);`. For a float that statement is one a
compiler of the other family does not compile: it stops with an internal error on a float value that is thrown away. Read into a
local that is then discarded, `{ float vf_ = *(volatile float *)(x); (void)vf_; }`, it compiles there, and to the same code as the
bare statement under SHC. An integer read keeps its bare form.

    generator   unused_loads: a float load nothing uses becomes the block; an integer one the bare statement; a used one stays
    scan        protocheck.scan_discarded counts the block as one word loaded before a call, alone and among bare ones
    frame       rewrites.drop_dead_frame drops the block on a stack slot as it drops a bare read

No game data, no compiler. Stdlib only.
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
BLOCK = '{ float vf_ = *(volatile float *)%s; (void)vf_; }'

SCRIPT = r'''
import sys
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core, gen_drv, rewrites
def run(name, body, decls):
    out = gen_drv.unused_loads(list(body), decls)
    print('@@@@ ' + name); print('\n'.join(out)); print('decls: ' + ' '.join(decls))
run('float', ['    u1 = *(float *)(a4 + 8);', '    return 0;'], ['float u1;', 'int t0;'])
run('int', ['    t1 = *(int *)(a4 + 8);', '    return 0;'], ['int t1;'])
run('used', ['    u1 = *(float *)(a4 + 8);', '    return (int)u1;'], ['float u1;'])
t = ('int f(int a4)\n{\n    int t1;\n    int stk[6];\n\n    t1 = a4 + 1;\n    *(int *)((int)stk + 4) = t1;\n'
     '    { float vf_ = *(volatile float *)((int)stk + 4); (void)vf_; }\n    return g(t1);\n}\n')
print('@@@@ frame'); print(rewrites.drop_dead_frame(t))
'''


def function(body):
    return 'int f(int, int, int, int, int);\nint caller(int a4)\n{\n    ' + '\n    '.join(body) + '\n    return 0;\n}\n'


class Generator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        open(os.path.join(cls.tmp.name, '1ST_READ.BIN'), 'wb').write(b'\x0b\x00\x09\x00' * 8)
        open(os.path.join(cls.tmp.name, 'BASE'), 'w').write('%08X\n' % BASE)
        open(os.path.join(cls.tmp.name, 'functions.txt'), 'w').write('F %08x 8 f\n' % BASE)
        for d in ('src', 'tests', 'build'):
            os.makedirs(os.path.join(cls.tmp.name, d))
        shutil.copytree(TOOLS, os.path.join(cls.tmp.name, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        r = subprocess.run([sys.executable, '-B', '-c', SCRIPT], cwd=cls.tmp.name, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True)
        cls.out = r.stdout
        cls.parts = {}
        for chunk in cls.out.split('@@@@ ')[1:]:
            name, _, text = chunk.partition('\n')
            cls.parts[name.strip()] = text.rstrip('\n')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_float_load_nothing_uses_is_read_into_a_local_that_is_discarded(self):
        self.assertIn('float', self.parts, self.out)
        lines = self.parts['float'].split('\n')
        self.assertEqual(lines[0], '    ' + BLOCK % '(a4 + 8)', 'the form the other family compiles:\n' + self.out)
        self.assertEqual(lines[-1], 'decls: int t0;', 'its temporary is declared no more')

    def test_an_integer_load_nothing_uses_keeps_the_bare_statement(self):
        self.assertIn('int', self.parts, self.out)
        self.assertEqual(self.parts['int'].split('\n')[0], '    *(volatile int *)(a4 + 8);')

    def test_a_load_that_is_used_stays_as_it_is(self):
        self.assertIn('used', self.parts, self.out)
        self.assertEqual(self.parts['used'].split('\n')[0], '    u1 = *(float *)(a4 + 8);')

    def test_the_block_on_a_stack_slot_goes_with_a_dead_frame(self):
        self.assertIn('frame', self.parts, self.out)
        got = self.parts['frame']
        self.assertNotIn('stk', got, 'the stores, the read and the array go as with a bare read:\n' + got)
        self.assertIn('return g(t1);', got)


class Scan(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        sys.path[:0] = [os.path.join(TOOLS, '8-build'), TOOLS]
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def found(self, *body):
        with open(os.path.join(self.tmp, 'call.c'), 'w') as f:
            f.write(function(body))
        import toolpath  # noqa: F401
        import protocheck
        return [(n, os.path.basename(f), callee, words) for n, f, callee, words in protocheck.scan_discarded(self.tmp)]

    def test_a_float_read_into_a_discarded_local_before_a_call_is_one_word(self):
        self.assertEqual(self.found(BLOCK % '(a4 + 8)', 'f(0xC30AF7E, 0x0, 0x0, 0x0, 0xC1A5C50);'), [('caller', 'call.c', 'f', 1)])

    def test_it_counts_with_the_bare_loads_beside_it(self):
        self.assertEqual(self.found('*(volatile int *)0xC309BDC;', BLOCK % '(a4 + 8)', 'a4 = f(a4, 1, 2, 3);'),
                         [('caller', 'call.c', 'f', 2)])

    def test_it_is_not_listed_before_a_call_with_room_in_the_registers(self):
        self.assertEqual(self.found(BLOCK % '(a4 + 8)', 'f(1, 2, 3);'), [])


if __name__ == '__main__':
    unittest.main()
