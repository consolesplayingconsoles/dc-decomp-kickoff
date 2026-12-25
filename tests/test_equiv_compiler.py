#!/usr/bin/env python3
"""The check compiles a unit with what the unit is built with (scripts/tools/sim/equiv.py).

The build compiles a unit with the release and the options its header names, or those of its range in compiler_scan.txt. A
check that compiled it any other way would prove something about code the build never makes. Both ask the same place
(scripts/tools/common/compiler_scan.py, settled), and both find a release's compiler under SDK_PATH by what it says it is.

    with       the release and flags the check compiles a file with: the header's, the range's, else its own flags
    call       the compiler's command file carries those flags in place of the check's own
    programs   no release named: the first compiler under SDK_PATH; a release named: the compiler under SDK_PATH that says it
               is that release; one that is not there is refused by name
    container  where the compiler is in the container that compiles: under /sdk, or under /sdkroot for the folder of releases

No game data, no compiler. Stdlib only.
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import equiv  # noqa: E402


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='equiv_compiler')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        os.mkdir('src')
        with open('compiler_scan.txt', 'w') as f:
            f.write('default game shc 9.9r11\ndefault sdk shc 9.9r11\n')
        was = os.environ.pop('SDK_PATH', None)
        if was is not None:
            self.addCleanup(os.environ.__setitem__, 'SDK_PATH', was)

    def unit(self, words=''):
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040%s */\nint f(void) { return 1; }\n' % (' ' + words if words else ''))
        return 'src/u.c'

    def sdk(self):
        """A made-up SDK: its tools in bin, another compiler in old, of made-up releases (9.9r11, 9.9r04). Its path."""
        for folder, release in (('bin', b'11'), ('old', b'04')):
            os.makedirs(os.path.join('sdk', folder))
            with open(os.path.join('sdk', folder, 'SHC.EXE'), 'wb') as f:
                f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release' + release + b')')
        return os.path.join(self.repo, 'sdk')


class With(Repo):
    def test_a_plain_file_is_compiled_as_the_repos_default_says(self):
        self.assertEqual(equiv.compile_with(self.unit()), ('9.9r11', equiv.FLAGS.split()))

    def test_the_header_option_replaces_the_flag_it_contradicts(self):
        release, flags = equiv.compile_with(self.unit('-speed'))
        self.assertIn('-speed', flags)
        self.assertNotIn('-size', flags, 'a unit built for speed is not checked built for size')

    def test_the_header_release_is_the_release(self):
        self.assertEqual(equiv.compile_with(self.unit('@shc 5.0r26'))[0], '5.0r26')

    def test_the_range_answers_for_a_unit_inside_it(self):
        with open('compiler_scan.txt', 'a') as f:
            f.write('8c010000 8c020000 shc 5.1r04 -round=zero\n')
        release, flags = equiv.compile_with(self.unit())
        self.assertEqual(release, '5.1r04')
        self.assertIn('-round=zero', flags)
        self.assertNotIn('-round=nearest', flags)


class Call(Repo):
    def test_the_command_file_carries_the_flags_given(self):
        lines, command = equiv.shc_call('src/u.c', 'u.1', 'old', 'build\\equiv\\u.obj', flags=['-cpu=sh4', '-speed'])
        self.assertIn('-speed', lines)
        self.assertNotIn('-size', lines, 'the check\'s own flags are not added to the ones given')
        self.assertIn('/sdk/old/shc.exe', command, 'the compiler of the folder given')


class Programs(Repo):
    def setUp(self):
        Repo.setUp(self)
        os.environ['SDK_PATH'] = self.sdk()
        self.addCleanup(os.environ.pop, 'SDK_PATH', None)
        self.here = os.path.realpath(os.path.join(self.repo, 'sdk'))

    def found(self, release=None):
        sdk, rel = equiv.sdk_env(release)
        return os.path.realpath(sdk), rel

    def test_no_release_is_the_repos_own(self):
        self.assertEqual(self.found(), (self.here, 'bin'))

    def test_the_release_the_repos_own_says_it_is(self):
        self.assertEqual(self.found('9.9r11'), (self.here, 'bin'), 'naming the compiler the repo has is no error')

    def test_another_release_is_the_compiler_that_says_so(self):
        self.assertEqual(self.found('9.9r04'), (self.here, 'old'))

    def test_a_release_that_is_not_there_is_refused_by_name(self):
        with self.assertRaises(SystemExit) as stop:
            equiv.sdk_env('5.0r26')
        self.assertIn('5.0r26', str(stop.exception), 'never compiled with another release in silence')


class Container(Repo):
    """The compiles run in a container: the SDK is mounted at /sdk, and the folder of releases (DC_SDK_ROOT) at /sdkroot."""
    def setUp(self):
        Repo.setUp(self)
        os.environ['SDK_PATH'] = self.sdk()
        self.addCleanup(os.environ.pop, 'SDK_PATH', None)
        was = os.environ.pop('DC_SDK_ROOT', None)
        self.addCleanup(lambda: os.environ.__setitem__('DC_SDK_ROOT', was) if was is not None else os.environ.pop('DC_SDK_ROOT', None))

    def test_the_repos_own_compiler_is_under_sdk(self):
        self.assertEqual(equiv.compiler_at(None), ('/sdk/bin', []))

    def test_a_release_under_the_sdk_is_under_sdk(self):
        self.assertEqual(equiv.compiler_at('9.9r04'), ('/sdk/old', []))

    def test_a_release_of_the_folder_of_releases_is_under_sdkroot_and_mounted(self):
        os.makedirs('all/shc-v9.9r26/bin')
        with open('all/shc-v9.9r26/bin/shc.exe', 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release26)')
        os.environ['DC_SDK_ROOT'] = os.path.join(self.repo, 'all')
        at, mounts = equiv.compiler_at('9.9r26')
        self.assertEqual(at, '/sdkroot/shc-v9.9r26/bin')
        self.assertEqual(mounts[0], '-v')
        self.assertTrue(mounts[1].endswith('all:/sdkroot:ro'), mounts)

    def test_the_command_runs_the_compiler_where_it_is_mounted(self):
        _, command = equiv.shc_call('src/u.c', 'u.1', 'bin', 'build\\equiv\\u.obj', at='/sdkroot/shc-v9.9r26/bin')
        self.assertIn('"/sdkroot/shc-v9.9r26/bin/shc.exe"', command)


if __name__ == '__main__':
    unittest.main()
