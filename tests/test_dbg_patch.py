#!/usr/bin/env python3
"""scripts/tools/9-runtime/dbg_patch.py, the template of the serial debugger's patcher: the executable gets a jump at its start and the
payload at its end; the game's own values are empty until the prompt has filled them and the build refuses until then. No game data.
Stdlib only.
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '9-runtime')
sys.path.insert(0, TOOLS)
import dbg_patch  # noqa: E402

NOPS = b'\x09\x00' * 6


def image(size=64):
    return struct.pack('<HHIIII', 0xA000, 0x0009, dbg_patch.MAGIC, 0, 0, 0) + b'\xAA' * (size - 20)


class Template(unittest.TestCase):
    def test_the_skills_copy_has_no_game_in_it(self):
        self.assertIsNone(dbg_patch.BASE)
        self.assertIsNone(dbg_patch.POLLED)
        with self.assertRaises(SystemExit) as e:
            dbg_patch.need_game()
        self.assertIn('BASE and POLLED', str(e.exception))

    def test_a_filled_copy_is_let_through(self):
        saved = dbg_patch.BASE, dbg_patch.POLLED
        self.addCleanup(lambda: setattr(dbg_patch, 'BASE', saved[0]) or setattr(dbg_patch, 'POLLED', saved[1]))
        dbg_patch.BASE, dbg_patch.POLLED = 0xAC00A000, ('a', 'b')
        dbg_patch.need_game()

    def test_the_payload_start_names_no_address_of_a_game(self):
        with open(os.path.join(TOOLS, 'serial_payload', 'entry.src')) as f:
            text = f.read()
        for token in ('@BASE@', '@TOP@', '@RESUME@'):
            self.assertIn(token, text)
        filled = dbg_patch.fill(text, 0xAC00A000, 0x8C01000C)
        self.assertNotIn('@BASE@', filled)
        self.assertIn("h'AC00A000", filled)
        self.assertIn("h'AC00C000", filled)
        self.assertIn("h'8C01000C", filled)

    def test_every_call_into_the_compiled_c_keeps_the_float_mode(self):
        with open(os.path.join(TOOLS, 'serial_payload', 'entry.src')) as f:
            ops = [' '.join(line.split(';')[0].split()) for line in f]
        ops = [o for o in ops if o]
        calls = [i for i, o in enumerate(ops) if o.startswith('jsr ')]
        self.assertEqual(len(calls), 2)
        for i in calls:
            self.assertIn('sts.l fpscr,@-r15', ops[i - 3:i])
            self.assertEqual(ops[i + 2], 'lds.l @r15+,fpscr')       # after the delay slot

    def test_the_executables_base_comes_from_the_base_file_as_a_cached_address(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        for text, want in (('0c010000\n', 0x8C010000), ('8C010000', 0x8C010000), ('AC010000', 0x8C010000)):
            with open(os.path.join(tmp, 'BASE'), 'w') as f:
                f.write(text)
            self.assertEqual(dbg_patch.exe_base(os.path.join(tmp, 'BASE')), want)


class Patch(unittest.TestCase):
    def test_the_start_jumps_to_the_payload_appended_on_a_word_boundary(self):
        game = NOPS + b'GAMECODE' + b'\x01\x02'                     # 22 bytes: padded to 24
        out = dbg_patch.patch(game, image(), 0x8C123456, 0x8C0ABCDE, base=0x8C010000)
        at = 0x8C010000 + 24
        self.assertEqual(out[:8], struct.pack('<4H', 0xD001, 0x402B, 0x0009, 0x0009))
        self.assertEqual(struct.unpack_from('<I', out, 8)[0], at)
        self.assertEqual(out[12:22], game[12:])                     # nothing else of the game changes
        self.assertEqual(struct.unpack_from('<IIII', out, 24 + 4), (dbg_patch.MAGIC, 0x8C123456, 64, 0x8C0ABCDE))
        self.assertEqual(len(out), 24 + 64)

    def test_the_jump_follows_the_executables_base(self):
        out = dbg_patch.patch(NOPS + b'x' * 4, image(), 0, base=0x8C020000)
        self.assertEqual(struct.unpack_from('<I', out, 8)[0], 0x8C020000 + 16)

    def test_an_executable_that_does_not_start_with_six_nops_is_refused(self):
        with self.assertRaises(SystemExit):
            dbg_patch.patch(b'\x01' * 32, image(), 0, base=0x8C010000)

    def test_an_image_without_the_header_or_too_big_for_its_room_is_refused(self):
        with self.assertRaises(SystemExit):
            dbg_patch.patch(NOPS + b'x' * 8, b'\x00' * 64, 0, base=0x8C010000)
        with self.assertRaises(SystemExit):
            dbg_patch.patch(NOPS + b'x' * 8, image(dbg_patch.ROOM), 0, base=0x8C010000)

    def test_a_function_is_found_by_name_in_the_map(self):
        with tempfile.NamedTemporaryFile('w', delete=False, suffix='.map') as f:
            f.write("  _frameWait   H'8C0B1234     DAT\n")
        self.addCleanup(os.remove, f.name)
        self.assertEqual(dbg_patch.address('frameWait', f.name), 0x8C0B1234)
        self.assertEqual(dbg_patch.address('8C000100', f.name), 0x8C000100)
        with self.assertRaises(SystemExit):
            dbg_patch.address('missing', f.name)


class Room(unittest.TestCase):
    def test_the_payload_already_in_a_built_executable_is_left_out_of_the_search(self):
        built = dbg_patch.patch(NOPS + b'GAME' + struct.pack('<I', 0xAC00A010), image(), 0, base=0x8C010000)
        left = dbg_patch.before_patch(built, 0x8C010000)
        self.assertEqual(len(left), 20)                              # up to where the payload starts
        self.assertEqual(left[12:], b'GAME' + struct.pack('<I', 0xAC00A010))
        self.assertEqual(dbg_patch.before_patch(NOPS + b'GAME', 0x8C010000), NOPS + b'GAME')


    def test_a_word_pointing_into_the_room_is_found_in_any_mirror_and_others_are_not(self):
        code = struct.pack('<5I', 0x8C00A010, 0x0C00B000, 0xAC00BFFC, 0x8C00C000, 0x8C009FFC)
        self.assertEqual(dbg_patch.room_users(code, 0x8C010000, 0xAC00A000), [0, 4, 8])

    def test_a_number_that_only_looks_like_one_is_not(self):
        self.assertEqual(dbg_patch.room_users(struct.pack('<2I', 0x0000A010, 0x1C00A010), 0x8C010000, 0xAC00A000), [])


class Flag(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env = os.path.join(self.tmp, '.env')
        saved = os.environ.pop('SERIAL_DEBUG', None)
        self.addCleanup(lambda: saved is None or os.environ.__setitem__('SERIAL_DEBUG', saved))

    def line(self, text):
        with open(self.env, 'w') as f:
            f.write(text)
        return dbg_patch.wanted(self.env)

    def test_off_without_a_line_or_with_zero_and_on_with_one(self):
        self.assertFalse(dbg_patch.wanted(self.env))
        self.assertFalse(self.line('SDK_PATH=x\n'))
        self.assertFalse(self.line('SERIAL_DEBUG=0\n'))
        self.assertTrue(self.line('SERIAL_DEBUG="1"\n'))
        self.assertTrue(self.line('SERIAL_DEBUG=1   # on\n'))

    def test_another_value_stops_the_build(self):
        with self.assertRaises(SystemExit):
            self.line('SERIAL_DEBUG=yes\n')


if __name__ == '__main__':
    unittest.main()
