"""What a complete decomp is given: the compiler fetch every decomp starts with (template/get_compilers.py) and the README it ends with
(template/README-complete.md). The fetch checks each download against its hash and writes SDK_PATH into the decomp's .env without
replacing one that is already there; the complete README uses only the fields the template README fills, has both mode blocks to choose
from, and the completion rule reads the same in SKILL.md and template/AGENTS.md. No network: the downloads are made up."""
import hashlib
import importlib.util
import io
import os
import re
import tarfile
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, 'template')


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def load_fetcher():
    spec = importlib.util.spec_from_file_location('get_compilers', os.path.join(TEMPLATE, 'get_compilers.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def archive(members):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


class TestGetCompilers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.module = load_fetcher()
        first = archive({'bin/SHC.EXE': b'shc', 'bin/ASMSH.EXE': b'asm', 'lib/other.txt': b'no'})
        second = archive({'bin/LNK.EXE': b'lnk', 'bin/elf2bin.exe': b'elf', 'bin/SHC.EXE': b'newer shc'})
        self.downloads = {'a.tar.gz': first, 'b.tar.gz': second}
        self.module.ARCHIVES = (
            ('a.tar.gz', hashlib.sha256(first).hexdigest(), None),
            ('b.tar.gz', hashlib.sha256(second).hexdigest(), {'bin/LNK.EXE': 'lnk.exe', 'bin/elf2bin.exe': 'elf2bin.exe'}),
        )
        patch = mock.patch.object(self.module, 'fetch', side_effect=lambda name, digest: self._fetch(name, digest))
        patch.start()
        self.addCleanup(patch.stop)

    def _fetch(self, name, digest):
        data = self.downloads[name]
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('%s has the wrong SHA-256' % name)
        return data

    def run_fetch(self, *extra):
        with mock.patch('sys.stdout', new=io.StringIO()):
            self.module.main(['get_compilers.py', os.path.join(self.tmp, 'compilers')] + list(extra))

    def test_programs_are_put_in_bin(self):
        self.run_fetch()
        names = sorted(os.listdir(os.path.join(self.tmp, 'compilers', 'bin')))
        self.assertEqual(names, ['ASMSH.EXE', 'SHC.EXE', 'elf2bin.exe', 'lnk.exe'], 'bin holds the wanted programs and nothing else')

    def test_the_release_archives_give_the_optimizer_with_their_linker(self):
        """The build's size step links through Hitachi's optimizer (OPTLNKSH.EXE, which starts OPTSH.EXE and lnk.exe from its own folder):
        without it the game block may not fit. The fetch takes both from the archive that holds the linker, under the names the build copies."""
        module = load_fetcher()
        wanted = {}
        for name, digest, members in module.ARCHIVES:
            if members and 'lnk.exe' in members.values():
                wanted = members
        self.assertEqual(wanted.get('bin/optlnksh.exe'), 'OPTLNKSH.EXE', 'the optimizing linker is fetched')
        self.assertEqual(wanted.get('bin/optsh.exe'), 'OPTSH.EXE', 'the program it starts is fetched')

    def test_a_download_with_the_wrong_hash_stops_everything(self):
        self.downloads['b.tar.gz'] = archive({'bin/LNK.EXE': b'tampered'})
        with self.assertRaises(SystemExit):
            self.run_fetch()
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'compilers', 'bin')), 'nothing is written when a check fails')

    def test_sdk_path_is_written_to_a_new_env(self):
        self.run_fetch(self.tmp)
        env = read_file(os.path.join(self.tmp, '.env'))
        self.assertIn('SDK_PATH="%s"' % os.path.join(self.tmp, 'compilers'), env)

    def test_an_existing_sdk_path_is_kept(self):
        with open(os.path.join(self.tmp, '.env'), 'w') as f:
            f.write('SDK_PATH="/my/own/sdk"\n')
        self.run_fetch(self.tmp)
        self.assertEqual(read_file(os.path.join(self.tmp, '.env')), 'SDK_PATH="/my/own/sdk"\n', 'the user\'s own SDK is not replaced')

    def test_other_settings_in_env_are_kept(self):
        with open(os.path.join(self.tmp, '.env'), 'w') as f:
            f.write('SERIAL_DEBUG=0')
        self.run_fetch(self.tmp)
        env = read_file(os.path.join(self.tmp, '.env'))
        self.assertTrue(env.startswith('SERIAL_DEBUG=0\n'), 'a line without a final newline is not glued to the new one')
        self.assertIn('SDK_PATH=', env)


def read_file(path):
    with open(path) as f:
        return f.read()


class TestTemplateShipsTheFetch(unittest.TestCase):
    def test_skill_lists_it_among_the_template_files(self):
        self.assertIn('`get_compilers.py`', re.search(r'copy `template/` \((.*?)\)\),', read('SKILL.md'), re.S).group(1),
                      'SKILL.md says the template files copied into a new decomp, and this is one of them')

    def test_the_complete_readme_runs_it_from_the_root(self):
        self.assertIn('python3 get_compilers.py ../compilers .', read('template', 'README-complete.md'))


class TestCompleteReadme(unittest.TestCase):
    def tokens(self, text):
        return set(re.findall(r'@[A-Z_]+@', text))

    def test_fields_are_ones_the_template_readme_fills(self):
        extra = self.tokens(read('template', 'README-complete.md')) - self.tokens(read('template', 'README.md'))
        self.assertEqual(extra, set(), 'SKILL.md fills the fields of README.md; a new one in the complete README would stay empty')

    def test_both_modes_have_a_block_to_keep(self):
        text = read('template', 'README-complete.md')
        for mode in ('equivalent', 'matching'):
            self.assertEqual(len(re.findall(r'<!-- MODE: %s ' % mode, text)), 1, 'one %s block' % mode)
            self.assertEqual(len(re.findall(r'<!-- /MODE: %s -->' % mode, text)), 1, 'its closing marker')

    def test_the_progress_block_is_there_for_the_hook(self):
        text = read('template', 'README-complete.md')
        self.assertIn('<!-- progress -->\n@PROGRESS@\n<!-- /progress -->', text)

    def test_it_claims_and_promotes_nothing_of_the_kickoff_authors(self):
        text = read('template', 'README-complete.md').lower()
        for wanted_absent in ('instagram', 'consolesplayingconsoles.com', 'work of consoles playing consoles', 'about the author'):
            self.assertNotIn(wanted_absent, text, 'a decomp made by someone else must not carry the kickoff author\'s name, claims or links')

    def test_the_credit_line_names_the_kickoff(self):
        line = [l for l in read('template', 'README-complete.md').splitlines() if l.startswith('- **Credit')][0]
        self.assertIn('dc-decomp-kickoff', line, 'asking for credit includes the tools the decomp was made with')

    def test_mods_and_ports_can_be_left_out(self):
        text = read('template', 'README-complete.md')
        for section in ('## Examples', '## Ports'):
            before = text[:text.index(section)].rstrip().splitlines()[-1]
            self.assertIn('optional: delete this whole section', before, '%s says it can be deleted' % section)

    def test_it_does_not_ask_for_a_katana_sdk(self):
        text = read('template', 'README-complete.md')
        self.assertIn('No Katana SDK is needed', text)
        self.assertNotIn('and a Katana SDK', text)


class TestCompletionRule(unittest.TestCase):
    def section(self, name, heading):
        text = read(name)
        start = text.index(heading)
        end = text.index('4. Commit all of it together', start)
        return text[start:end].split('\n', 1)[1]

    def test_skill_and_template_agents_say_the_same(self):
        self.assertEqual(self.section('SKILL.md', '### When the decomp is complete'),
                         self.section(os.path.join('template', 'AGENTS.md'), '## When the decomp is complete'),
                         'the two files an agent always has loaded carry this rule in the same words')

    def test_the_user_is_asked_and_the_readme_is_merged(self):
        text = self.section('SKILL.md', '### When the decomp is complete')
        self.assertIn('Ask the user to confirm', text)
        self.assertIn('merge, never overwrite', text)


if __name__ == '__main__':
    unittest.main()
