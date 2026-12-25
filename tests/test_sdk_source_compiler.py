#!/usr/bin/env python3
"""The compiler a library source file is compiled with when it is tried against the game
(scripts/tools/5-generated/sdk_source.py). The tool compiles the SDK's own source and compares its bytes with the game's;
which compiler built that part of the game is said by compiler_scan.txt, as for every tool that compiles: the range around
the file's first function, else the repo's default for library code; a repo that defines neither ends the run.
No game data, no compiler. Stdlib only.

    none       a repo that says nothing: the run ends, the default of the library code is not defined
    default    `default sdk shc <release> <options>`: that release, its options over the tool's flags
    game       `default game` does not speak for library source
    range      a range around the function wins over the default
    other      a part CodeWarrior built is not compiled with SHC: the answer names CodeWarrior
    command    the compile runs the compiler of the folder given, with its passes from that folder and the flags given
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path[:0] = [os.path.join(TOOLS, '5-generated'), TOOLS]
import toolpath  # noqa: E402,F401
import sdk_source  # noqa: E402


class Compiler(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='sdk_source')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)

    def scan(self, text):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(text)

    def test_a_repo_that_says_nothing_ends_the_run(self):
        with self.assertRaises(SystemExit) as stop:
            sdk_source.compiler_of(0x8C020000)
        self.assertIn('the default compiler of the sdk code is not defined', str(stop.exception.code))

    def test_the_default_for_library_code_names_the_release_and_its_options(self):
        self.scan('default sdk shc 5.0r32 -speed\n')
        compiler, release, flags = sdk_source.compiler_of(0x8C020000)
        self.assertEqual((compiler, release), ('shc', '5.0r32'))
        self.assertIn('-speed', flags)
        self.assertNotIn('-size', flags, 'the option replaces the flag it contradicts')

    def test_the_games_default_does_not_speak_for_library_source(self):
        self.scan('default game codewarrior r9\n')
        with self.assertRaises(SystemExit):
            sdk_source.compiler_of(0x8C020000)

    def test_a_range_around_the_function_wins(self):
        self.scan('default sdk shc 5.0r32\n8c020000 8c030000 shc 5.1r03\n')
        self.assertEqual(sdk_source.compiler_of(0x8C020010)[1], '5.1r03')
        self.assertEqual(sdk_source.compiler_of(0x8C040000)[1], '5.0r32')

    def test_a_part_codewarrior_built_is_not_given_to_shc(self):
        self.scan('8c020000 8c030000 codewarrior r9\n')
        self.assertEqual(sdk_source.compiler_of(0x8C020010)[:2], ('codewarrior', 'r9'))

    def test_the_compile_runs_the_compiler_and_flags_it_is_given(self):
        cmd = sdk_source.command('build/sdk-source/work', 'Z:\\tmp', 'bin', 'a.c', 'f0001', ['inc'], '',
                                 at='/sdkroot/shc-v5.0r32/bin', flags=['-cpu=sh4', '-speed'])
        self.assertIn('wibo /sdkroot/shc-v5.0r32/bin/shc.exe "a.c"', cmd)
        self.assertIn('SHC_LIB="Z:\\sdkroot\\shc-v5.0r32\\bin"', cmd, 'its passes come from its own folder')
        self.assertIn(' -cpu=sh4 -speed ', cmd)
        self.assertIn('wibo /sdk/bin/lnk.exe', cmd, "the SDK's linker, as before")

    def test_with_nothing_given_the_command_is_the_sdks_own(self):
        cmd = sdk_source.command('build/sdk-source/work', 'Z:\\tmp', 'bin', 'a.c', 'f0001', ['inc'], '')
        self.assertIn('SHC_LIB="$TW"', cmd)
        self.assertIn('wibo /sdk/bin/shc.exe "a.c"', cmd)
        self.assertIn(sdk_source.FLAGS, cmd)


if __name__ == '__main__':
    unittest.main()
