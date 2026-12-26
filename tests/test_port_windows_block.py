#!/usr/bin/env python3
"""windows/block.py links the game's x32 objects at one fixed address (scripts/tools/A-port/windows/block.py). Objects are made up here
as bytes: no game data, no compiler. Stdlib only.

    read      an object is an ELF32 x86-64 file; another kind stops the build, and its symbols come out as (name, binding, section, value, size)
    place     the objects' code and data go from BASE in order, each section on the alignment it asks for, the zero-filled data after all of them
    call      a PC-relative relocation holds the distance from the place it is written to its target, in another object too
    absolute  a 32-bit relocation holds the target's address as it is
    host      a name the runtime defines (its address in runtime.sym) wins over an object's own definition, and an object's call to it is bound
    common    a common symbol gets room after the image
    own       a name listed as own is each object's local one, not shared
    nowhere   a name nothing defines stops the build and is listed; a weak one is 0
"""
import importlib.util
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'A-port', 'windows', 'block.py')
RUNTIME = {n: 0x500000 + 16 * i for i, n in enumerate(('os_memset', 'os_memcpy', 'os_memmove', 'os_setjmp', 'os_longjmp'))}     # runtime.sym always has these
TEXT, DATA, BSS = 1, 2, 3                                  # the section numbers of make_object()


def make_object(text=b'', data=b'', bss=0, symbols=(), relocations=()):
    """an ELF32 relocatable object for x86-64. symbols: (name, binding, section, value, size) from symbol number 1 (1 global, 2 weak);
    relocations of .text: (offset, symbol number, type, addend)"""
    names, strtab = {}, b'\0'
    for s in symbols:
        names[s[0]] = len(strtab)
        strtab += s[0].encode() + b'\0'
    symtab = struct.pack('<3I2BH', 0, 0, 0, 0, 0, 0)
    for name, bind, section, value, size in symbols:
        symtab += struct.pack('<3I2BH', names[name], value, size, bind << 4, 0, section)
    rela = b''.join(struct.pack('<2Ii', off, (sym << 8) | kind, add) for off, sym, kind, add in relocations)
    shstr = b'\0.text\0.data\0.bss\0.rela.text\0.symtab\0.strtab\0.shstrtab\0'
    at = lambda n: shstr.index(b'\0' + n + b'\0') + 1
    body, sections, offset = b'', [(0,) * 10], 52
    for name, kind, flags, content, size, link, info, align, entsize in (
            (b'.text', 1, 6, text, len(text), 0, 0, 4, 0), (b'.data', 1, 3, data, len(data), 0, 0, 4, 0),
            (b'.bss', 8, 3, b'', bss, 0, 0, 16, 0), (b'.rela.text', 4, 0, rela, len(rela), 5, 1, 4, 12),
            (b'.symtab', 2, 0, symtab, len(symtab), 6, 1, 4, 16), (b'.strtab', 3, 0, strtab, len(strtab), 0, 0, 1, 0),
            (b'.shstrtab', 3, 0, shstr, len(shstr), 0, 0, 1, 0)):
        sections.append((at(name), kind, flags, 0, offset + len(body), size, link, info, align, entsize))
        body += content
    table = offset + len(body)
    header = b'\x7fELF\x01\x01\x01' + bytes(9) + struct.pack('<2H5I6H', 1, 62, 1, 0, 0, table, 0, 52, 0, 0, 40, len(sections), 7)
    return header + body + b''.join(struct.pack('<10I', *s) for s in sections)


class Block(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = sys.modules.get('native_build')
        sys.modules['native_build'] = type(sys)('native_build')          # block.py imports the build's module; the linking does not use it
        spec = importlib.util.spec_from_file_location('windows_block', BLOCK)
        cls.block = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.block)

    @classmethod
    def tearDownClass(cls):
        if cls.saved is None:
            sys.modules.pop('native_build', None)
        else:
            sys.modules['native_build'] = cls.saved

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='block')
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def load(self, name, **parts):
        path = os.path.join(self.tmp, name)
        with open(path, 'wb') as fp:
            fp.write(make_object(**parts))
        return self.block.Obj(path)

    def word(self, image, address):
        return struct.unpack_from('<I', image, address - self.block.BASE)[0]

    def test_read_an_object_s_symbols(self):
        o = self.load('a.o', text=b'\x90' * 4, symbols=[('f', 1, TEXT, 0, 4), ('g', 1, 0, 0, 0)])
        self.assertEqual(o.syms[1:], [('f', 1, TEXT, 0, 4), ('g', 1, 0, 0, 0)], 'a symbol is (name, binding, section, value, size)')
        self.assertEqual(o.defined(), ['f'], 'only f is defined here')
        self.assertEqual(o.undefined(), {'g'}, 'g is what the object takes from elsewhere')

    def test_an_object_of_another_kind_stops_the_build(self):
        path = os.path.join(self.tmp, 'x64.o')
        with open(path, 'wb') as fp:
            fp.write(b'\x7fELF\x02' + bytes(100))
        with self.assertRaises(SystemExit, msg='an ELF64 object is not what block.py links'):
            self.block.Obj(path)

    def test_code_and_data_go_from_base_by_their_alignment(self):
        a = self.load('a.o', text=b'\x90' * 6, data=b'\x01\x02\x03\x04', bss=8,
                      symbols=[('code', 1, TEXT, 0, 6), ('table', 1, DATA, 0, 4), ('zeros', 1, BSS, 0, 8)])
        b = self.load('b.o', text=b'\x90' * 4, symbols=[('more', 1, TEXT, 0, 4)])
        image, names, end = self.block.link([a, b], RUNTIME, set())
        base = self.block.BASE
        self.assertEqual(names['code'], base, 'the first object\'s code starts the image')
        self.assertEqual(names['table'], base + 8, 'an object\'s data follows its code, on a multiple of 4')
        self.assertEqual(names['more'], base + 12, 'the next object starts after the one before it')
        self.assertEqual(bytes(image[names['table'] - base:][:4]), b'\x01\x02\x03\x04', 'the data\'s bytes are in the image')
        self.assertEqual(names['zeros'], base + 16, 'zero-filled data comes after, 16 aligned')
        self.assertEqual(len(image), 16, 'the image holds what has bytes; the zeros are only in the memory it needs')
        self.assertEqual(end, base + 24, 'the memory needed runs to the end of the zero-filled data')

    def test_a_call_holds_the_distance_to_its_target_in_another_object(self):
        a = self.load('a.o', text=b'\xe8\0\0\0\0\xc3', symbols=[('main', 1, TEXT, 0, 6), ('helper', 1, 0, 0, 0)],
                      relocations=[(1, 2, 4, -4)])                  # call helper: PLT32, as clang writes it
        b = self.load('b.o', text=b'\xc3', symbols=[('helper', 1, TEXT, 0, 1)])
        image, names, _ = self.block.link([a, b], RUNTIME, set())
        written = names['main'] + 1
        self.assertEqual(self.word(image, written), (names['helper'] - 4 - written) & 0xFFFFFFFF, 'the distance from the word to helper, less 4')

    def test_an_absolute_reference_holds_the_address(self):
        a = self.load('a.o', text=b'\xb8\0\0\0\0', data=bytes(4), symbols=[('f', 1, TEXT, 0, 5), ('v', 1, DATA, 0, 4)],
                      relocations=[(1, 2, 10, 2)])                   # mov eax, &v + 2 : 32
        image, names, _ = self.block.link([a], RUNTIME, set())
        self.assertEqual(self.word(image, names['f'] + 1), names['v'] + 2, 'the address of v plus the addend')

    def test_a_name_the_runtime_has_is_bound_to_its_address(self):
        a = self.load('a.o', text=b'\xe8\0\0\0\0', symbols=[('f', 1, TEXT, 0, 5), ('port_log', 1, 0, 0, 0)], relocations=[(1, 2, 4, -4)])
        image, names, _ = self.block.link([a], dict(RUNTIME, port_log=0x400100), set())
        written = names['f'] + 1
        self.assertEqual(names['port_log'], 0x400100, 'the runtime\'s address is the name\'s')
        self.assertEqual(self.word(image, written), (0x400100 - 4 - written) & 0xFFFFFFFF, 'the call goes to the runtime')

    def test_the_runtime_s_name_wins_over_an_object_s_own(self):
        a = self.load('a.o', text=b'\x90', symbols=[('port_log', 1, TEXT, 0, 1)])
        _, names, _ = self.block.link([a], dict(RUNTIME, port_log=0x400100), set())
        self.assertEqual(names['port_log'], 0x400100, 'one definition of the name is the runtime\'s')

    def test_a_common_symbol_gets_room_after_the_image(self):
        a = self.load('a.o', text=b'\x90', symbols=[('f', 1, TEXT, 0, 1), ('shared', 1, 0xFFF2, 8, 12)])    # value: its alignment
        image, names, end = self.block.link([a], RUNTIME, set())
        self.assertEqual(names['shared'] % 8, 0, 'at the alignment it asked for')
        self.assertGreaterEqual(names['shared'], self.block.BASE + len(image), 'after the image\'s bytes')
        self.assertGreaterEqual(end, names['shared'] + 12, 'and inside the memory the block asks for')

    def test_an_own_name_is_each_object_s_local_one(self):
        def one(value):
            return dict(text=b'\xb8\0\0\0\0' + b'\x90' * 3, data=value, symbols=[('f%d' % value[0], 1, TEXT, 0, 8), ('x', 1, DATA, 0, 4)],
                        relocations=[(1, 2, 10, 0)])
        a, b = self.load('a.o', **one(b'\x0a\0\0\0')), self.load('b.o', **one(b'\x0b\0\0\0'))
        image, names, _ = self.block.link([a, b], RUNTIME, {'x'})
        self.assertNotIn('x', names, 'an own name is not shared')
        first, second = names['f10'], names['f11']
        self.assertNotEqual(self.word(image, first + 1), self.word(image, second + 1), 'each object reaches its own x')
        self.assertEqual(self.word(image, self.word(image, first + 1)), 10, 'the first reads its own value')
        self.assertEqual(self.word(image, self.word(image, second + 1)), 11, 'the second reads its own value')

    def test_a_name_nothing_defines_stops_the_build_and_is_listed(self):
        a = self.load('a.o', text=b'\xe8\0\0\0\0', symbols=[('f', 1, TEXT, 0, 5), ('missing_thing', 1, 0, 0, 0)], relocations=[(1, 2, 4, -4)])
        with self.assertRaises(SystemExit) as why:
            self.block.link([a], RUNTIME, set())
        self.assertIn('missing_thing', str(why.exception), 'the name is in the message')

    def test_a_weak_name_nothing_defines_is_zero(self):
        a = self.load('a.o', text=b'\xb8\xff\xff\xff\xff', symbols=[('f', 1, TEXT, 0, 5), ('maybe', 2, 0, 0, 0)], relocations=[(1, 2, 10, 0)])
        image, names, _ = self.block.link([a], RUNTIME, set())
        self.assertEqual(self.word(image, names['f'] + 1), 0, 'a weak reference to nothing reads 0')


if __name__ == '__main__':
    unittest.main()
