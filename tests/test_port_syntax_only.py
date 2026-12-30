"""--syntax-only: does the game's C compile for the host, before a port build (scripts/tools/A-port/linux-x86-64/native_build.py).
Every file goes through the build's own compiler, flags and text changes and stops at the errors: no object is written, none is
read, and the build's later steps do not run. The compiler is a stand-in that records its command. No game data. Stdlib only."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')


class SyntaxOnly(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='syntax_only')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for d in ('src', os.path.join('port', 'runtime'), os.path.join('port', 'linux-x86-64'), 'tools'):
            os.makedirs(os.path.join(self.tmp, d))
        with open(os.path.join(self.tmp, 'src', 'a.c'), 'w') as fp:
            fp.write('int f(void) { return 0; }\n')
        with open(os.path.join(self.tmp, 'src', 'b.c'), 'w') as fp:
            fp.write('int g(void) { return 1; }\n')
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
        spec = importlib.util.spec_from_file_location('native_build_syntax_only',
                                                      os.path.join(self.tmp, 'tools', 'A-port', 'linux-x86-64', 'native_build.py'))
        self.nb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.nb)
        with open(os.path.join(self.tmp, 'functions.txt'), 'w') as fp:
            fp.write('F 0c010000 16 f\nF 0c010010 16 g\n')
        self.ran = []

    def build(self, *args, bad=''):
        """The build's exit code with these options; the compiler reports an error in the file named bad."""
        def run(cmd, **_):
            self.ran.append(cmd)
            failed = bool(bad) and any(str(w).endswith(bad) for w in cmd)
            return subprocess.CompletedProcess(cmd, int(failed), '', bad + ':1: error: no' if failed else '')
        with mock.patch.object(self.nb.subprocess, 'run', run), mock.patch.object(sys, 'argv', ['native_build.py'] + list(args)):
            return self.nb.main()

    def objects(self):
        return [f for _, _, fs in os.walk(os.path.join(self.tmp, 'build', 'native', 'obj')) for f in fs]

    def test_each_file_is_compiled_once_with_the_builds_compiler_and_flags(self):
        self.assertEqual(self.build('--syntax-only', '--jobs', '1'), 0)
        self.assertEqual(len(self.ran), 2, 'one command a file: %s' % self.ran)
        for cmd in self.ran:
            self.assertIn('-fsyntax-only', cmd)
            self.assertEqual(cmd[:len(self.nb.GAME_CC)], self.nb.GAME_CC)
            for flag in self.nb.GAME_FLAGS:
                self.assertIn(flag, cmd)

    def test_no_object_is_written(self):
        self.build('--syntax-only', '--jobs', '1')
        self.assertEqual(self.objects(), [])

    def test_a_file_that_does_not_compile_is_listed_and_the_exit_code_says_so(self):
        self.assertEqual(self.build('--syntax-only', '--jobs', '1', bad='b.c'), 1)
        text = open(os.path.join(self.tmp, 'build', 'native', 'errors.txt')).read()
        self.assertIn('b.c', text)
        self.assertNotIn('a.c', text)

    def test_a_file_whose_object_is_up_to_date_is_checked_too(self):
        for s in self.nb.game_sources(None):
            os.makedirs(os.path.dirname(self.nb.obj_of(s)), exist_ok=True)
            open(self.nb.obj_of(s), 'w').close()
            os.utime(self.nb.obj_of(s), (4e9, 4e9))
        self.build('--syntax-only', '--jobs', '1')
        self.assertEqual(len(self.ran), 2)

    def test_only_narrows_it(self):
        self.build('--syntax-only', '--only', 'a.c', '--jobs', '1')
        self.assertEqual(len(self.ran), 1)


if __name__ == '__main__':
    unittest.main()
