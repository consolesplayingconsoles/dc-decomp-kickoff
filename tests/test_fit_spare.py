#!/usr/bin/env python3
"""Code placed in layout.txt's spare region is part of the build when the game switches it on with `relocate_overflow_to_spare 1`
(scripts/tools/common/layout.py overflow_room; scripts/tools/8-build/fit.py check and spare_takes, used by cbuild.py layout and
fit). No compiler, no game data. Stdlib only.

Without the switch spare is for test builds: anything linked there (section P3) fails the fit, as before, whether spare has an
end or not. With it, spare must have an end, what does not fit the game code is linked there, and the build fits while P3 ends
inside the region.

    inside     P3 inside spare's start and end: fits, and the line says how much of spare is used
    over       P3 running past spare's end: does not fit, by how much
    no end     spare with a start alone: any byte in P3 fails, as before
    takes      layout may place what is over in a spare that has an end and the room; not without an end, not when it is larger
    switch     overflow_room() is None without the switch, even when spare has an end; spare's range with it; an error when the
               switch is set and spare has no end
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '8-build'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common'))
import fit  # noqa: E402
import layout  # noqa: E402

REGIONS = {'PB2': (0x0C021000, 0x0C030000)}
SECS = {'PB2': (0x0C021000, 0x0C02F000, 0xE000), 'P3': (0x0DFC0000, 0x0DFC1000, 0x1000)}


class TestFitSpare(unittest.TestCase):
    def test_code_inside_a_spare_with_an_end(self):
        ok, lines = fit.check(SECS, REGIONS, ('P3',), {'P3': (0x0DFC0000, 0x0E000000)})
        self.assertTrue(ok, lines)
        self.assertTrue(any('P3' in l and '4096' in l for l in lines), lines)

    def test_code_past_the_end_of_spare(self):
        ok, lines = fit.check(SECS, REGIONS, ('P3',), {'P3': (0x0DFC0000, 0x0DFC0800)})
        self.assertFalse(ok, lines)
        self.assertTrue(any('2048 bytes over' in l for l in lines), lines)

    def test_a_spare_with_no_end_is_for_test_builds(self):
        ok, lines = fit.check(SECS, REGIONS, ('P3',))
        self.assertFalse(ok, lines)
        ok, lines = fit.check(SECS, REGIONS, ('P3',), {})
        self.assertFalse(ok, lines)

    def test_what_layout_may_place_in_spare(self):
        self.assertTrue(fit.spare_takes(0x1000, (0x0DFC0000, 0x0E000000)))
        self.assertTrue(fit.spare_takes(0x40000, (0x0DFC0000, 0x0E000000)))
        self.assertFalse(fit.spare_takes(0x40004, (0x0DFC0000, 0x0E000000)))
        self.assertFalse(fit.spare_takes(0x1000, (0x0C5D0000, None)))
        self.assertFalse(fit.spare_takes(0x1000, None))


class TestSwitch(unittest.TestCase):
    def room(self, text):
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:
                open('layout.txt', 'w').write(text)
                return layout.overflow_room()
            finally:
                os.chdir(here)

    def test_off_without_the_switch(self):
        self.assertIsNone(self.room('spare 0DFC0000 0E000000\n'))
        self.assertIsNone(self.room('spare 0C5D0000\n'))
        self.assertFalse(fit.spare_takes(0x1000, self.room('spare 0DFC0000 0E000000\n')))

    def test_on_with_the_switch(self):
        self.assertEqual(self.room('spare 0DFC0000 0E000000\nrelocate_overflow_to_spare 1\n'), (0x0DFC0000, 0x0E000000))

    def test_the_switch_needs_a_spare_with_an_end(self):
        with self.assertRaises(SystemExit):
            self.room('spare 0C5D0000\nrelocate_overflow_to_spare 1\n')
        with self.assertRaises(SystemExit):
            self.room('relocate_overflow_to_spare 1\n')


if __name__ == '__main__':
    unittest.main()
