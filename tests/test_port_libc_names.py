#!/usr/bin/env python3
"""The port's setup step that names the game's own versions of host C library functions (scripts/tools/A-port/linux-x86-64/libc_names.py).
No game data, no compiler: the map only, in a temp repo. Stdlib only.

    map        a game function named like a host library function (rand) is in the map as game_<name>, at its address;
               setjmp, which stays the host's, a function the host has no name for, and an unnamed one are not
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
MODULES = ('sh4abi', 'toolpath', 'forwarded', 'frame_reads', 'layout', 'sdk_place', 'native_build')


class LibcNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='libc_names')
        os.makedirs(os.path.join(cls.tmp, 'src'))
        os.makedirs(os.path.join(cls.tmp, 'port', 'runtime'))
        os.makedirs(os.path.join(cls.tmp, 'tools', 'common'))
        os.makedirs(os.path.join(cls.tmp, 'tools', '5-generated'))
        shutil.copy(os.path.join(TOOLS, 'toolpath.py'), os.path.join(cls.tmp, 'tools'))
        shutil.copy(os.path.join(TOOLS, 'common', 'layout.py'), os.path.join(cls.tmp, 'tools', 'common'))
        shutil.copy(os.path.join(TOOLS, '5-generated', 'sdk_place.py'), os.path.join(cls.tmp, 'tools', '5-generated'))
        shutil.copytree(os.path.join(TOOLS, 'A-port'), os.path.join(cls.tmp, 'tools', 'A-port'),
                        ignore=shutil.ignore_patterns('__pycache__'))
        cls.saved_path, cls.saved_env = list(sys.path), dict(os.environ)
        cls.saved_modules = {k: sys.modules.get(k) for k in MODULES}
        for k in cls.saved_modules:
            sys.modules.pop(k, None)
        sys.path.insert(0, os.path.join(cls.tmp, 'tools', 'A-port', 'linux-x86-64'))      # its `import native_build` is the temp repo's
        spec = importlib.util.spec_from_file_location('libc_names_under_test',
                                                      os.path.join(cls.tmp, 'tools', 'A-port', 'linux-x86-64', 'libc_names.py'))
        cls.ln = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.ln)

    @classmethod
    def tearDownClass(cls):
        sys.path[:] = cls.saved_path
        os.environ.clear()
        os.environ.update(cls.saved_env)
        for k, v in cls.saved_modules.items():
            sys.modules.pop(k, None)
            if v is not None:
                sys.modules[k] = v
        shutil.rmtree(cls.tmp, True)

    def test_map(self):
        fns = {'rand': 0x8C013A3C, 'setjmp': 0x8C013B00, 'syMalloc': 0x8C020000, 'FUN_8c010000': 0x8C010000}
        pairs = self.ln.rename_map(fns, {'rand', 'setjmp', 'free', 'FUN_8c010000'})
        self.assertEqual(pairs, [(0x8C013A3C, 'game_rand')])
        self.assertEqual(self.ln.map_text(pairs), '8c013a3c\tgame_rand\n')


if __name__ == '__main__':
    unittest.main()
