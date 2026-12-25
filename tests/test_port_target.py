#!/usr/bin/env python3
"""The port build is told which port to build (scripts/tools/A-port/linux-x86-64/native_build.py). The runtime the host ports share is
port/runtime/; what one port needs of its own (its entry, window, drawing, build container) is a folder beside it, port/<port>/.
No port is the default: a build that names none, or one the repo does not have, stops and says which ones there are.
The template holds a folder only for a port that has a skeleton. No game data, no compiler: a temp repo. Stdlib only.
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TOOLS = os.path.join(SKILL, 'scripts', 'tools')


class PortTarget(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='port_target')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for d in ('src', os.path.join('port', 'runtime'), os.path.join('port', 'third_party'), 'tools', os.path.join('port', 'linux-x86-64'),
                  os.path.join('port', 'other')):
            os.makedirs(os.path.join(self.tmp, d))
        for name in ('window.c', 'entry.c', 'window.h', 'README.md'):
            with open(os.path.join(self.tmp, 'port', 'linux-x86-64', name), 'w') as fp:
                fp.write('\n')
        with open(os.path.join(self.tmp, 'src', 'a.c'), 'w') as fp:
            fp.write('int f(void) { return 0; }\n')
        shutil.copy(os.path.join(TOOLS, 'toolpath.py'), os.path.join(self.tmp, 'tools'))
        os.makedirs(os.path.join(self.tmp, 'tools', 'common'), exist_ok=True)
        shutil.copy(os.path.join(TOOLS, 'common', 'layout.py'), os.path.join(self.tmp, 'tools', 'common'))
        os.makedirs(os.path.join(self.tmp, 'tools', '5-generated'))
        shutil.copy(os.path.join(TOOLS, '5-generated', 'sdk_place.py'), os.path.join(self.tmp, 'tools', '5-generated'))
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
        spec = importlib.util.spec_from_file_location('native_build_target', os.path.join(self.tmp, 'tools', 'A-port', 'linux-x86-64', 'native_build.py'))
        self.nb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.nb)

    def test_a_named_target_gives_its_c_files(self):
        self.assertEqual(self.nb.target_sources('linux-x86-64'),
                         ['port/linux-x86-64/entry.c', 'port/linux-x86-64/window.c'],
                         'the C files of the port folder, in order, and nothing else')

    def test_no_target_named_stops_and_lists_them(self):
        with self.assertRaises(SystemExit) as stop:
            self.nb.target_sources(None)
        self.assertIn('linux-x86-64', str(stop.exception), 'the message names the ports the repo has')
        self.assertIn('other', str(stop.exception), 'every port folder is named')
        self.assertNotIn('runtime', str(stop.exception), 'the shared runtime is not a port')
        self.assertNotIn('third_party', str(stop.exception))

    def test_an_unknown_target_stops_and_lists_them(self):
        with self.assertRaises(SystemExit) as stop:
            self.nb.target_sources('amiga')
        self.assertIn('amiga', str(stop.exception), 'the message says which name was not found')
        self.assertIn('linux-x86-64', str(stop.exception), 'and names the ports the repo has')


class TemplatePorts(unittest.TestCase):
    def test_every_port_of_the_template_is_a_skeleton_with_its_readme(self):
        root = os.path.join(SKILL, 'template', 'port')
        ports = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)) and d not in ('runtime', 'third_party'))
        self.assertEqual(ports, ['linux-x86-64', 'macos-arm64'], 'a port is in the template when it has code to copy')
        for name in ports:
            self.assertTrue(os.path.exists(os.path.join(root, name, 'README.md')), 'port/%s has a README.md' % name)
            self.assertTrue([f for f in os.listdir(os.path.join(root, name)) if f.endswith('.c')], 'port/%s has code' % name)

    def test_the_shared_runtime_has_no_host_entry(self):
        runtime = os.path.join(SKILL, 'template', 'port', 'runtime')
        for name in ('runner.c', 'platform.c', 'draw.c', 'render.c'):
            self.assertFalse(os.path.exists(os.path.join(runtime, name)), '%s is one port\'s code, not the shared runtime\'s' % name)

    def test_every_port_has_its_tools_page(self):
        root = os.path.join(SKILL, 'scripts', 'tools', 'A-port')
        ports = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)) and d != '__pycache__')
        self.assertIn('linux-x86-64', ports)
        for name in ports:
            self.assertTrue(os.path.exists(os.path.join(root, name, 'README.md')), 'tools/A-port/%s has a README.md' % name)


if __name__ == '__main__':
    unittest.main()
