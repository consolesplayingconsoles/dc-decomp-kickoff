#!/usr/bin/env python3
"""Every place a decomp names a compiler release in is read when its compilers are fetched (template/get_compilers.py, named).
A release missed there is not downloaded, and the build stops asking for it.

    sdk        a unit header of the library code, under sdk/
    overlay    the compiler_scan.txt of an overlay's folder, the header of a unit stored for the overlays, and the header
               options overlays/units.tsv gives a unit

No game data, no network. Stdlib only.
"""
import importlib.util
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class NamedElsewhere(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = tmp.name
        spec = importlib.util.spec_from_file_location('get_compilers_named', os.path.join(ROOT, 'template', 'get_compilers.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w') as f:
            f.write(text)

    def test_a_unit_header_of_the_library_code(self):
        self.write('sdk/lib/a.c', '/* @unit 0C010000-0C010040 @shc 5.0r26 */\nint f(void) { return 1; }\n')
        self.assertEqual(self.module.named(self.repo), ['5.0r26'])

    def test_the_file_of_an_overlay(self):
        self.write('overlays/stage/compiler_scan.txt', '0c900000 0c900100 shc 5.1r08\n')
        self.assertEqual(self.module.named(self.repo), ['5.1r08'])

    def test_a_unit_stored_for_the_overlays(self):
        self.write('overlays/src/a.c', '/* @unit 0C900000-0C900040 @shc 5.1r04 */\nint f(void) { return 1; }\n')
        self.assertEqual(self.module.named(self.repo), ['5.1r04'])

    def test_the_header_options_of_an_overlays_row(self):
        self.write('overlays/units.tsv', 'stage\ta.c\t0C900000\t0C900040\t@shc 5.1r03 -speed\nstage\tb.c\t0C900040\t0C900080\t\n')
        self.assertEqual(self.module.named(self.repo), ['5.1r03'])


if __name__ == '__main__':
    unittest.main()
