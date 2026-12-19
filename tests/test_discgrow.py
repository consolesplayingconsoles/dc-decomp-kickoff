#!/usr/bin/env python3
"""A bigger file replaced on a disc (scripts/tools/8-build/disc_patch.py grow) with the same file name in two folders: only the record
at the path asked for changes, whatever order the folders are listed in. A synthetic disc, no game data. Stdlib only.
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '8-build'))
import disc_patch as D  # noqa: E402
import gdi_read  # noqa: E402


def both(v):
    return struct.pack('<I', v) + struct.pack('>I', v)


def record(name, lba, size, folder=False):
    r = bytearray(33 + len(name) + (1 - len(name) % 2))
    r[0] = len(r)
    r[2:10] = both(lba)
    r[10:18] = both(size)
    r[25] = 2 if folder else 0
    r[32] = len(name)
    r[33:33 + len(name)] = name
    return bytes(r)


def make_disc(folder, order):
    """/A/X.BIN at lba 45110 and /B/X.BIN at 45112, 100 bytes each; `order` is the order the root lists A and B."""
    sectors = {}
    pvd = bytearray(2048)
    pvd[0:6] = b'\1CD001'
    pvd[156:190] = record(b'\0', 45020, 2048, True)
    sectors[45016] = bytes(pvd)
    subdirs = {'A': (45021, 45110), 'B': (45022, 45112)}
    head = record(b'\0', 45020, 2048, True) + record(b'\1', 45020, 2048, True)
    sectors[45020] = head + b''.join(record(n.encode(), subdirs[n][0], 2048, True) for n in order)
    for n, (dlba, flba) in subdirs.items():
        sectors[dlba] = record(b'\0', dlba, 2048, True) + record(b'\1', 45020, 2048, True) + record(b'X.BIN;1', flba, 100)
        sectors[flba] = n.encode() * 100
    with open(os.path.join(folder, 'track03.bin'), 'wb') as f:
        for i in range(200):
            f.write(bytes(16) + sectors.get(45000 + i, b'').ljust(2048, b'\0') + bytes(288))
    gdi = os.path.join(folder, 'disc.gdi')
    with open(gdi, 'w') as f:
        f.write('1\n3 45000 4 2352 track03.bin 0\n')
    return gdi


class TestDiscgrow(unittest.TestCase):
    def test_same_name_in_two_folders(self):
        data = b'N' * 3000
        for order in ('AB', 'BA'):
            for name, other in (('A', 'B'), ('B', 'A')):
                with self.subTest(order=order, replaced=name), tempfile.TemporaryDirectory() as t:
                    gdi = make_disc(t, order)
                    D.grow(gdi, name + '/X.BIN', data)
                    disc = gdi_read.Disc(gdi)
                    files = {p: (lba, size) for lba, size, p in disc.files()}
                    self.assertEqual(disc.read(*files['/%s/X.BIN' % name]), data)
                    self.assertEqual(disc.read(*files['/%s/X.BIN' % other]), other.encode() * 100)


if __name__ == '__main__':
    unittest.main()
