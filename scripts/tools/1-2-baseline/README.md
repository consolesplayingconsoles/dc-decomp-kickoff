# Steps 1-2: setup and baseline

Steps 1 and 2 turn a disc into a repo: the executable and its base, the SDK's names applied, one assembly file per function and a build that reproduces the original byte for byte.

The kickoff runs steps 1 and 2, before the repo exists. Here: how they work, what each
action is about, and what is done in the repo afterwards.

## How the steps work

**Step 1, from the disc to what is known about it.** The executable is read out of the disc image
([gdi_read.py](gdi_read.py)), its load address and its SDK release are worked out from its own contents (`setup/linkbase.py`,
`setup/banners.py`, `setup/sdk_scan.py`), and every disc file is classified so code outside the main executable is found
([overlay_scan.py](overlay_scan.py)).

**Step 2, from the executable to a repo that rebuilds it.** The executable is taken apart and put back together. Its code is
divided into functions, the functions that are the SDK's get their names, and the whole is written out as one assembly file per
function whose build gives back the original byte for byte. The compilers that built it are found along the way, because from
here on C replaces that assembly piece by piece, and each piece has to compile to the bytes it replaces or be proven to behave
the same.

[symbolize.py](symbolize.py) and [movecheck.py](movecheck.py) make and check the movable form of the split, where every
address is a name, for a build whose code changes size (step 8).

## What to do

What each of the kickoff's actions is about and what to watch for (the paths are the kickoff's):

- **1.1 Which SDK: the forms a release comes in.** If the user already has several SDKs, they can instead point at one folder holding all of them (images, zips or folders) and run `sdk_scan.py <that folder> <1ST_READ.BIN>`. Older releases ship inside InstallShield cabinets: `scripts/tools/1-2-baseline/setup/sdk_unpack.sh <image> <out>` lays any of them out as plain files (Docker, any OS) before `sdk_sigs.sh`. The 1998-1999 releases (R1.42J, 2.00J) are InstallShield 3 self-extractors instead: `python3 scripts/tools/1-2-baseline/setup/is3_extract.py <SETUP.EXE> <out>` (stdlib) unpacks every archive inside. Some discs also carry a samples zip with prebuilt sample programs and their link maps: those link the release's libraries, so hashing them (ELFs in `elf/`, `map_names.py` output in `names/`, then `ExportSigs.java` in folder mode as `sdk_sigs.sh` does) is a signature table too, with no installer to unpack.
- **1.2 The game's other builds.** Hidden Palace lists a game's prototypes with their build dates, and Redump each region's retail disc with its header (product number, version, date). Regions mastered within weeks of each other are likely one build tree with one toolchain, so what is learned about one region's compilers is worth trying on the others; a prototype is an earlier build of the same code. The `dated` line of `compiler_scan.txt` stays this disc's own date: a compiler newer than a prototype can still have built the final game. A site's date is checked against the disc's header where the user has the disc, and the header wins. dc-sdk-decomp-guide's `COMPILERS.md` lists the compiler each SDK release ships: for the release the game's libraries come from, that compiler is the first to try for the game code.
- **2.1 Ghidra: how much it finds.** Compare the bytes inside functions with the executable's size. A game is often mostly data (models, tables), so a third can be normal; a whole region with `rts` instructions and no functions is code the analysis never reached. `scripts/tools/1-2-baseline/seed_funcs.py` lists function starts in uncovered stretches; re-import with `-preScript SeedFuncs.java <seeds.txt>` after `DcPre.java` so the analysis follows them. Code reached only through switch tables (`braf` / `jmp @Rn` with a table of offsets) or runs of function pointers stays hidden to both: read those tables when a region still looks like unreached code. The analysis runs from `setup/ghidra/`.
- **2.2 Names.** **The SDK table.** Any SDK layout: the Hitachi tools and the `.lib` files are found by name. Build once per SDK and keep the table beside the SDK folders (not in a scratch dir): it is minutes to an hour of hashing to rebuild. **Why all tables in one run.** A hash that two releases name differently stays ambiguous, so twin stubs (byte-identical code under unrelated names) are never named by which release has which. Only unique matches are applied; the same tables always give the same names. A unique match on a tiny function (a few instructions) can still be a collision with unrelated library code: report short names that make no sense where they sit (a video-player function in a game that plays no video) as suspect, never silently trust them. **What the headers give.** `ApplyHeaders.java` parses the release's headers into the program (R10.1: 2,372 prototypes, 423 structs such as `PDS_PERIPHERAL`, `NJS_OBJECT`, `KMVERTEX`), gives every named function that has a public prototype its real signature, and types the literal-pool words SH-4 calls through, so the decompiler shows `PDS_PERIPHERAL *` where it showed `undefined4`. Only the public API gets a prototype (one named function in five: the rest are library internals).
- **2.3 The split.** [split_asm.py](split_asm.py) writes one assembly file per function and the link order; assembling and linking them gives back the original, byte for byte. That build (`bash build.sh`, `MATCH`) is the baseline every later change is held to.
- **2.4 The masked SDK pass.** `sdk_masked.py` names library code the hashes missed (internal library builds, twin stubs, statics, starts the split missed; `docs/sdk-signatures.md`). [sdk_identical.py](sdk_identical.py) lists the open functions whose bytes are verbatim in the SDK's libraries (`sdk-identical.txt`), which progress counts as done. [sdk_txt.py](sdk_txt.py) records which code is the SDK's, so progress counts the game's own code apart.
- **2.5 Missed functions.** `missed_funcs.py` lists code the analysis did not make into functions (callbacks reached only through tables, getters only through literal pools, state handlers merged into a neighbour, whole functions in a big gap when something points at an entry). Expect hundreds, about half backed by a pointer. They matter for C units, whose ends must be function boundaries.
- **2.6 Routines listed code reaches.** `boundaries.py --discover` finds what listed code jumps or calls to, and the code addresses in pool words it loads and passes on: callbacks, state handlers; each candidate checked, data refused; round after round until one adds nothing, since a routine named only by another unlisted one shows later. Without the values, Jet Set Radio's 830 such routines (151 KB) stayed unlisted until the build from C (step 8) refused to hand on their addresses; from the executable alone the first round names 816 of them.
- **2.7 Function sizes.** The analysis ends a function at a literal pool in the middle of its body, and a size shorter than the code makes every case of that function run to the simulator's step cap (Virtua Tennis: 49 generator timeouts, ~600 short sizes; `tests/checksizes`). [checksizes.py](checksizes.py) and [dupnames.py](dupnames.py) check the list the analysis leaves (`functions.txt`).
- **2.8 Compiler rules.** `compiler_rules.py` reads which compiler and options built each part of the game from the code itself, one original source file at a time, and writes what it finds into `compiler_scan.txt` as hint lines: the compiler family, the releases it can be, an option. Nothing is compiled. When `compiler_scan.txt` states the game's date (`dated <YYYY-MM-DD>`), a release built after that date is left out, and the build date of every release the rules named is printed beside the game's. The guide's `COMPILERS.md` lists the compilers and what can run them.
- **2.9 Library sources (optional in an equivalent decomp, highly recommended in a matching one).** Ask the user for the Shinobi or Kamui library source dump (a path, or "no"). With it:
  `python3 tools/1-2-baseline/sdk_source.py <source folder>...` in the repo. It
  compiles them with the SDK's own shc and keeps every function whose bytes they reproduce: the exact C goes to
  `sdk-source/` (git-ignored), the names to `sdk-verified.txt`, and `progress.py` counts them in. Tell the user
  what it wrote, and that `sdk-source/` is the SDK's own code: adding it to the repo is their choice.
  Report its `suspect` lines as such. Count `@NAMED@` and `@NAMED_SDK@` after it.
- **2.10 The library's compiler.** `sdk_source.py --sweep <source folder>...` runs the same comparison under every release the date and the rules (2.8) leave and counts the functions each reproduces: the source is the library's original C, so the release that reproduces the most built the libraries. Releases that tie wrote the same code there. The source files that tell releases apart are written into `compiler_scan.txt` as hint lines. This is the brute force Kodachi is recommended for (the guide's `COMPILERS.md`).
- **2.11 The game build.** `disc.sh` writes `build/disc/`: a copy of the user's disc with the rebuilt executable and every file under `disc/` (same path as on the disc) written in place, error correction recomputed, read back to verify. A smaller file is padded; a **bigger** one moves into free sectors (GD-ROMs often carry a whole filler track) and its directory entry is repointed.

In the repo afterwards, in both modes: naming. It is fast and safe, and worth doing first.

Rename in `functions.txt`, delete the old `asm/<addr>_FUN_<addr>.src`, re-run `split_asm.py`, build:
still `MATCH` (names never change bytes). A function missed by the analysis (`tools/1-2-baseline/missed_funcs.py`
lists candidates) is added the same way, as `F <addr> <size> FUN_<addr>`. Its size runs to the end
of its last `rts` and delay slot before the next entry, pool included: a function with a literal
pool in the middle of its body (a stray "branch" inside the pool fools a linear sweep) is sized
that way, not by where the sweep stopped.

Optional, when RetroArch with the Flycast core is at hand: `tools/6-agentic/live.py` reads the running game
by address or by name (`python3 tools/6-agentic/live.py watch <name>`, `vec <name>+4`), so a global's
name can be checked against what the value does in play. Setup and commands: `tools/6-agentic/live.py` with
no arguments. Reading the code stays the evidence; a live value confirms it or sends you back.

### Tools for both paths

#### Scripts

| tool | what it does |
|---|---|
| [checksizes.py](checksizes.py) | Functions whose size in functions.txt looks wrong (a literal pool mid-body ended the listing early), with the size that covers the code after it; `--hidden` finds the opposite, an entry listed longer than its code with another function inside it (counted proven, though nothing tests it). Try it (`--hidden`, `--merge`) when: Function sizes look wrong or entries run into each other. Measure: Entries fixed; `build.sh` still prints MATCH. |
| [compiler_rules.py](compiler_rules.py) | Where in the game's code a compiler rule decides, and what it says there: a release or an option. The rules are files of the SDK decomp guide. `--write` puts what it finds in `compiler_scan.txt`. With `<rules folder> [--write]`: try it when: You want to know which compiler and options built a part of the game. Measure: The stretches of code where a rule of dc-sdk-decomp-guide decides, and what it says there (`--write`: as hint lines of `compiler_scan.txt`). |
| [fill.py](fill.py) | Shc's asm output laid out exactly like the game: nop alignment, 0xEE fill, exact size; every other layout is an opt-in `+` option of the unit's header (the matching path below). |
| [missed_funcs.py](missed_funcs.py) | List code the analysis did not make into functions (`--targets`: only what listed code branches or jumps to). |
| [movecheck.py](movecheck.py) | Does the executable move: the named split linked with pads between groups and run against the original. Pieces that share a pool, a far branch or a conditional tail jump stay together. |
| [sdk_identical.py](sdk_identical.py) | Open functions whose bytes are verbatim in the SDK's own compiled library code. Try it when: Functions that look like the SDK's own library code. Measure: Functions byte-identical to the compiled SDK libraries. |
| [sdk_masked.py](sdk_masked.py) | Name more SDK functions after the signature tables: compare instructions, not hashes; library layout and source listings (statics), link order as the check (stdlib). |
| `compiler_scan.txt` | In the repo: which compiler built a part of the game, as address ranges and the repo's defaults, and the hints [compiler_rules.py](compiler_rules.py) writes (read by [../common/compiler_scan.py](../common/compiler_scan.py)). |
| [shc_flags.txt](shc_flags.txt) | The shc flags of every C unit (build.sh and tools/common/fcmp.py read them; a unit adds its own in its header). `shc_flags.<x>.txt`: the set a unit's `+<x>flags` picks instead. |
| [split_asm.py](split_asm.py) | Split a Dreamcast executable into one Hitachi asmsh source per function, and the link order. |
| [units.py](units.py) | The link order with C units in place of the asm files they replace. |
| [overlay_scan.py](overlay_scan.py) | Classify every file of an extracted disc (SH-4 code, ARM code, sound bank, texture, data) and prove whether it holds SH-4 code (`python3 tools/1-2-baseline/overlay_scan.py <dir> [--md]`). |
| [sdk_source.py](sdk_source.py) | Compiles the library sources the user supplied with the SDK's shc; the functions whose bytes they reproduce go to `sdk-source/` (exact C, git-ignored) and `sdk-verified.txt` (names, counted by `progress.py`); the source files that reproduce whole are written as C units a build can take (`sdk-source/units/`). `--sweep`: the same under every release the date and the rules leave, to find which compiler built the library |
| [sdk_txt.py](sdk_txt.py) | Mark which code is Sega's SDK (not the game) for the repo's progress report (`sdk.txt`): the boot block, the library block, single matches. |
| [seed_funcs.py](seed_funcs.py) | Function starts the analysis never reached (stretches no function covers), as seeds for `setup/ghidra/SeedFuncs.java`. |
| [apply_bin.py](apply_bin.py) | Write a modified executable's changes into the repo's asm data words. |
| [gdi_read.py](gdi_read.py) | List or extract files from a Dreamcast GDI, across every data track; extract IP.BIN. |
| [dupnames.py](dupnames.py) | Names `functions.txt` gives to more than one function. |
| [symbolize.py](symbolize.py) | The split's assembly with every address as a name: the source of a movable build. |

#### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_entries.md](PROMPT_entries.md) | Fix the entries the reports flag (new entry, size, merge), then the user's build checks the byte match. |

#### setup/ (the kickoff's own scripts: not copied into decomp repos)

They run from the skill while the repo is being made: the SDK, its signatures and Ghidra, before there is a repo to hold them.

| script | what it does |
|---|---|
| [banners.py](setup/banners.py) | Print the SDK/middleware version banners linked into a Dreamcast executable: name, version, build date. |
| [sdk_scan.py](setup/sdk_scan.py) | Which Katana SDK built this game? Match its library banners against SDK releases: `setup/sdk-banners.tsv` (module, version and build date of every preserved Katana release) or a folder of SDKs. |
| [sdk_unpack.sh](setup/sdk_unpack.sh) | Unpack an SDK image (`.iso`, `.zip` or folder), InstallShield archives included (`unshield-image/`). |
| [sdk_from_iso.py](setup/sdk_from_iso.py) | Lay out the Katana SDK 1.55J from its two disc images (Vol.1 and Vol.2), checked against Redump. |
| [sdk_sigs.sh](setup/sdk_sigs.sh) | Signatures of every exported function in an SDK's libraries, for `ghidra/ApplySigs.java`. |
| [sdk_headers.py](setup/sdk_headers.py) | Copy an SDK's C headers in a form Ghidra's C parser reads (form feeds, Shift-JIS comments, `(Void)` parameter lists, empty attribute macros). |
| [map_names.py](setup/map_names.py) | The code symbols of a linked library from its `.map`, runtime routines included. |
| [linkbase.py](setup/linkbase.py) | Guess the address a Dreamcast executable was linked at, by counting self-pointers: the import base. |
| [iso_extract.py](setup/iso_extract.py) | Copy every file out of a disc image or zip (Joliet or ISO9660, no mounting). |
| [is3_extract.py](setup/is3_extract.py) | Extract InstallShield 3 installers (SETUP.EXE / .Z) as plain files: directory and PKWARE implode, stdlib. |
| [setup_tools.sh](setup/setup_tools.sh) | Install the tools `DC_LOCAL=1` runs on, for a machine without Docker. |
| [ghidra/](setup/ghidra/) | The Ghidra scripts, headless in Docker (`dghidra.sh`; the image from `setup/ghidra/Dockerfile`, built on first use): seed and report (`DcPre`, `DcReport`, `SeedFuncs`), signatures (`ExportSigs`, `ApplySigs`), prototypes and structs from the SDK's headers (`ApplyHeaders`), queries (`Query`: decompiles with FPSCR's PR and SZ at 0 on entry, so float code reads as single precision instead of two branches per instruction), `ExportFeatures`: per-function strings, constants, calls and globals, for port matching. |
| [port/](setup/port/) | Names from a later port that kept its symbols (Android, iOS, PC builds): pair functions and globals with the port's symbols (`docs/port-symbols.md`). |
| [unshield-image/](setup/unshield-image/) | The Docker image `sdk_unpack.sh` uses for InstallShield archives. |

### Files they read and write

- Reads the disc image and the user's SDK folder (`.env`).
- Writes `BASE`, `functions.txt`, `sdk.txt`, `sdk-identical.txt` and, from the SDK's library source, `sdk-verified.txt` and `sdk-source/` (git-ignored); and `objects.txt` (the link order) and `asm/` (one piece
  per function), both git-ignored and rebuilt by `setup.sh` from the user's own disc.

### Matching units: the `@unit` header and its options

A matching unit is a file under `src/` whose first line is an `@unit` header. `build.sh` compiles it with the SDK's `shc`, lays the result out
like the original (`tools/1-2-baseline/fill.py`), assembles it and links it in place of the asm files in its range; the build must still
print `MATCH`. In a project with `MODE: matching` (`status.txt`) this is what "done" means. In an `equivalent` project it is the bonus
tier next to the cases (`tools/sim/equiv.py`). The same tools serve both; nothing here changes a unit that does not ask for it. [units.py](units.py) puts the unit in the link order.

#### The header

```
/* @unit <start>-<end> [@data <dstart>-<dend>] [@ddata <a>-<b>] [@bdata <a>-<b>] [options] */
```

Addresses are hex. Every range starts and ends on an asm file boundary (add the address to `functions.txt`: `F <addr> 0 FUN_<addr>` for a
function start, `D <addr> 0 data_<addr>` for a data boundary).

| part | what |
|---|---|
| `@unit A-B` | the code: the asm files starting in `[A, B)` give way to `build/obj/c_<name>.obj` |
| `@data A-B` | the constant data (shc's C section: const tables, string literals) as its own piece at that range |
| `@ddata A-B`, `@bdata A-B` | initialised and zeroed variables (D and B sections) as pieces of their own; `c_<name>_ddata.obj`, `c_<name>_bdata.obj` |
| options with no `+` | go to `shc` (`-align16`, `-macsave=1`, `-speed`, ...). One that contradicts a flag of the build replaces it (`-speed` for `-size`, `-fpu=mixed` for `-fpu=single`), `-extra=a=<hex>` values join as bits, and two that contradict each other are refused |
| `@shc <release>` | the `shc` release the unit is compiled with (`@shc 5.1r04`): the compiler under `SDK_PATH` whose own text says it is that release. The build stops and names the releases it found when none is |
| options starting with `+` | go to `fill.py` or `build.sh` (below) |

A unit may sit in a folder of `src/` (`src/<dir>/<file>.c`): its name is then `<dir>/<file>` and its objects `c_<dir>_<file>`. A C file with no
`@unit` header is not a unit (equivalent C, checked by `equiv.py`, kept out of the build). `tools/1-2-baseline/units.py` is the one parser of
the header.

The release and the compiler options are one answer for `build.sh`, `fcmp.py` and `equiv.py`
(`tools/common/compiler_scan.py`): the header's, else those of the range around the unit in `compiler_scan.txt`, else the repo's default
for the file's kind ([the compiler of a file](../common/README.md#the-compiler-of-a-file)).

#### The `+` options (all opt-in)

A unit that asks for none gets the layout every earlier unit has: `.ALIGN` as `0x0009` nops, reserved gaps `0xEE`, the tail `0xEE` to its end
(`tests/fillopts` checks it). `fill.py`'s docstring says what each does.

| option | what the original has that no compiler option produces |
|---|---|
| `+pool32` | each literal pool on a 32-byte boundary, the gap before it the word `0x0900`, the rest to the next file zero bytes |
| `+tail0900` | with `+pool32`, the tail of the unit is `0x0900` words (more code of the same file follows), not zero bytes |
| `+pool00` | the gap a literal pool reserves between its 16-bit and 32-bit entries is zero bytes, not `0xEE` (implied by `+pool32`) |
| `+poolafter=f1,f2` | a literal pool of its own right after these functions |
| `+synth16` | 16-bit constants built with `mov #hi; shll8 [; add #lo]`, and 128 to 255 with `mov #v-256; extu.b`, as a compiler that no available SHC matches does |
| `+asmfunc=f1[:end],f2` | functions whose C does not rebuild the bytes stay the original's instructions inside the unit |
| `+poolkeep=`, `+poolbra=`, `+brafpool=`, `+onepool`, `+hoist` | other places the original link put a pool |
| `+<x>flags` | another set of `shc` flags in place of `tools/1-2-baseline/shc_flags.txt`: `shc_flags.<x>.txt`, kept in the repo (a game that builds different source files with different flags) |

A difference no rewording moves is worth checking against another compiler release before writing it off; when all releases agree, it is the C.

## Equivalence path

Nothing of its own at these steps.

## Matching path

The `@unit` header above: in a project with `MODE: matching` it is what "done" means.

What a matching decomp does in step 2 on top of the above:

- **2.12 The library source.** Ask for it (2.9) and say it is highly recommended: it is the only way to find the library's compiler by
  compiling, and every library function it reproduces is a finished function of the matching decomp.
- **2.13 The library's compiler.** Read the counts of the sweep (2.10). One release reproduces the most: write it as `default sdk`.
  Several tie, or there is no library source: it goes to the pick (2.15).
- **2.14 The game's compiler.** The sweep does not speak for the game's own code. The date and the rules (2.8) leave one release:
  write it as `default game`. They leave several: it goes to the pick (2.15).
- **2.15 The pick.** For each default that several releases are left for: show the user those releases, with what is known of each,
  and ask which to take. Where nothing tells them apart, propose the compiler that came with the game's SDK (the guide's
  `COMPILERS.md`). Write the answer as that `default` line of `compiler_scan.txt`. It is a pick, not a finding: steps 5 and 6 replace
  a default when new evidence appears, such as units that only match under another release.
