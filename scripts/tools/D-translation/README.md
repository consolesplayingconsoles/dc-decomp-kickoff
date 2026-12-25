# Decomp-based project D: language translation

The game's text in another language, built into a copy of your own disc. It needs no C, since the build takes the assembly for
whatever has no C yet, so it can start as soon as the maps of step 3 exist.

**Early stage.** The decomp gives a translation its maps and its rebuild; the translation's own process is still to be built. If
translating games is what you do, you are invited: to build a process on this, to bring your libraries and tools in, or to tell
us what a translator needs that is missing. Contributions are welcome.

## What the decomp gives

- **The text map** (`text-map/`): every string of the executable with its address, its encoding and every pointer to it
  (`exe_strings.tsv`), and the text density of every disc file (`files.tsv`).
- **The text dump** (`text-dump/`): the game's own text files as they are, for the files listed in `models.txt` (`text <disc path>`).
- **Every texture on one page** (`bash textures.sh <disc.gdi>`), to look through for drawn text.
- **The rebuild.** Text in the executable is changed in the data words of `asm/` (`tools/1-2-baseline/apply_bin.py` writes a
  modified executable's changes into them) and built with `DC_EXPECT_CHANGES=1 bash build.sh`: the build no longer matches the original, and that switch lets a changed game through. Changed disc files go under `disc/`, at the same path as on the disc,
  and a file that grows is moved to free sectors by `tools/8-build/disc_patch.py`.
- **The disc.** `bash disc.sh <disc.gdi>` writes the rebuilt executable and the changed files into a copy of your disc.

## What Shuriken Explorer offers a translator

[Shuriken Explorer](https://consolesplayingconsoles.github.io/dc-shuriken-explorer/) opens your disc and your decomp in the browser:

- **Images and textures**, shown as the game draws them, so text that is a picture is found by eye.
- **The game's strings.**
- **Sounds**, played in the page, for the lines that are voiced.
- **The code**, the C beside the disassembly, for the function that reads a text file or draws a line.

## What three translations showed

Three Dreamcast translations were made on these tools. What held across them:

- **Find the text by content.** The files with the densest runs of Shift-JIS characters hold it; a file's name is a hint. One
  game had none, only pictures.
- **Longer text is moved, not squeezed.** The translated text is written again in full and the table of offsets in front of it is
  rewritten. First check how the game reaches a line: by its index in that table, or by its position.
- **The font.** A Japanese font may have full-width Latin letters and no accented ones. The missing letters are drawn into
  slots the game never uses, and the text is encoded to those slots. Look first: a font may already hold what the language needs.
- **Text in pictures.** A label seen on the screen that is in no file as text is a texture. Its piece of the texture is found by
  what it shows, not by its position in the file. A pixel format that does not survive a full re-encode gets only its changed
  pixels written back.
- **Width.** One Japanese character leaves no room for a word: short labels that are standard in the target language fit.
- **Proof is the running game.** A preview of a repainted picture or a rebuilt file is checked on the screen, screen by screen.

## What to do

**The analysis is the agent's.** The maps say where text is; what it takes to change it is worked out per game, by reading the
files and the code that uses them:

- **Where the text lives.** `text-map/exe_strings.tsv` has the executable's strings with every pointer to them; `files.tsv` has
  the text density of each disc file. A game may keep nearly all its text in its own message files, one set per language. List
  those in `models.txt` (`text <disc path>`) so `text-dump/` holds them.
- **The format of those files.** Work out their layout from the bytes and from the function that reads them: the encoding, how a
  line ends, the tables of offsets or lengths in front of the text.
- **The font.** Find where the glyphs are and whether the target language's characters have one; add the missing ones.
- **Length.** A translated line is longer. Find the buffers and slots with a fixed size (a field, a file's slot in a table on the
  disc) and test with a deliberately long text. A file that grows is moved to free sectors of the disc by
  `tools/8-build/disc_patch.py`; a table in the executable that records its position and size is changed in `asm/`.
- **Text in images.** `bash textures.sh <disc.gdi>` puts every texture on one page; a person looks through it for drawn text.

The text is the user's or the translator's to write. The agent's part is finding, format, font, limits and the rebuild.

The rebuild is in "What the decomp gives" above.

## Files it reads and writes

- Reads `text-map/`, `text-dump/`, `models.txt`, `asm/`, the disc.
- Writes `asm/` (changed text), `disc/` (changed files), a copy of the disc.
