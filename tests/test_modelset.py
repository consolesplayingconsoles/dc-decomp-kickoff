#!/usr/bin/env python3
"""The `modelset` rule of model_map (scripts/tools/3-assets/model_map.py model_sets). No game data. Stdlib only.

    marked        the model at the rule's offset of the rule's file takes the set; a model elsewhere, or of another file, keeps its own
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts", "tools", "3-assets"))
import model_map  # noqa: E402


class ModelSet(unittest.TestCase):
    def test_marked(self):
        models = [{"file": "A/B.AFS", "offset": 0x89c7c, "texset": ""}, {"file": "A/B.AFS", "offset": 0x89c80, "texset": "e1"},
                  {"file": "C.BIN", "offset": 0x89c7c, "texset": ""}]
        model_map.model_sets([["modelset", "a/b.afs", "89c7c", "0.0"], ["segmentset", "C.BIN", "1", "x"]], models)
        self.assertEqual([m["texset"] for m in models], ["0.0", "e1", ""])


if __name__ == "__main__":
    unittest.main()
