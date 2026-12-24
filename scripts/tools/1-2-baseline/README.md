# Steps 1-2: setup and baseline

Steps 1 and 2 turn a disc into a repo: the executable and its base, the SDK's names applied, one assembly file per function and a build that reproduces the original byte for byte.

## Tools

### Scripts

| tool | what it does |
|---|---|
| [checksizes.py](checksizes.py) | Functions whose size in functions.txt looks wrong. |
| [compiler_rules.py](compiler_rules.py) | Where in the game's code a compiler rule decides, and what it says there: a release or an option. The rules are files of the SDK decomp guide. |
| [fill.py](fill.py) | Shc's asm output laid out exactly like the game. |
| [missed_funcs.py](missed_funcs.py) | List code the analysis did not make into functions (`--targets`: only what listed code branches or jumps to). |
| [movecheck.py](movecheck.py) | Does the executable move: the named split linked with pads between groups and run against the original. Pieces that share a pool, a far branch or a conditional tail jump stay together. |
| [sdk_identical.py](sdk_identical.py) | Open functions whose bytes are verbatim in the SDK's own compiled library code. |
| [sdk_masked.py](sdk_masked.py) | Name more SDK functions after the signature tables: compare instructions, not hashes. |
| `compiler_scan.txt` | In the repo: which compiler built a part of the game, as address ranges, and the hints [compiler_rules.py](compiler_rules.py) writes (read by [../common/compiler_scan.py](../common/compiler_scan.py)). |
| [shc_flags.txt](shc_flags.txt) | The shc flags of every C unit (build.sh and tools/common/fcmp.py read them; a unit adds its own in its header). `shc_flags.<x>.txt`: the set a unit's `+<x>flags` picks instead. |
| [split_asm.py](split_asm.py) | Split a Dreamcast executable into one Hitachi asmsh source per function. |
| [units.py](units.py) | The link order with C units in place of the asm files they replace. |
| [overlay_scan.py](overlay_scan.py) | Classify every file of an extracted disc (SH-4 code, ARM code, sound bank, texture, data) and prove whether it holds SH-4 code. |
| [sdk_txt.py](sdk_txt.py) | Mark which code is Sega's SDK (not the game) for the repo's progress report (`sdk.txt`). |
| [seed_funcs.py](seed_funcs.py) | Function starts the analysis never reached, as seeds for `setup/ghidra/SeedFuncs.java`. |
| [apply_bin.py](apply_bin.py) | Write a modified executable's changes into the repo's asm data words. |
| [gdi_read.py](gdi_read.py) | List or extract files from a Dreamcast GDI, across every data track. |
| [dupnames.py](dupnames.py) | Names `functions.txt` gives to more than one function. |
| [symbolize.py](symbolize.py) | The split's assembly with every address as a name: the source of a movable build. |

### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_entries.md](PROMPT_entries.md) | Fix the entries the reports flag (new entry, size, merge), then the user's build checks the byte match. |

### setup/ (the kickoff's own scripts: not copied into decomp repos)

They run from the skill while the repo is being made: the SDK, its signatures and Ghidra, before there is a repo to hold them.

| script | what it does |
|---|---|
| [banners.py](setup/banners.py) | Print the SDK/middleware version banners linked into a Dreamcast executable. |
| [sdk_scan.py](setup/sdk_scan.py) | Which Katana SDK built this game? Match its library banners against SDK releases. |
| [sdk_unpack.sh](setup/sdk_unpack.sh) | Unpack an SDK image (`.iso`, `.zip` or folder), InstallShield archives included (`unshield-image/`). |
| [sdk_from_iso.py](setup/sdk_from_iso.py) | Lay out the Katana SDK 1.55J from its two disc images. |
| [sdk_sigs.sh](setup/sdk_sigs.sh) | Signatures of an SDK's library functions, for `ghidra/ApplySigs.java`. |
| [sdk_headers.py](setup/sdk_headers.py) | Copy an SDK's C headers in a form Ghidra's C parser reads. |
| [map_names.py](setup/map_names.py) | The code symbols of a linked library from its `.map`. |
| [linkbase.py](setup/linkbase.py) | Guess the address a Dreamcast executable was linked at, by counting self-pointers. |
| [iso_extract.py](setup/iso_extract.py) | Copy every file out of a disc image or zip. |
| [is3_extract.py](setup/is3_extract.py) | Extract InstallShield 3 archives. |
| [setup_tools.sh](setup/setup_tools.sh) | Install the tools `DC_LOCAL=1` runs on, for a machine without Docker. |
| [ghidra/](setup/ghidra/) | The Ghidra scripts (headless, in Docker): analysis, signatures, headers, seeds, feature export. |
| [port/](setup/port/) | Names from a later port that kept its symbols (`docs/port-symbols.md`). |
| [unshield-image/](setup/unshield-image/) | The Docker image `sdk_unpack.sh` uses for InstallShield archives. |

## How the steps work

**Step 1, from the disc to what is known about it.** The executable is read out of the disc image
([gdi_read.py](gdi_read.py)), its load address and its SDK release are worked out from its own contents (`setup/linkbase.py`,
`setup/banners.py`, `setup/sdk_scan.py`), and every disc file is classified so code outside the main executable is found
([overlay_scan.py](overlay_scan.py)).

**Step 2, from the executable to a repo that rebuilds it.**

1. **Functions.** Ghidra analyses the executable (`setup/ghidra/`); [missed_funcs.py](missed_funcs.py) and
   [seed_funcs.py](seed_funcs.py) find code the analysis did not reach, [checksizes.py](checksizes.py) and
   [dupnames.py](dupnames.py) check the list it leaves (`functions.txt`).
2. **Names.** The SDK's library code is named by signature, then by comparing instructions with the addresses masked
   ([sdk_masked.py](sdk_masked.py)). [sdk_identical.py](sdk_identical.py) lists the open functions whose bytes are verbatim in
   the SDK's libraries (`sdk-identical.txt`), which progress counts as done. [sdk_txt.py](sdk_txt.py) records which code is the SDK's, so progress counts the
   game's own code apart.
3. **The split.** [split_asm.py](split_asm.py) writes one assembly file per function and the link order; assembling and
   linking them gives back the original, byte for byte. That build (`bash build.sh`, `MATCH`) is the baseline every later
   change is held to.
4. **C in place of assembly.** A C file with a `@unit` header replaces the pieces it covers: [units.py](units.py) puts it in
   the link order and [fill.py](fill.py) lays its compiled code out like the original. The header is described below.

[symbolize.py](symbolize.py) and [movecheck.py](movecheck.py) make and check the movable form of the split, where every
address is a name, for a build whose code changes size (step 8).

### Matching units: the `@unit` header and its options

A matching unit is a file under `src/` whose first line is an `@unit` header. `build.sh` compiles it with the SDK's `shc`, lays the result out
like the original (`tools/1-2-baseline/fill.py`), assembles it and links it in place of the asm files in its range; the build must still
print `MATCH`. In a project with `MODE: matching` (`status.txt`) this is what "done" means. In an `equivalent` project it is the bonus
tier next to the cases (`tools/sim/equiv.py`). The same tools serve both; nothing here changes a unit that does not ask for it.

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
(`tools/common/compiler_scan.py`): the header's, else those of the range around the unit in `compiler_scan.txt`, else the build's own.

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

## Files it reads and writes

- Reads the disc image and the user's SDK folder (`.env`).
- Writes `BASE`, `functions.txt`, `sdk.txt` and `sdk-identical.txt`; and `objects.txt` (the link order) and `asm/` (one piece
  per function), both git-ignored and rebuilt by `setup.sh` from the user's own disc.
