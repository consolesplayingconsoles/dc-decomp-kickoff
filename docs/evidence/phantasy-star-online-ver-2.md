# Phantasy Star Online Ver. 2

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

### US, MK-51193 V1.004: the run and what it showed (2026-10-07)
- Run: 2026-10-07, stopped at step 1
- The boot file (157 KB, Shinobi 1.757) has none of the game's text: a core that loads the game's
  code at runtime (the disc holds 129 `.BIN` and 516 `.REL` files); the big `2_DP.BIN` (2.8 MB,
  SDK R9 exact) is the bundled Dream Passport 2 browser, kicked off by mistake before checking its
  text (kept as its own local repo)
- Ports checked for names: PC (no symbols, no `.pdb`), GameCube Episode I & II (no map; its extra
  `.dol`s are a web browser and its debug build), the GameCube decomp (9 game files, C++ classes
  whose names do not appear in the Dreamcast build): none carries names over automatically
- What changed: step 1 "check it is the game", runtime-loaded code named as a limit; "check for
  symbols first" in `port-symbols.md`
- What it would need: a second phase. The skill expects the whole game in one executable at a fixed
  address; PSO loads its game code into RAM at runtime from other files on the disc. Asked on the
  Dreamcast-Talk thread how PSO DC loads its code; nothing from the PC or GameCube builds carried over
