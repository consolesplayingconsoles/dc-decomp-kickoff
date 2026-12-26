#!/usr/bin/env python3
"""AS_X32: a port that links the game's objects itself (windows/block.py) keeps them as clang wrote them, x32 ELF
(scripts/tools/A-port/linux-x86-64/native_build.py). No game data, no compiler: the programs it runs are made up here. Stdlib only.

    default   an object is converted to a 64-bit ELF file, as the Linux link takes it
    x32       with AS_X32 the object is the x32 one, as it is
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')


class AsX32(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='as_x32')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for d in ('src', os.path.join('port', 'runtime'), 'tools'):
            os.makedirs(os.path.join(self.tmp, d))
        with open(os.path.join(self.tmp, 'src', 'a.c'), 'w') as fp:
            fp.write('int f(void) { return 0; }\n')
        with open(os.path.join(self.tmp, 'sdk.txt'), 'w') as fp:
            fp.write('range 0c14ab88 0c1789b0 SDK libraries\nhardware 0c15fc8e 0c1605ca GD-ROM file system\n')
        shutil.copy(os.path.join(TOOLS, 'toolpath.py'), os.path.join(self.tmp, 'tools'))
        os.makedirs(os.path.join(self.tmp, 'tools', 'common'), exist_ok=True)
        shutil.copy(os.path.join(TOOLS, 'common', 'layout.py'), os.path.join(self.tmp, 'tools', 'common'))
        os.makedirs(os.path.join(self.tmp, 'tools', '5-generated'))
        shutil.copy(os.path.join(TOOLS, '5-generated', 'sdk_place.py'), os.path.join(self.tmp, 'tools', '5-generated'))   # the function reader
        shutil.copytree(os.path.join(TOOLS, 'A-port'), os.path.join(self.tmp, 'tools', 'A-port'),
                        ignore=shutil.ignore_patterns('__pycache__'))
        saved_path, saved_env = list(sys.path), dict(os.environ)
        saved = {k: sys.modules.get(k) for k in ('sh4abi', 'toolpath', 'forwarded', 'frame_reads', 'layout', 'sdk_place')}

        def restore():
            sys.path[:] = saved_path
            os.environ.clear()
            os.environ.update(saved_env)
            for k, v in saved.items():
                sys.modules.pop(k, None)
                if v is not None:
                    sys.modules[k] = v
        self.addCleanup(restore)
        for k in saved:
            sys.modules.pop(k, None)
        spec = importlib.util.spec_from_file_location('native_build_as_x32',
                                                      os.path.join(self.tmp, 'tools', 'A-port', 'linux-x86-64', 'native_build.py'))
        self.nb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.nb)


    def fake_run(self, args, **kw):
        """clang and opt write the file after -o (x32 is what clang's last one holds); objcopy writes its last argument"""
        out = args[args.index('-o') + 1] if '-o' in args else args[-1]
        with open(out, 'w') as fp:
            fp.write('x64' if args[0] == 'objcopy' else 'x32')
        return type('Done', (), {'returncode': 0, 'stderr': '', 'stdout': ''})()

    def compiled(self, as_x32):
        self.nb.subprocess = type('Fake', (), {'run': staticmethod(self.fake_run)})
        self.nb.AS_X32 = as_x32
        self.nb.prepared = lambda src: (src, [])                 # what the C is made ready with is not what is tested
        os.makedirs(self.nb.OBJ, exist_ok=True)
        with open(os.path.join(self.tmp, 'port', 'runtime', 'prelude.h'), 'w') as fp:
            fp.write('\n')
        src = os.path.join(self.tmp, 'src', 'a.c')
        _, code, _ = self.nb.compile_one(src)
        self.assertEqual(code, 0, 'the fake programs all succeed')
        with open(self.nb.obj_of(src)) as fp:
            return fp.read()

    def test_default(self):
        self.assertEqual(self.compiled(False), 'x64', 'the Linux link takes a 64-bit object')

    def test_x32(self):
        self.assertEqual(self.compiled(True), 'x32', 'block.py links the x32 object as clang wrote it')


if __name__ == '__main__':
    unittest.main()
