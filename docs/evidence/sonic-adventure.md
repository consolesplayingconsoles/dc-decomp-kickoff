# Sonic Adventure

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

### Europe, MK-51000 V1.003: the run and what it showed (2026-10-15)
- Run: kicked off 2026-10-15 (skill unstable), on macOS
- Executable: 6,735,296 bytes, linked at 0x8C010000; SDK by banners: Shinobi 1.41, Kamui 1.06, Ninja 01000081 (Feb-Mar 1999),
  ntUtl 2.00 (Aug 1999), CRI ADX 5.5x
- Functions: 6,022 in the executable; named: 4,417 (1,088 at the kick-off); build: MATCH
- Overlays: 200 of the 232 disc files with code (stages, bosses, events, Chao), 21,074 functions, 12,483 named; 32 files out
  of scope, each with its reason in `overlays.tsv`
- C units: a matching decomp. 48.5% of the executable's functions (9.2% of its bytes) and 6,663 overlay functions in 1,045
  units rebuilt byte for byte; most of the C comes from the matching decompilation of the Japanese release
  (reshaped/sonic-adventure), ported to this release
- SDK source: 256 library functions whose bytes the supplied SDK source reproduces (`sdk-verified.txt`)
- What broke or surprised -> what changed in the skill: the game's own code matches an older compiler than the SDK units
  (SHC 5.1 Release 4 against Release 13) -> units can name their compiler (`+r04`, `SDK_R04_PATH`); most of the game's code is
  in overlays on the disc, each linked at its own address -> `overlays.tsv` and `build_overlays.sh`, the overlays
  counted apart in the progress report (`tools/overlay/progress.py`)
