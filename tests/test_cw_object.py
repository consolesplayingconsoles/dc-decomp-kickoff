#!/usr/bin/env python3
"""A CodeWarrior object read into assembly source for the Hitachi assembler (scripts/tools/common/cw_object.py).

CodeWarrior writes ELF objects and the Hitachi linker takes none, so a unit CodeWarrior compiled reaches the check and the
builds as source the Hitachi assembler takes: the same bytes, the names it defines exported, the names it needs imported,
and each address it leaves to the linker written as that name. The link stays the one every other object goes through.

    code       the bytes of .text as words, in a code section
    names      a global the object defines is exported and labelled where it is; one it needs is imported
    addresses  a 32-bit slot left to the linker is the name it points at, with its offset; local code and data by a label
    data       .data and .rodata as bytes of their own sections; .bss as reserved space
    refused    what is not a little-endian SuperH object, a relocation of another kind, a slot that is not empty and a
               section it does not know end the run and say which

The objects are made in the test, byte by byte. No game data, no compiler. Stdlib only.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import cw_object  # noqa: E402

TOOL = cw_object.__file__

UND, GLOBAL, LOCAL, FUNC, OBJECT, SECTION, NOTYPE = 0, 1, 0, 2, 1, 3, 0
DIR32, REL32 = 1, 2


def elf(sections, symbols, relocs=(), machine=42, kind=1, endian=1):
    """A relocatable ELF. sections: [(name, bytes or the size of a .bss)]; symbols: [(name, section or None, value,
    binding, type)]; relocs: [(section, offset, symbol index from 1, type, addend)]. A section is its name, or its place in
    sections counted from 1 when two have the same name."""
    names = [''] + [n for n, _ in sections]
    index = lambda sec: sec if isinstance(sec, int) else names.index(sec)      # noqa: E731
    by_section = {}
    for sec, off, sym, typ, add in relocs:
        by_section.setdefault(index(sec), []).append(struct.pack('<IIi', off, sym << 8 | typ, add))
    strtab = b'\0'
    symtab = b'\0' * 16
    for name, sec, value, bind, typ in symbols:
        symtab += struct.pack('<IIIBBH', len(strtab), value, 0, bind << 4 | typ, 0, index(sec) if sec else UND)
        strtab += name.encode() + b'\0'
    body = [(n, d) for n, d in sections]
    rela = [('.rela' + names[n], b''.join(r), n) for n, r in sorted(by_section.items())]
    table = [('', b'', 0, 0, 0, 0)]
    for n, d in body:
        nobits = isinstance(d, int)
        table.append((n, b'' if nobits else d, 8 if nobits else 1, d if nobits else len(d), 0, 0))
    symtab_at = len(table) + len(rela)
    for n, d, target in rela:
        table.append((n, d, 4, len(d), symtab_at, target))
    table.append(('.symtab', symtab, 2, len(symtab), symtab_at + 1, 1))
    table.append(('.strtab', strtab, 3, len(strtab), 0, 0))
    shstr = b'\0'
    offsets = []
    for n, *_ in table[1:] + [('.shstrtab',)]:
        offsets.append(len(shstr))
        shstr += n.encode() + b'\0'
    table.append(('.shstrtab', shstr, 3, len(shstr), 0, 0))
    data = b''
    rows = [struct.pack('<10I', *([0] * 10))]
    for (n, d, typ, size, link, info), name_at in zip(table[1:], offsets):
        at = 52 + len(data)
        data += d + b'\0' * (-len(d) % 4)
        entsize = {2: 16, 4: 12}.get(typ, 0)
        rows.append(struct.pack('<10I', name_at, typ, 2 if typ in (1, 8) else 0, 0, at, size, link, info, 4, entsize))
    head = b'\x7fELF\x01' + bytes([endian]) + b'\x01' + b'\0' * 9
    head += struct.pack('<HHIIIIIHHHHHH', kind, machine, 1, 0, 0, 52 + len(data), 0, 52, 0, 0, 40, len(rows), len(rows) - 1)
    return head + data + b''.join(rows)


CODE = bytes.fromhex('536d224f436c07d00b4009000b000900') + b'\0' * 8      # 16 bytes of code, then two empty 32-bit slots


def lines(data):
    return [l.strip() for l in cw_object.source(data).splitlines() if l.strip()]


class Code(unittest.TestCase):
    def test_the_bytes_of_text_are_words_in_a_code_section(self):
        got = lines(elf([('.text', CODE[:4])], [('_f', '.text', 0, GLOBAL, FUNC)]))
        self.assertIn('.SECTION    P, CODE, ALIGN=4', got)
        self.assertEqual([l for l in got if l.startswith('.DATA.W')], [".DATA.W    H'6D53", ".DATA.W    H'4F22"])
        self.assertEqual(got[-1], '.END')


class Functions(unittest.TestCase):
    """CodeWarrior gives each function a .text section of its own, all of the same name."""

    def two(self):
        return lines(elf([('.text', CODE), ('.text', CODE[:4] + b'\0' * 4)],
                         [('_f', 1, 0, GLOBAL, FUNC), ('_other', None, 0, GLOBAL, NOTYPE), ('_g', 2, 0, GLOBAL, FUNC),
                          ('_far', None, 0, GLOBAL, NOTYPE)],
                         [(1, 16, 2, DIR32, 0), (2, 4, 4, DIR32, 0)]))

    def test_every_function_is_there_in_the_order_of_the_object(self):
        got = self.two()
        self.assertLess(got.index('_f:'), got.index('_g:'))
        self.assertEqual(len([l for l in got if l.startswith('.DATA.W')]), 8 + 2 + 2, 'the words of both, less the three slots')
        self.assertEqual(len([l for l in got if l.startswith('.SECTION    P,')]), 1, 'one code section holds them all')

    def test_each_slot_is_filled_from_its_own_functions_list(self):
        got = self.two()
        self.assertLess(got.index('.DATA.L    _other'), got.index('_g:'), 'the first function\'s slot is in the first function')
        self.assertGreater(got.index('.DATA.L    _far'), got.index('_g:'), 'the second function\'s slot is in the second')

    def test_an_address_inside_another_function_is_that_functions_label(self):
        got = lines(elf([('.text', CODE), ('.text', CODE[:4])],
                        [('_f', 1, 0, GLOBAL, FUNC), ('', 2, 0, LOCAL, SECTION), ('_g', 2, 0, GLOBAL, FUNC)], [(1, 16, 2, DIR32, 2)]))
        slot = [l for l in got if l.startswith('.DATA.L')][0]
        label = slot.split()[1].split('+')[0]
        self.assertEqual(got.index(label + ':') + 1, got.index('_g:'), 'the label is at the start of the second function\'s section')


class Names(unittest.TestCase):
    def test_a_global_the_object_defines_is_exported_and_labelled_where_it_is(self):
        got = lines(elf([('.text', CODE[:8])], [('_f', '.text', 0, GLOBAL, FUNC), ('_g', '.text', 4, GLOBAL, FUNC)]))
        self.assertIn('.EXPORT     _f', got)
        self.assertIn('.EXPORT     _g', got)
        self.assertEqual(got.index('_g:') - got.index('_f:'), 3, 'two words lie between the two labels')

    def test_a_name_the_object_needs_is_imported(self):
        got = lines(elf([('.text', CODE)], [('_f', '.text', 0, GLOBAL, FUNC), ('_other', None, 0, GLOBAL, NOTYPE)],
                        [('.text', 16, 2, DIR32, 0)]))
        self.assertIn('.IMPORT     _other', got)
        self.assertNotIn('.EXPORT     _other', got)

    def test_a_local_name_is_a_label_and_is_not_exported(self):
        got = lines(elf([('.text', CODE[:8])], [('_f', '.text', 0, GLOBAL, FUNC), ('_mine', '.text', 4, LOCAL, FUNC)]))
        self.assertIn('_mine:', got)
        self.assertNotIn('.EXPORT     _mine', got)


class Placed(unittest.TestCase):
    """The build from C compiles each part of the game into a section of its own, constants beside the code, as it tells SHC
    (-section=p=PB1,c=PB1,d=D,b=B). A CodeWarrior object is written into the same sections."""

    def data(self):
        return elf([('.text', CODE[:8]), ('.rodata', b'\x07\0\0\0'), ('.data', b'\x01\0\0\0'), ('.bss', 4)],
                   [('_f', '.text', 0, GLOBAL, FUNC), ('_t', '.rodata', 0, GLOBAL, OBJECT)])

    def test_the_code_and_the_constants_go_where_they_are_sent(self):
        got = [l.strip() for l in cw_object.source(self.data(), sections='p=PB1,c=PB1,d=D,b=B').splitlines()]
        named = [l.split()[1].rstrip(',') for l in got if l.startswith('.SECTION')]
        self.assertEqual(sorted(set(named)), ['B', 'D', 'PB1'], 'no section P and no section C')
        self.assertFalse([l for l in got if l.startswith('.SECTION') and 'PB1' in l and 'DATA' in l],
                         'one section has one kind: the constants are in the code section as code')
        self.assertLess(got.index('_f:'), got.index('_t:'), 'the constants follow the code')

    def test_sent_nowhere_they_are_in_the_sections_shc_uses(self):
        named = [l.split()[1].rstrip(',') for l in lines(self.data()) if l.startswith('.SECTION')]
        self.assertEqual(sorted(named), ['B', 'C', 'D', 'P'])

    def test_a_letter_that_is_not_a_section_is_refused(self):
        with self.assertRaises(ValueError):
            cw_object.source(self.data(), sections='p=PB1,x=Q')

    def test_the_command_takes_the_sections_as_a_third_word(self):
        folder = tempfile.mkdtemp(prefix='cw_object')
        self.addCleanup(shutil.rmtree, folder, True)
        with open(os.path.join(folder, 'u.o'), 'wb') as f:
            f.write(self.data())
        done = subprocess.run([sys.executable, TOOL, os.path.join(folder, 'u.o'), os.path.join(folder, 'u.s'), 'p=PB2,c=PB2,d=D,b=B'],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('.SECTION    PB2, CODE', open(os.path.join(folder, 'u.s')).read())


class Marks(unittest.TestCase):
    """For the comparer, which reads where each function starts from the text."""

    def test_a_function_is_marked_when_asked_and_only_a_function(self):
        data = elf([('.text', CODE[:8]), ('.data', b'\x01\x02\x03\x04')],
                   [('_f', '.text', 0, GLOBAL, FUNC), ('_d', '.data', 0, GLOBAL, OBJECT)])
        marked = [l.strip() for l in cw_object.source(data, functions=True).splitlines()]
        self.assertIn('_f:                   ; function: f', marked)
        self.assertIn('_d:', marked, 'a variable is not a function')
        self.assertIn('_f:', lines(data), 'and nothing is marked when not asked')

    def test_the_code_of_a_function_ends_where_its_first_pool_entry_is(self):
        words = [0xD001, 0x400B, 0x0009, 0x000B, 0x1234, 0x5678]      # mov.l @(4,pc): the entry is the fifth word
        self.assertEqual(cw_object.code_end(words), 4)

    def test_a_16_bit_pool_entry_ends_it_too(self):
        words = [0x9102, 0x000B, 0x0009, 0x0009, 0x7FFF]      # mov.w @(4,pc)... the entry is the fifth word
        self.assertEqual(cw_object.code_end(words), 4)

    def test_a_function_without_a_pool_is_all_code(self):
        self.assertEqual(cw_object.code_end([0x000B, 0x0009]), 2)

    def test_the_address_slots_inside_the_code_are_told_from_those_of_the_pool(self):
        """CodeWarrior writes a switch as a table of addresses in the middle of the function: those words are the linker's,
        not instructions, and say nothing when two builds are compared at different addresses."""
        slots = [('L', 8, ['_f+H\'10', '_f+H\'14']), ('L', 40, ['_other'])]      # a table of two at +8, a pool entry at +40
        self.assertEqual(cw_object.inner_slots(slots, 40), [8, 12])


class Spelling(unittest.TestCase):
    """CodeWarrior names what it makes itself (the strings of a file: _@stringBase0) with a character the assembler does not take."""

    def got(self):
        return lines(elf([('.text', CODE), ('.data', b'hi\0\0')],
                         [('_f', '.text', 0, GLOBAL, FUNC), ('_@stringBase0', '.data', 0, LOCAL, OBJECT)], [('.text', 16, 2, DIR32, 0)]))

    def test_a_name_is_written_with_the_characters_the_assembler_takes(self):
        self.assertFalse([l for l in self.got() if '@' in l], 'no line keeps the character')

    def test_the_label_and_the_slot_that_names_it_are_the_same_name(self):
        got = self.got()
        slot = [l for l in got if l.startswith('.DATA.L')][0].split()[1]
        self.assertIn(slot + ':', got)
        self.assertIn('stringBase0', slot, 'what it was called can still be read')


class Addresses(unittest.TestCase):
    def test_a_slot_left_to_the_linker_is_the_name_it_points_at(self):
        got = lines(elf([('.text', CODE)], [('_f', '.text', 0, GLOBAL, FUNC), ('_other', None, 0, GLOBAL, NOTYPE)],
                        [('.text', 16, 2, DIR32, 0)]))
        self.assertIn('.DATA.L    _other', got)
        self.assertEqual(len([l for l in got if l.startswith('.DATA.W')]), 10, 'the slot is not also written as two words')

    def test_an_offset_into_the_name_is_kept(self):
        got = lines(elf([('.text', CODE)], [('_f', '.text', 0, GLOBAL, FUNC), ('_table', None, 0, GLOBAL, NOTYPE)],
                        [('.text', 20, 2, DIR32, 12)]))
        self.assertIn(".DATA.L    _table+H'C", got)

    def test_an_address_inside_the_object_is_a_label_of_its_section(self):
        got = lines(elf([('.text', CODE), ('.data', b'\x01\x02\x03\x04')],
                        [('_f', '.text', 0, GLOBAL, FUNC), ('', '.data', 0, LOCAL, SECTION)], [('.text', 16, 2, DIR32, 2)]))
        slot = [l for l in got if l.startswith('.DATA.L')][0]
        label = slot.split()[1].split('+')[0]
        self.assertTrue(slot.endswith("+H'2"), slot)
        self.assertIn(label + ':', got, 'the label the slot names is at the start of that section')


class Data(unittest.TestCase):
    def test_data_and_constants_are_bytes_of_their_own_sections(self):
        got = lines(elf([('.text', CODE[:4]), ('.data', b'\x01\x02\x03'), ('.rodata', b'\x05\x06')],
                        [('_f', '.text', 0, GLOBAL, FUNC), ('_d', '.data', 0, GLOBAL, OBJECT), ('_c', '.rodata', 0, GLOBAL, OBJECT)]))
        self.assertIn('.SECTION    D, DATA, ALIGN=4', got)
        self.assertIn('.SECTION    C, DATA, ALIGN=4', got)
        self.assertEqual(got[got.index('_d:') + 1:got.index('_d:') + 4], [".DATA.B    H'01", ".DATA.B    H'02", ".DATA.B    H'03"])

    def test_bss_is_reserved_space(self):
        got = lines(elf([('.text', CODE[:4]), ('.bss', 12)], [('_f', '.text', 0, GLOBAL, FUNC), ('_b', '.bss', 4, GLOBAL, OBJECT)]))
        at = got.index('.SECTION    B, DATA, ALIGN=4')
        self.assertEqual(got[at + 2:at + 5], ['.RES.B     4', '_b:', '.RES.B     8'], 'after the label of the section')


class Refused(unittest.TestCase):
    def refusal(self, data):
        with self.assertRaises(ValueError) as stop:
            cw_object.source(data)
        return str(stop.exception)

    def test_what_is_not_a_little_endian_superh_object(self):
        for data in (b'not an object at all', elf([('.text', CODE[:4])], [], machine=3), elf([('.text', CODE[:4])], [], kind=2),
                     elf([('.text', CODE[:4])], [], endian=2)):
            self.assertIn('SuperH', self.refusal(data))

    def test_a_relocation_of_another_kind(self):
        said = self.refusal(elf([('.text', CODE)], [('_f', '.text', 0, GLOBAL, FUNC), ('_other', None, 0, GLOBAL, NOTYPE)],
                                [('.text', 16, 2, REL32, 0)]))
        self.assertIn('relocation', said)
        self.assertIn('.text', said)

    def test_a_slot_that_is_not_empty(self):
        said = self.refusal(elf([('.text', CODE)], [('_f', '.text', 0, GLOBAL, FUNC), ('_other', None, 0, GLOBAL, NOTYPE)],
                                [('.text', 0, 2, DIR32, 0)]))
        self.assertIn('not empty', said)

    def test_a_section_it_does_not_know(self):
        self.assertIn('.sdata', self.refusal(elf([('.text', CODE[:4]), ('.sdata', b'\x01\x02\x03\x04')],
                                                 [('_f', '.text', 0, GLOBAL, FUNC)])))


if __name__ == '__main__':
    unittest.main()
