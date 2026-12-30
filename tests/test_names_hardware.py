"""Which hardware a function names (scripts/tools/5-generated/gen_equiv/gen_drv.py, _names_hardware). A function that names a
hardware address has its device accesses compared as part of a case; one that names none has a case that follows a stray pointer
repaired. A number outside RAM is hardware the function names only when it is the address of one of its loads or stores: written
as the address itself, inside the address, or in a variable the address is made from. The same number as a mask, a stored value,
a compared value or a call's argument is a number. No game data, no compiler: lines of C. Stdlib only.
"""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated', 'gen_equiv', 'gen_drv.py')


def load():
    """_names_hardware and what it stands on, taken out of gen_drv.py (which reads a game's files when imported)."""
    text = open(SOURCE).read()
    part = text[text.index('HWNAMED=[set()]'):text.index('\ndef unnamed_region(')]
    space = {'re': re}
    exec(compile(part, SOURCE, 'exec'), space)
    return space


class NamesHardware(unittest.TestCase):
    def setUp(self):
        self.space = load()

    def named(self, src, mem_addrs=None):
        said = self.space['_names_hardware'](src) if mem_addrs is None else self.space['_names_hardware'](src, mem_addrs)
        self.assertEqual(said, bool(self.space['HWNAMED'][0]), 'the answer is whether any address was named')
        return self.space['HWNAMED'][0]

    def test_a_constant_written_as_the_address_is_named(self):
        self.assertEqual(self.named('*(volatile int *)0xA05F8040 = x;'), {0x005F8040})

    def test_a_mask_is_a_number(self):
        self.assertEqual(self.named('t0 = (*(int *)((a4 + 0x8))) & 0xFFFFFFFF;\nt1 = t0 & 0x7FFFFFFF;'), set())

    def test_a_stored_value_is_a_number(self):
        self.assertEqual(self.named('*(int *)((a4 + 0x70)) = 0x80000000;'), set())

    def test_a_calls_argument_is_a_number(self):
        self.assertEqual(self.named('f(a4, 0xFF000000, 0.5f);\nt0 = *(int *)(a4);'), set())

    def test_a_compared_value_is_a_number(self):
        self.assertEqual(self.named('if ((*(int *)(a4) & 0x7FFFFFFF) == 0x7F800000) { return 0xFFFFFFFF; }'), set())

    def test_a_constant_inside_the_address_is_named(self):
        self.assertEqual(self.named('t0 = *(volatile int *)((0xA05F8000 + (a4 << 2)));'), {0x005F8000})

    def test_a_constant_in_a_variable_the_address_is_made_from_is_named(self):
        self.assertEqual(self.named('t0 = 0xA05F8000;\nt1 = (t0 + 0x40);\n*(int *)(t1) = a4;'), {0x005F8000})

    def test_a_constant_in_a_variable_that_is_only_an_index_is_a_number(self):
        self.assertEqual(self.named('t0 = 0x00FFFFFF;\nt1 = *(int *)((a4 + (t0 & a5)));'), set(),
                         'masked into the address: an index, not the base')

    def test_an_address_in_ram_is_not_hardware(self):
        self.assertEqual(self.named('*(int *)0x8C0FE3B0 = 0xFFFFFFFF;\nt0 = *(int *)0x0C010000;'), set())

    def test_the_accesses_the_generator_recorded_are_the_ones_read(self):
        self.assertEqual(self.named('x = y & 0xFFFFFFFF;', [('c', 0xA05F8040), ('e', '(a4 + 0x8)')]), {0x005F8040},
                         'given the recorded accesses, the text is read only for what their variables hold')


if __name__ == '__main__':
    unittest.main()
