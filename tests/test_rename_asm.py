#!/usr/bin/env python3
"""rename.py --apply (scripts/tools/common/rename.py): the asm pieces and objects.txt take the new name too. No game data, no compiler.
Stdlib only.

The pieces (asm/<address>_<name>.src, label _<name>) and objects.txt (the link order, one piece file a line) are git-ignored, and the
rename read its file list from git: the C, the cases and functions.txt took the new name while the pieces kept the old label, so a build
from the C linked nothing for the new name until the split was run again. The rename now leaves the pieces as a new split would write
them: the file under the new name, its header line, `.EXPORT` and label, the uses of the label in other pieces (a piece turned into
instructions imports the functions it calls), and the line in objects.txt, in the main image and in every overlay.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)


def piece(a, b, name):
    """A piece as split_asm.py writes it: two data words."""
    return ('; %08x-%08x %s (4 bytes)\n          .SECTION    P, CODE, ALIGN=2\n          .EXPORT     _%s\n_%s:\n'
            "          .DATA.W     H'000B\n          .DATA.W     H'0009\n          .END\n" % (a, b, name, name, name))


CALLER = ('; 0c010004-0c010010 nlLocate (12 bytes)\n          .SECTION    P, CODE, ALIGN=2\n          .IMPORT     _FUN_0c010000\n'
          '          .IMPORT     _FUN_0c010000_x\n          .EXPORT     _nlLocate\n_nlLocate:\n          .DATA.L     _FUN_0c010000\n'
          '          .DATA.L     _FUN_0c010000_x\n          .END\n')
OVERLAY = ('; 0c800000-0c800004 ovlInit (4 bytes)\n          .SECTION    P, CODE, ALIGN=2\n          .IMPORT     _FUN_0c010000\n'
           '          .EXPORT     _ovlInit\n_ovlInit:\n          .DATA.L     _FUN_0c010000\n          .END\n')
FILES = {
    '.gitignore': 'asm/\nobjects.txt\n',
    'functions.txt': 'F 0c010000 4 FUN_0c010000\nF 0c010004 12 nlLocate\n',
    'src/a.c': 'int a(void) { return FUN_0c010000(); }\n',
    'map.txt': '0c010000\tgetScore\n',
    'asm/0c010000_FUN_0c010000.src': piece(0x0c010000, 0x0c010004, 'FUN_0c010000'),
    'asm/0c010004_nlLocate.src': CALLER,
    'objects.txt': '0c010000_FUN_0c010000.src\n0c010004_nlLocate.src\n',
    'overlays/OV/functions.txt': 'F 0c800000 4 ovlInit\n',
    'overlays/OV/asm/0c800000_ovlInit.src': OVERLAY,
    'overlays/OV/objects.txt': '0c800000_ovlInit.src\n',
}


def repo(files):
    tmp = tempfile.mkdtemp(prefix='rename_asm_')
    shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
    for p, t in files.items():
        os.makedirs(os.path.dirname(os.path.join(tmp, p)) or tmp, exist_ok=True)
        with open(os.path.join(tmp, p), 'w') as fh:
            fh.write(t)
    subprocess.run(['git', 'init', '-q'], cwd=tmp, check=True)
    subprocess.run(['git', 'add', '-A'], cwd=tmp, check=True)
    return tmp


def run(tmp, *args):
    return subprocess.run([sys.executable, 'tools/common/rename.py'] + list(args), cwd=tmp, capture_output=True, text=True, timeout=60)


def read(tmp, p):
    with open(os.path.join(tmp, p)) as fh:
        return fh.read()


class TestRenameAsm(unittest.TestCase):
    def applied(self, files=FILES):
        tmp = repo(files)
        self.addCleanup(shutil.rmtree, tmp, True)
        r = run(tmp, 'map.txt', '--apply')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return tmp

    def test_piece_file_moved(self):
        tmp = self.applied()
        self.assertTrue(os.path.exists(os.path.join(tmp, 'asm/0c010000_getScore.src')), 'the piece is under the new name')
        self.assertFalse(os.path.exists(os.path.join(tmp, 'asm/0c010000_FUN_0c010000.src')), 'no piece is left under the old name')

    def test_piece_reads_as_a_new_split(self):
        tmp = self.applied()
        self.assertEqual(read(tmp, 'asm/0c010000_getScore.src'), piece(0x0c010000, 0x0c010004, 'getScore'),
                         'the header line, .EXPORT and label carry the new name, as split_asm.py would write them')

    def test_use_in_another_piece(self):
        tmp = self.applied()
        s = read(tmp, 'asm/0c010004_nlLocate.src')
        self.assertIn('.IMPORT     _getScore\n', s, 'the import of the renamed label')
        self.assertIn('.DATA.L     _getScore\n', s, 'the use of the renamed label')
        self.assertIn('.IMPORT     _FUN_0c010000_x\n', s, 'a label that only contains the old name is left (whole words)')
        self.assertIn('_nlLocate:', s, 'the piece keeps its own label')

    def test_objects_line(self):
        tmp = self.applied()
        self.assertEqual(read(tmp, 'objects.txt'), '0c010000_getScore.src\n0c010004_nlLocate.src\n', 'the line is renamed in place: the link order stays')

    def test_use_in_an_overlay_piece(self):
        tmp = self.applied()
        self.assertEqual(read(tmp, 'overlays/OV/asm/0c800000_ovlInit.src'), OVERLAY.replace('_FUN_0c010000', '_getScore'))
        self.assertEqual(read(tmp, 'overlays/OV/objects.txt'), FILES['overlays/OV/objects.txt'], 'no overlay piece was renamed')

    def test_dry_run_changes_nothing(self):
        tmp = repo(FILES)
        self.addCleanup(shutil.rmtree, tmp, True)
        r = run(tmp, 'map.txt')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('asm pieces changed: 3, moved: 1', r.stdout)
        for p in ('asm/0c010000_FUN_0c010000.src', 'asm/0c010004_nlLocate.src', 'objects.txt', 'overlays/OV/asm/0c800000_ovlInit.src'):
            self.assertEqual(read(tmp, p), FILES[p], p + ' is as it was')

    def test_piece_under_the_new_name_exists(self):
        tmp = repo(dict(FILES, **{'asm/0c010000_getScore.src': 'kept\n'}))
        self.addCleanup(shutil.rmtree, tmp, True)
        r = run(tmp, 'map.txt', '--apply')
        self.assertNotEqual(r.returncode, 0, 'a piece that would be written over stops the rename')
        self.assertIn('move targets exist', r.stdout + r.stderr)
        self.assertEqual(read(tmp, 'src/a.c'), FILES['src/a.c'], 'nothing changed: the C still has the old name')
        self.assertEqual(read(tmp, 'asm/0c010000_getScore.src'), 'kept\n')


if __name__ == '__main__':
    unittest.main()
