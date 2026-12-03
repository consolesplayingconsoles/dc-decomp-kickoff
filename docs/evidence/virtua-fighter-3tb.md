# Virtua Fighter 3tb

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

### US, MK-51001 V1.002: the run and what it showed (2026-10-07)
- Run: 2026-10-07, naming only (for another team's decomp; no repo kicked off), on macOS (Docker)
- Executable: 1,179,648 bytes, linked at 0x0C010000 (16,517 pointers; 11 at 0x8C010000); SDK by
  banners: none of the game's 6 library builds (Jan 1999, GDFS 0.53 of Aug 1998) is in any
  preserved release: it sits between Katana 0.40 and 1.0B2; SDKs used: 0.40 Release.4, 1.55J, R9,
  R10.1, R11b
- Functions: 1,906 at first (27% of the executable), 2,306 after seeding (32%); the other team's
  own baseline is 2,398 (37%): most of the executable is data
- Named (after seeding): 126 (97 SDK, of which 0.40 added 44; 22 from the Crazy Taxi decomp's
  NAOMI library names; 3 from a names table since dropped; 4 wrappers); before seeding, 97 of 116 signature names did not
  appear anywhere in that team's repo
- What broke or surprised -> what changed:
  - 1998 libraries use another banner form -> `banners.py` / `sdk_scan.py` read both; 0.40 added
  - A sister decomp (same developer's library) named what no SDK could -> "From another decomp's
    names" in `sdk-signatures.md`
  - The other team's best SDK matches came from an SDK sample program's ELF of the exact library
    version -> "sample programs" note
  - Analysis reached a quarter of the executable -> `seed_funcs.py` + `SeedFuncs.java`, coverage
    note in step 3
  - Tiny collisions (a video-player function name in a fighting game) -> suspect-name note in step 4
  - PC (Sega ALLS, 2023) version: a modern host engine around the arcade original, no symbols
  - More 1998-1999 SDK tables tried after that (R4: 1,035 signatures; R1.42J's 13 prebuilt
    samples with their link maps: 2,141; R1.42J's own libraries, unpacked from its InstallShield 3
    installer with `is3_extract.py`: 2,943): +0, +0 and +1 names. The game's libraries are in no
    preserved release; the tables stay for the next early game
  - Cheat codes (the Dreamcast-Talk CodeBreaker list, same release): 5 RAM variables named
    (both players' health, the round timer, the win counters), none of them in that team's repo
  - The 1998 Set 5.05 table from the Tower of Babel dev kit demo (below): +0, 1 ambiguous. VF3tb's
    Kamui is not Set 5's either
