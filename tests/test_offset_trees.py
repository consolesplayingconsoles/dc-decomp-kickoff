#!/usr/bin/env python3
"""Trees of Ninja objects whose links are offsets from the start of a container inside the file
(scripts/tools/3-assets/model_map.py find_offset_trees). No game data. Stdlib only.

    found         a container placed anywhere in a file: its tree is found with where the container starts, twice when the
                  file holds two (Jet Set Radio keeps each playable character in an archive entry of this kind: the scan
                  by memory address found none of them, 2026-12-05)
    addresses     the same tree linked by memory addresses is not an offset tree: find_object_trees keeps it
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools", "3-assets"))
import model_map  # noqa: E402

NODES = 4


def container(base):
    """A chain of NODES objects, each with a chunk model, its links counted from `base` (0: offsets from its own start)."""
    objects = 0x40
    models = objects + NODES * 0x34
    lists = models + NODES * 0x18
    out = bytearray(lists + 8)
    out[lists:lists + 8] = bytes([32, 0, 0, 0, 0xFF, 0, 0, 0])               # one empty vertex chunk, then the end
    for i in range(NODES):
        struct.pack_into("<IIfffI", out, models + i * 0x18, base + lists, 0, 0.0, 0.0, 0.0, 0)
        struct.pack_into("<f", out, models + i * 0x18 + 20, 1.0)
        child = base + objects + (i + 1) * 0x34 if i + 1 < NODES else 0
        struct.pack_into("<II3f3I3fII", out, objects + i * 0x34, 0, base + models + i * 0x18, 0.0, 0.0, 0.0, 0, 0, 0,
                         1.0, 1.0, 1.0, child, 0)
    return bytes(out)


class OffsetTrees(unittest.TestCase):
    def test_found(self):
        c = container(0)
        data = bytes(0x800) + c + bytes(0x800 - len(c)) + c + bytes(0x100)
        self.assertEqual(model_map.find_offset_trees(data), [(0x840, NODES, 1.0, 0x800), (0x1040, NODES, 1.0, 0x1000)])

    def test_addresses(self):
        data = container(0x8C010000) + bytes(0x100)
        self.assertEqual(model_map.find_offset_trees(data), [])
        self.assertEqual(model_map.find_object_trees(data), ([(0x40, NODES, 1.0)], 0x8C010000))


if __name__ == "__main__":
    unittest.main()
