#!/usr/bin/env python3
"""A unit of a CodeWarrior release whose compiler is a plugin is compiled by that plugin, through the wrapper.

Katana R9's CodeWarrior compiles with a plugin of the CodeWarrior program, not with a program of its own. The plugin comes
with the user's SDK; the tools image builds the wrapper that runs it (scripts/tools/tools-image/mwccwrap, another project's
program, carried with its notices). The check, the build from C, the matching build and the comparer all run it the same way.

    words      what is run: the wrapper, the plugin, the plugin's options (none of the command-line program's: it takes no
               processor, byte order or floating-point option); a command-line release is run as itself
    wrapper    where it is in the image, or where MWCCWRAP says; one that is not there ends the run by name
    check      equiv.py: the plugin is found in the SDK and run through the wrapper
    builds     build.sh: a plugin is marked cwp:, a program cw: (the build from C: tests/test_cbuild_codewarrior.py)
    carried    the wrapper's folder holds its source and both notices, and the image builds it

No game data, no compiler. Stdlib only.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, 'scripts', 'tools')
sys.path.insert(0, TOOLS)
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_scan  # noqa: E402
import equiv  # noqa: E402

BYTES = b'a made-up compiler'
TABLE = {'t1': ('driver', 'mwshc.exe', hashlib.sha256(BYTES).hexdigest()),
         't2': ('plugin', 'MW C-C++ SH.dll', hashlib.sha256(BYTES).hexdigest())}
PLUGIN = '/sdk/cw/Plugins/MW C-C++ SH.dll'


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix='codewarrior_plugin'))
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        table = mock.patch.object(compiler_scan, 'CODEWARRIOR', TABLE)
        table.start()
        self.addCleanup(table.stop)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        for name in ('DC_SDK_ROOT', 'MWCCWRAP'):
            os.environ.pop(name, None)
        os.makedirs('sdk/bin')
        with open('sdk/bin/SHC.EXE', 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        os.makedirs('sdk/cw/Plugins')
        with open('sdk/cw/Plugins/MW C-C++ SH.dll', 'wb') as f:
            f.write(BYTES)
        os.environ['SDK_PATH'] = os.path.join(self.repo, 'sdk')


class Words(Repo):
    def test_a_plugin_is_run_by_the_wrapper_with_the_plugins_options(self):
        self.assertEqual(compiler_scan.codewarrior_words('t2', PLUGIN),
                         [compiler_scan.WRAPPER, '-dll', PLUGIN, '-pragma', 'cplusplus off']
                         + compiler_scan.CODEWARRIOR_PLUGIN_FLAGS.split())

    def test_a_plugin_is_told_the_language_outright(self):
        """The plugin takes C or C++ from the file's name as the CodeWarrior program hands it over, which the wrapper hands
        over in another form: a short name was compiled as C++, and its functions got C++ names no other unit calls."""
        words = compiler_scan.codewarrior_words('t2', PLUGIN)
        self.assertEqual(words[3:5], ['-pragma', 'cplusplus off'])
        self.assertNotIn('-pragma', compiler_scan.codewarrior_words('t1', '/sdk/cw/mwshc.exe'), 'the program takes -lang c')

    def test_the_plugins_options_have_no_processor_byte_order_or_floating_point(self):
        for word in ('-proc', '-endian', '-mw_fp'):
            self.assertNotIn(word, compiler_scan.CODEWARRIOR_PLUGIN_FLAGS.split(), 'the wrapper does not take %s' % word)
        self.assertEqual(compiler_scan.codewarrior_flags('t2'), compiler_scan.CODEWARRIOR_PLUGIN_FLAGS)

    def test_a_command_line_release_is_run_as_itself(self):
        self.assertEqual(compiler_scan.codewarrior_words('t1', '/sdk/cw/mwshc.exe'),
                         ['/sdk/cw/mwshc.exe'] + compiler_scan.CODEWARRIOR_FLAGS.split())
        self.assertEqual(compiler_scan.codewarrior_flags('t1'), compiler_scan.CODEWARRIOR_FLAGS)


class Wrapper(Repo):
    def test_it_is_where_the_image_builds_it(self):
        self.assertEqual(compiler_scan.wrapper(), '/opt/mwccwrap/mwccwrap.exe')
        self.assertEqual(compiler_scan.WRAPPER, '${MWCCWRAP:-/opt/mwccwrap/mwccwrap.exe}', 'as a shell step names it')

    def test_mwccwrap_says_where_another_one_is(self):
        os.environ['MWCCWRAP'] = '/elsewhere/mwccwrap.exe'
        self.assertEqual(compiler_scan.wrapper(), '/elsewhere/mwccwrap.exe')

    def test_the_shell_check_ends_the_run_by_name_when_it_is_not_there(self):
        done = subprocess.run(['bash', '-c', compiler_scan.WRAPPER_CHECK + ' echo went on'], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True, env=dict(os.environ, MWCCWRAP='/nowhere/w.exe'))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('/nowhere/w.exe', done.stdout)
        self.assertIn('mwccwrap', done.stdout)
        self.assertNotIn('went on', done.stdout)

    def test_the_shell_check_passes_when_it_is_there(self):
        open('w.exe', 'w').close()
        done = subprocess.run(['bash', '-c', compiler_scan.WRAPPER_CHECK + ' echo went on'], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True,
                              env=dict(os.environ, MWCCWRAP=os.path.join(self.repo, 'w.exe')))
        self.assertEqual(done.stdout.strip(), 'went on')


class Check(Repo):
    def unit(self):
        os.mkdir('src')
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040 */\nint f(void) { return 1; }\n')
        with open('compiler_scan.txt', 'w') as f:
            f.write('8c010000 8c020000 codewarrior t2 -inline off\n')
        return 'src/u.c'

    def test_the_plugin_is_found_in_the_sdk(self):
        at, mounts = equiv.codewarrior_at('t2')
        self.assertEqual((at, mounts), (PLUGIN, []))

    def test_the_steps_run_the_plugin_through_the_wrapper(self):
        said = equiv.codewarrior_steps(self.unit(), 'u.1', PLUGIN, 'bin', ['-inline', 'off'], release='t2')
        self.assertIn('wibo "%s" -dll "%s" -pragma "cplusplus off" %s -inline off -Isrc -prefix "Z:\\cwtools\\cw_builtins.h" -o build/equiv/u.o src/u.c'
                      % (compiler_scan.WRAPPER, PLUGIN, compiler_scan.CODEWARRIOR_PLUGIN_FLAGS), said)
        self.assertLess(said.index(compiler_scan.WRAPPER_CHECK), said.index('wibo "'), 'the wrapper is looked for first')
        self.assertNotIn('-proc', said)

    def test_the_steps_of_a_command_line_release_have_no_wrapper(self):
        said = equiv.codewarrior_steps(self.unit(), 'u.1', '/sdk/cw/mwshc.exe', 'bin', [], release='t1')
        self.assertNotIn('mwccwrap', said)
        self.assertIn('wibo "/sdk/cw/mwshc.exe" %s ' % compiler_scan.CODEWARRIOR_FLAGS, said)

    def test_the_line_of_an_entry_has_the_plugins_options(self):
        self.assertEqual(equiv.proved_with(self.unit()),
                         'compiled with `codewarrior` t2, `%s -inline off`' % compiler_scan.CODEWARRIOR_PLUGIN_FLAGS)


class Builds(Repo):
    def test_the_matching_build_is_told_a_plugin_apart(self):
        said = {'compiler': 'codewarrior', 'release': 't2', 'flags': ['-inline', 'off']}
        self.assertEqual(compiler_scan.unit_answer(said, 'sdk', 'sdk/bin', program=PLUGIN),
                         'cwp:%s\n%s -inline off' % (PLUGIN, compiler_scan.CODEWARRIOR_PLUGIN_FLAGS))

    def test_build_sh_runs_a_plugin_through_the_wrapper(self):
        text = open(os.path.join(ROOT, 'template', 'build.sh')).read()
        self.assertIn('(cwp:*)', text)
        self.assertIn('wibo "${MWCCWRAP:-/opt/mwccwrap/mwccwrap.exe}" -dll "${at#cwp:}" -pragma "cplusplus off" $flags', text)


class Carried(unittest.TestCase):
    FOLDER = os.path.join(TOOLS, 'tools-image', 'mwccwrap')

    def test_the_folder_holds_the_source_and_both_notices(self):
        for name in ('mwccwrap.c', 'pluginlib.c', 'cw_types.h', 'host_ctx.h', 'pluginlib3.def', 'LICENSE', 'LICENSE.reshaped'):
            self.assertTrue(os.path.isfile(os.path.join(self.FOLDER, name)), name)
        for name in ('LICENSE', 'LICENSE.reshaped'):
            text = open(os.path.join(self.FOLDER, name)).read()
            self.assertIn('Copyright (c)', text, name)
            self.assertIn('The above copyright notice and this permission notice shall be included', text, name)

    def test_the_image_builds_it_and_keeps_the_notices_beside_it(self):
        text = open(os.path.join(TOOLS, 'tools-image', 'Dockerfile')).read()
        self.assertIn('i686-w64-mingw32-gcc', text)
        for name in ('mwccwrap.exe', 'PluginLib3.dll', 'LICENSE', 'LICENSE.reshaped'):
            self.assertIn('/src/' + name, text, '%s is copied into /opt/mwccwrap' % name)
        self.assertIn('/opt/mwccwrap/', text)


if __name__ == '__main__':
    unittest.main()
