#!/usr/bin/env python3
"""The link's command file (scripts/tools/8-build/mbuild.py link_file()): each link reads a file under a name no earlier link in
the build folder used, so the linker in the container never gets a rewritten file at its old size (a mod that gained one C
file: the next link read its command file 34 bytes short, the new `input` line's length, and stopped mid-line). Stdlib only.

    first     the first file for a tag is <tag>_0.sub and holds the text
    next      a second call writes <tag>_1.sub with the new text; <tag>_0.sub is gone
    rising    after the older ones are removed the number still goes up: no name comes back
    old       a <tag>.sub left by an earlier version of the tool is removed
    others    another tag's files (link1 beside link10, layout) are left alone
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, 'scripts', 'tools', '8-build'))
sys.path.insert(0, os.path.join(SKILL, 'scripts', 'tools'))


class TestLinkFile(unittest.TestCase):
    def test_link_file(self):
        import mbuild as M
        with tempfile.TemporaryDirectory() as d:
            subs = lambda: sorted(f for f in os.listdir(d) if f.endswith('.sub'))
            open(os.path.join(d, 'link1.sub'), 'w').write('an earlier version\n')
            open(os.path.join(d, 'link10_0.sub'), 'w').write('another tag\n')
            open(os.path.join(d, 'layout_3.sub'), 'w').write('another tag\n')
            a = M.link_file(d, 'link1', 'elf\nexit\n')
            self.assertEqual(os.path.basename(a), 'link1_0.sub', 'first')
            self.assertEqual(open(a).read(), 'elf\nexit\n', 'first')
            self.assertEqual(subs(), ['layout_3.sub', 'link10_0.sub', 'link1_0.sub'], 'old, others')
            b = M.link_file(d, 'link1', 'elf\ninput walker.obj\nexit\n')
            self.assertEqual(os.path.basename(b), 'link1_1.sub', 'next')
            self.assertEqual(open(b).read(), 'elf\ninput walker.obj\nexit\n', 'next')
            self.assertEqual(subs(), ['layout_3.sub', 'link10_0.sub', 'link1_1.sub'], 'next')
            seen = {'link1_0.sub', 'link1_1.sub'}
            for _ in range(12):
                n = os.path.basename(M.link_file(d, 'link1', 'elf\nexit\n'))
                self.assertNotIn(n, seen, 'rising')
                seen.add(n)
            self.assertEqual(len([f for f in subs() if f.startswith('link1_')]), 1, 'rising')


if __name__ == '__main__':
    unittest.main()
