# Illbleed

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

### Japan (Crazy Games), T45601M V1.003: the run and what it showed (2026-10-13)
- Run: 2026-10-13
- Executable: 1,391,108 bytes, linked at 0x8C010000; SDK by banners: libraries dated 1999 to Nov
  2000, no preserved release contains them all; SDK era: KAMUI 1.11, Shinobi 1.76, Ninja
  01100114, ADX 5.93
- Functions: 4,245; named: about 2,000, mostly Sega library code; build: rebuilds the executable
  byte for byte
- Text map: the executable has almost no text of its own (developer error messages). The game keeps
  its text in separate message files on the disc, one set per language (found from the file
  names), so nothing has to be decompiled to reach it; textures: 17,269 dumped to one page for a
  person to look through
- The disc also carries the Dreamarena online browser, a separate program: left out of the analysis
- What changed in the skill: the text map lists every image (`images.tsv`) instead of guessing
  which ones have text

## Decomp-based project D: Language translation

### Decomp-based project D: a Spanish translation target and the four jobs it needs (2026-10-13)
- On request from a Dreamcast-Talk member as a Spanish translation target; the
  Japanese release, as they suggested
- What it showed: a translation here is doable, with four jobs the skill does not do for you:
  the message files are not plain text (their format has to be worked out); the font needs room
  for Spanish characters (ñ á é í ó ú ¿ ¡); Spanish runs longer than English and the game may have
  fixed buffers (a long-text test, as on Boku Doraemon, shows it); text drawn into images has to be
  found by eye on the texture page. The same four were solved on Boku Doraemon
