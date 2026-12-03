#!/usr/bin/env python3
"""The SDK's C is written to sdk/<library>/ and stays there; the SDK's own source never goes into the repo's C
(scripts/tools/5-generated/sdk_place.py: where(), --check, --leaks). No game data, no compiler. Stdlib only.

The tools that write C (the generator's batches, handcase.py) ask where() which folder a new file of functions goes to, so a
library function's C is in its library's folder from the moment it is written, as src/ is made when the first game file is.
The pre-commit hook runs --check (no library C left in src/) and --leaks (no function whose text is the SDK's own source from
sdk-source/, the git-ignored folder sdk_source.py writes): the repo's sdk/ holds the decomp's C, never the SDK's.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
TOOL = os.path.join(TOOLS, '5-generated', 'sdk_place.py')

FUNCS = '''F 0c020100 20 gameThing
F 0c073a00 16 nlFoo
F 0c073a20 16 nlBar
F 0c14ac00 16 kmSetThing
'''
SDK = 'range 0c0739c0 0c089f26 NAOMI library\nrange 0c14ab88 0c1789b0 SDK libraries\n'
GAME = 'int gameThing(int a4)\n{\n    return a4 + 1;\n}\n'
NL_DECOMP = 'int nlBar(int t0)\n{\n    return (t0 + 4);\n}\n'
NL_SOURCE = '/* the library\'s own file */\n#include "nl.h"\n\nint  nlBar( int value )   /* adds the header */\n{\n\treturn value+4;\n}\n'
NL_COPY = '/* nlBar, from the library */\nint nlBar(int value)\n{\n    return value + 4;   // the header\n}\n'


def put(path, text):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w') as fp:
        fp.write(text)


class SdkPlaceRepo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='sdk_place_check')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        put('functions.txt', FUNCS)
        put('sdk.txt', SDK)
        put('src/game_a.c', GAME)

    def run_tool(self, *args):
        return subprocess.run([sys.executable, TOOL] + list(args), cwd=self.repo, capture_output=True, text=True)


class Where(SdkPlaceRepo):
    """where(): the folder a new file of these functions is written to"""

    def where(self, names):
        code = ('import sys; sys.path.insert(0, %r); import toolpath, sdk_place; print(sdk_place.where(%r, %r))'
                % (TOOLS, 'gen_q', names))
        r = subprocess.run([sys.executable, '-c', code], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def test_game_functions_go_to_src(self):
        self.assertEqual(self.where(['gameThing']), 'src/gen_q.c', 'the game\'s own functions are written to src/')

    def test_library_functions_go_to_their_library_folder(self):
        self.assertEqual(self.where(['nlFoo', 'nlBar']), 'sdk/naomi/gen_q.c', 'a library\'s functions are written to sdk/<library>/')

    def test_mixed_functions_are_refused(self):
        code = 'import sys; sys.path.insert(0, %r); import toolpath, sdk_place; sdk_place.where("gen_q", ["gameThing", "kmSetThing"])' % TOOLS
        r = subprocess.run([sys.executable, '-c', code], cwd=self.repo, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, 'one file is never given the game\'s and a library\'s functions: the caller groups them first')

    def test_groups_split_a_batch_by_library(self):
        code = ('import sys; sys.path.insert(0, %r); import toolpath, sdk_place; '
                'print(sorted((k or "", v) for k, v in sdk_place.groups(["gameThing", "nlFoo", "kmSetThing", "nlBar"]).items()))' % TOOLS)
        r = subprocess.run([sys.executable, '-c', code], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "[('', ['gameThing']), ('kamui', ['kmSetThing']), ('naomi', ['nlFoo', 'nlBar'])]",
                         'a batch is grouped by library, the game\'s functions apart, in the order given')


class Check(SdkPlaceRepo):
    """--check: no library function's C in src/"""

    def test_library_c_in_src_fails(self):
        put('src/gen_b.c', NL_DECOMP)
        r = self.run_tool('--check')
        self.assertNotEqual(r.returncode, 0, 'a library function\'s C in src/ fails the check')
        self.assertIn('src/gen_b.c', r.stdout + r.stderr, 'the file is named')
        self.assertIn('sdk_place.py --fix', r.stdout + r.stderr, 'the command that moves it is given')

    def test_library_c_in_its_folder_passes(self):
        put('sdk/naomi/gen_b.c', NL_DECOMP)
        r = self.run_tool('--check')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_check_changes_nothing(self):
        put('src/gen_b.c', NL_DECOMP)
        self.run_tool('--check')
        self.assertTrue(os.path.exists('src/gen_b.c'), '--check moves nothing')
        self.assertFalse(os.path.exists('sdk'), '--check makes no folder')


class Leaks(SdkPlaceRepo):
    """--leaks: no function whose text is the SDK's own source (sdk-source/<function>.c), comments and spacing aside"""

    def test_copy_of_the_sources_function_in_sdk_fails(self):
        put('sdk-source/nlBar.c', NL_SOURCE)
        put('sdk/naomi/gen_b.c', NL_COPY)
        r = self.run_tool('--leaks')
        self.assertNotEqual(r.returncode, 0, 'the SDK\'s own function, reformatted and recommented, fails the check')
        self.assertIn('nlBar', r.stdout + r.stderr, 'the function is named')
        self.assertIn('sdk/naomi/gen_b.c', r.stdout + r.stderr, 'the file is named')

    def test_copy_in_src_fails(self):
        put('sdk-source/nlBar.c', NL_SOURCE)
        put('src/gen_b.c', NL_COPY)
        r = self.run_tool('--leaks')
        self.assertNotEqual(r.returncode, 0, 'the SDK\'s own source is refused in src/ too')

    def test_decomp_c_passes(self):
        put('sdk-source/nlBar.c', NL_SOURCE)
        put('sdk/naomi/gen_b.c', NL_DECOMP)
        r = self.run_tool('--leaks')
        self.assertEqual(r.returncode, 0, 'the decomp\'s own C for a library function passes: ' + r.stdout + r.stderr)

    def test_empty_function_passes(self):
        put('sdk-source/nlBar.c', '/* the library */\nvoid nlBar(void)\n{\n}\n')
        put('sdk/naomi/gen_b.c', 'void nlBar(void)\n{\n    \n}\n')
        r = self.run_tool('--leaks')
        self.assertEqual(r.returncode, 0, 'an empty function can be written one way only: the same text is not a copy: ' + r.stdout + r.stderr)

    def test_no_source_folder_passes(self):
        put('sdk/naomi/gen_b.c', NL_COPY)
        r = self.run_tool('--leaks')
        self.assertEqual(r.returncode, 0, 'with no sdk-source/ there is nothing to compare: ' + r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
