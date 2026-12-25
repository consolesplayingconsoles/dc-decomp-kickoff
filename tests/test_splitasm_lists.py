#!/usr/bin/env python3
"""split_asm.py writes objects.txt and functions.txt only when their text changes (scripts/tools/1-2-baseline/split_asm.py).
A rerun that changes nothing leaves both files as they were, time included, so nothing that watches them (a build, an editor,
git's index) takes them as changed. No game data, no compiler. Stdlib only.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
REPORT = 'F 0c010000 16 f1\nF 0c010010 32 f2\nF 0c010030 16 f3\n'


class TestSplitasmLists(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(self.tmp, 'tools'),
                        ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(self.tmp, '1ST_READ.BIN'), 'wb') as fp:
            fp.write(bytes(range(64)))
        os.makedirs(os.path.join(self.tmp, 'out'))
        self.write_report(REPORT)
        self.run_split()
        self.old = time.time() - 1000
        for name in ('objects.txt', 'functions.txt'):
            os.utime(os.path.join(self.tmp, 'out', name), (self.old, self.old))

    def write_report(self, text):
        with open(os.path.join(self.tmp, 'report.txt'), 'w') as fp:
            fp.write(text)

    def run_split(self):
        subprocess.run([sys.executable, 'tools/1-2-baseline/split_asm.py', '1ST_READ.BIN', '0C010000', 'report.txt', 'out'],
                       cwd=self.tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, check=True)

    def moved(self, name):
        return os.path.getmtime(os.path.join(self.tmp, 'out', name)) > self.old + 1

    def test_link_order_untouched_when_the_same(self):
        self.run_split()
        self.assertFalse(self.moved('objects.txt'), 'a rerun with the same report leaves objects.txt untouched')

    def test_function_list_untouched_when_the_same(self):
        self.run_split()
        self.assertFalse(self.moved('functions.txt'), 'a rerun with the same report leaves functions.txt untouched')

    def test_both_written_when_an_entry_is_split(self):
        self.write_report('F 0c010000 16 f1\nF 0c010010 16 f2\nF 0c010020 16 f2b\nF 0c010030 16 f3\n')
        self.run_split()
        self.assertTrue(self.moved('objects.txt'), 'a new piece is written into objects.txt')
        self.assertTrue(self.moved('functions.txt'), 'a new entry is written into functions.txt')
        with open(os.path.join(self.tmp, 'out', 'objects.txt')) as fp:
            self.assertIn('0c010020_f2b.src', fp.read(), 'the link order names the new piece')


if __name__ == '__main__':
    unittest.main()
