# @TITLE@ decomp

![decomp progress](badges/progress.svg?p=0.0)

**Explore this decomp project with [Shuriken Explorer](https://consolesplayingconsoles.github.io/dc-shuriken-explorer/) and see the game's models, skeletons, animations, textures, images, sounds, text and side-by-side C and assembly code directly in your browser.**

<!-- MODE: equivalent (keep this block when status.txt says MODE: equivalent or has no MODE line; delete it and its markers otherwise) -->
A decompilation of the Dreamcast **@TITLE@**, in progress.

It rebuilds the game's executable byte for byte. A function is **done** when its C behaves like the original's code: [`tools/sim/equiv.py`](tools/sim/equiv.py) runs both on test cases and compares
every register and memory write the original makes. The C is not the original's bytes. The game is built from it with the
movable build (`make c`), which compiles the C, lays it out where the original code was, and keeps the original's data and
library code at their addresses. How strong each function's proof is depends on how much of its code the cases run;
[`docs/equivalent.md`](docs/equivalent.md) lists that per function.

_**This is not a traditional, human-idiomatic decompilation.** It is structured and documented for AI consumption,
and its tooling is built for the automation and scale of that paradigm.
If needed, a human-idiomatic rewrite can start from it, as a fork or a new project.
This project constitutes a solid stepping stone for such a target: it contains equivalent C, the asset maps,
the Shuriken Explorer code and asset views, the build pipeline and the author's notes in [docs/engine.md](docs/engine.md)._
<!-- /MODE: equivalent -->

<!-- MODE: matching (keep this block when status.txt says MODE: matching; delete it and its markers otherwise) -->
A matching decompilation of the Dreamcast **@TITLE@**, in progress.

It rebuilds the game's executable byte for byte. A function is **done** only when its C compiles back to the original's exact bytes. Each C unit is compiled with the
original compiler, linked in place, and the whole executable must still end in `MATCH` (`make`, which runs [`build.sh`](build.sh)).
Nothing is checked by behaviour alone: a function whose C behaves the same but differs by one instruction is not done,
and the build keeps the original assembly for it.

This project contains matching C, the asset maps, the Shuriken Explorer code and asset views, the build pipeline and the
author's notes in [docs/engine.md](docs/engine.md).
<!-- /MODE: matching -->

**This repository contains no game code or data.** You supply your own disc; [`setup.sh`](setup.sh) generates
everything game-derived on your machine, and `.gitignore` keeps it out of git.

## Progress

<!-- progress -->
@PROGRESS@
<!-- /progress -->

Updated on every commit by [`tools/hooks/pre-commit`](tools/hooks/pre-commit) (enable once per clone:
`git config core.hooksPath tools/hooks`).

## The steps

This decomp follows the steps of the dc-decomp-kickoff skill: six from the disc to checked C for every function, then three to build, run and stabilise the game from that C. [`AGENTS.md`](AGENTS.md) has the detail.

| #             | Step                                    | You provide                           | What it does                                                                                                                                                                                                                                                                                 |
|---------------|-----------------------------------------|---------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1             | **Decomp project setup**                | The disc as a `.gdi`, a Katana SDK    | Installs the tools (Docker, Python 3) and checks your game disc and SDK.                                                                                                                                                                                                                     |
| 2             | **Signature-driven baseline**           |                                       | Splits the executable into one assembly file per function, rebuilds it **byte for byte**, names functions by signature.                                                                                                                                                                      |
| 3             | **Asset mapping**                       |                                       | Writes the text, model, texture and audio maps.                                                                                                                                                                                                                                              |
| 4 (optional)  | **Opportunity-driven optional boosts**  | The materials                         | Uses what you hand over (a later port, a prototype, cheat codes...) to save work in later steps.                                                                                                                                                                                             |
| 5             | **Incremental script-generated decomp** | SDK library sources                   | Matches the SDK's own library source against the original bytes, then checks script-generated C on test cases in a simulator, with directed cases for what they miss. Matching projects do matching C here.                                                                                  |
| 6             | **Experience-driven agentic decomp**    |                                       | Takes what is left one pocket at a time, writing C and test cases until each function is checked equivalent on test cases in a simulator. The plan is in [`AGENTS.md`](AGENTS.md).                                                                                                           |
| 7             | **Code size reduction**                 |                                       | Shrinks the compiled C to the size of the original game code; a smaller function replaces the old one only if it still passes the check.                                                                                                                                                     |
| 8             | **Build from C**                        | The disc as a `.gdi`                  | Builds the executable and a disc image from the C (`make disc GDI="your disc.gdi"`). The SDK stays the original bytes by default; building it from C too is possible, and is work on your side.                                                                                              |
| 9             | **Runtime repairs**                     | Flycast GDB, coder's cable (optional) | Traces each stop to its function and step, fixes it there and builds again, until the game is stable (`status.txt`: boots to menu, playable, stable). Flycast GDB and a serial debugger help. After a tools update, a read-only survey lists the generated functions worth generating again. |

## Decomp-based projects

What this decomp makes possible. None of them is a step: A, B and C can start once enough C is proven, D as soon as the maps of step 3 exist.

|   | Decomp-based project     | What it is |
|---|--------------------------|------------|
| A | **Native port**          | Native port tooling on top of the checked C, for running the game outside the console as an x86-64 Linux program (experimental). For a port, every SDK function needs C except the hardware drivers. |
| B | **Game mods**            | A layer of source changes over the decomp, built by the decomp's own build into a copy of your disc. The decomp itself stays untouched. [`examples/sample-mod/`](examples/sample-mod/README.md) is the starting point. |
| C | **Optimizations**        | Changes to the game's own code for speed, as a mod. |
| D | **Language translation** | The game's text in another language. It needs no C, since the build takes the assembly for whatever has no C yet: the text map and the text dump of step 3 say where the text is. Text in the executable is changed in `asm/` and rebuilt with [build.sh](build.sh); changed disc files go under `disc/`; [disc.sh](disc.sh) writes both into a copy of your disc. |

## Tools

The necessary toolset for this decomp is [dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff)'s, at the version in [`KICKOFF`](KICKOFF). Get it once:

```
git clone --branch "$(cat KICKOFF)" --depth 1 https://github.com/consolesplayingconsoles/dc-decomp-kickoff
cp -R dc-decomp-kickoff/scripts/tools tools
```

## Build

You need: your own copy of the disc as a `.gdi` with its track files, Python 3, Docker, and a Katana SDK (its Hitachi
assembler and linker do the build; any folder layout works).

```
make setup GDI="path/to/your disc.gdi"
echo 'SDK_PATH="/path/to/katana-sdk"' > .env      # once: where your SDK is (not committed)
make
make c                                            # the executable built from the C (build/cbuild/game.bin)
make disc GDI="path/to/your disc.gdi"             # the game built the way status.txt's MODE says, in a copy of your disc (build/disc-cbuild/)
```

`make` (which runs [`build.sh`](build.sh)) should end with `MATCH`. The other targets are listed at the top of the `Makefile`.

It builds its own small tools image the first time (Docker must be running). The first build assembles every file
(a few minutes); after that only changed files. (Running the scripts with `bash` means file permissions never matter;
[`./build.sh`](build.sh) works too once [`setup.sh`](setup.sh) has run.) Docker is required; on Linux x86_64 without
Docker, `DC_LOCAL=1` runs the tools through `wibo` instead.

## Supported version

| | |
|---|---|
| Release | @RELEASE@ |
| `@BOOT@` | @SIZE@ bytes, SHA-1 `@SHA1@` |
| Linked at | `0x@BASE@` |
| SDK era | @SDK@ |

Other releases are different builds: [`setup.sh`](setup.sh) refuses them rather than produce a broken split.

## What is here

**Instructions for agents and people working on the decomp**

| path           | what                                                                                                                                               |
|----------------|----------------------------------------------------------------------------------------------------------------------------------------------------|
| [AGENTS.md](AGENTS.md)    | The steps this decomp follows, and the per-function loop: Equivalent first, Matching as the bonus. The tools to try at step 6 are listed there |
| [CLAUDE.md](CLAUDE.md) | Points Claude Code at `AGENTS.md` |
| [KICKOFF](KICKOFF)      | The version of dc-decomp-kickoff this repo follows                                                                                                 |
| [.recomp.json](.recomp.json) | The project's metadata (game, version, status, approach) in the recomp.fyi format                                                                  |

**Documentation**

| path                             | what                                                                                                                                                   |
|----------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|
| [README.md](README.md)                      | This file                                                                                                                                              |
| [docs/engine.md](docs/engine.md) | The author's notes: the particularities of this game's code and data, and what was learned                                                             |
| [docs/equivalent.md](docs/equivalent.md)             | The evidence for each Equivalent function (written by [tools/sim/equiv.py](tools/sim/equiv.py))                                                                                |
| text-map/                      | (generated) The executable's strings, how much text each disc file holds, and every image file (`images.tsv`): counts and lists to read, not a verdict |

**The functions and their names**

| path                       | what                                                                                                                                    |
|----------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| [functions.txt](functions.txt)            | Every function: address, size, name (`FUN_<addr>` = not named yet). The source of truth for boundaries; [asm/](asm/) is generated from it     |
| [globals.txt](globals.txt)              | Named globals: address and the original name                                                                                            |
| [symbols.txt](symbols.txt)              | Addresses the C units use that no file defines yet (RAM, data inside asm)                                                               |
| [sdk.txt](sdk.txt)                  | The bundled Sega SDK's code (for [tools/progress.py](tools/progress.py))                                                                                   |
| [models.txt](models.txt), [model-map/](model-map/) | What is known about the game's 3D models: tables whose layout is understood (read by [tools/3-assets/model_map.py](tools/3-assets/model_map.py)), and the map built from them |
| [BASE](BASE)                     | Link address                                                                                                                            |

**The C**

| path | what |
|---|---|
| [src/](src/) | C: Equivalent files (checked by [tools/sim/equiv.py](tools/sim/equiv.py), not built; the `gen_*.c` files were written by [tools/5-generated/gen_equiv](tools/5-generated/gen_equiv)) and matching C units (built, see below) |
| [partial/](partial/) | C that was written but did not pass the check: drafts, counted apart from done |
| [sdk-verified.txt](sdk-verified.txt) | Library functions whose bytes the SDK source you supplied reproduces (written by [tools/5-generated/sdk_source.py](tools/5-generated/sdk_source.py)) |
| [sdk-headers/](sdk-headers/), [sdk-patches.txt](sdk-patches.txt) | The SDK headers and the changes to the supplied sources that [tools/5-generated/sdk_source.py](tools/5-generated/sdk_source.py) needs |

**The proof**

| path | what |
|---|---|
| [tests/<file>/<function>.json](tests/) | The test cases of each function |
| [tests/equivalent.txt](tests/equivalent.txt) | The functions found Equivalent |
| [badges/](badges) | The progress badge, written by [tools/progress.py](tools/progress.py): `progress.svg`. It also shows the statuses of [status.txt](status.txt) that have three marks (BUILDS FROM C, BOOTS TO MENU, PLAYABLE, STABLE) as a grid, Flycast, Dreamcast and Native (a column once its BUILDS FROM C is ticked), ticked, crossed, or a question mark where not tested yet (`[?]`); each needs the ones above it in its column |

**Scripts and tools**

| path | what |
|---|---|
| [setup.sh](setup.sh) | Extract and verify your executable, generate [asm/](asm/), [text-map/](text-map/) and [model-map/](model-map/) |
| [Makefile](Makefile) | The build commands: `make setup`, `make`, `make c`, `make disc`, `make progress` |
| [build.sh](build.sh) | Assemble, link, convert, compare with your original |
| [disc.sh](disc.sh) | Build a playable disc image of your version (files you put under `disc/`) |
| [textures.sh](textures.sh) | Optional: every standard texture on one page, to look through |
| [tools/](tools/README.md) | Every tool, step by step; each folder's README says how its step works |
| [tools/1-2-baseline/](tools/1-2-baseline/README.md) | Steps 1-2: splitting the executable, the C-unit layout, SDK naming |
| [tools/3-assets/](tools/3-assets/README.md) | Step 3: text map, model map, textures |
| [tools/4-boosts/](tools/4-boosts/README.md) | Step 4: names and C from a sibling decomp, checks against the running game |
| [tools/5-generated/](tools/5-generated/README.md) | Step 5: the generator (`gen_equiv/`), SDK source, what is left and why |
| [tools/6-agentic/](tools/6-agentic/README.md) | Step 6: cases written by hand, literal pools, code addresses |
| [tools/7-reduction/](tools/7-reduction/README.md) | Step 7: smaller C that still passes the check |
| [tools/8-build/](tools/8-build/README.md) | Step 8: the build from C and the disc image |
| [tools/9-runtime/](tools/9-runtime/README.md) | Step 9: tracing where the built game stops, on an emulator and on the console |
| [tools/A-port/](tools/A-port/README.md) | Decomp-based project A: the native port's build and its checks |
| [examples/](examples/sample-mod/README.md) | Decomp-based projects B and C: mods of this game, each a layer over the decomp; `sample-mod` builds the base game |
| [tools/sim/](tools/sim/README.md) | The SH-4 simulator, the Equivalent check (`equiv.py`) and the disassembler |
| [tools/common/](tools/common/README.md) | Tools many steps share: comparing a file function by function, renaming, the layout |
| [tools/overlay/](tools/overlay/README.md) | Code overlays: the disc's other code files, built and checked like the main executable |

**Local only (git-ignored)**

| path | what | written by |
|---|---|---|
| 1ST_READ.BIN, asm/, objects.txt | Your executable and the assembly generated from it | [setup.sh](setup.sh) (with [`tools/1-2-baseline/gdi_read.py`](tools/1-2-baseline/gdi_read.py) and [`tools/1-2-baseline/split_asm.py`](tools/1-2-baseline/split_asm.py)) |
| sdk-source/ | The C of the library functions, from the SDK source you supplied | [`tools/5-generated/sdk_source.py`](tools/5-generated/sdk_source.py) |
| build/ | Build output, the generator's log ([build/gen_run.log](build/gen_run.log)) and its report of why functions failed ([build/gen_failed.txt](build/gen_failed.txt)) | `make` (build/obj/, build/out.bin), `make c` (build/cbuild/), [`tools/5-generated/gen_equiv`](tools/5-generated/gen_equiv) (its log and report) |
| state/ | Working state: notes, failed cases, the remaining-functions report ([state/remaining.md](state/remaining.md)) and its cache | [`tools/5-generated/gen_equiv`](tools/5-generated/gen_equiv) (failed cases), [`tools/5-generated/remaining.py`](tools/5-generated/remaining.py) (the report), [`tools/common/ledger.py`](tools/common/ledger.py) (notes) |

## Model map

[`setup.sh`](setup.sh) also builds [`model-map/game.dcgs`](model-map/game.dcgs) (with [`tools/3-assets/model_map.py`](tools/3-assets/model_map.py)): every model it recognises in the disc files, the
table in the executable that holds it, the texture lists, every sound it recognises (CRI ADX and AHX streams, and the sound
banks), and, where a skeleton is known, characters assembled from their parts. It is plain tab-separated text in sections (`[models]`, `[assemblies]`, `[rigs]`, `[bones]`, `[audio]`, `[textures]`) and it is
**committed**: it holds addresses, offsets, sizes and names only, no game bytes or text (the text map is the one
that stays local). Regenerate it with `python3 tools/3-assets/model_map.py 1ST_READ.BIN "$(cat BASE)" functions.txt "<your disc>.gdi" model-map`.

- **No setup needed to start.** With no rules the map still lists every model it recognises, grouped by the table that holds it.
- **[`models.txt`](models.txt) is what is known about the game's models**, one rule per line: `chars` and `structs` (tables whose
  layout is understood), `rig` / `bone` / `assemble` (a skeleton posed from a motion record), `nodes` / `nodelayout` (linked node structs in
  the executable, each character placed in its bind pose), `textures` (pairs a
  model file with a texture file of another name; matching names are found by themselves), `note`, and the two a
  person adds by naming things: `name <file> <offset> <text>` (one model), `sound <file> <entry> <text>` (one sound), `image <file> <offset> <text>` (one picture) and `table <address> <group> <label>`
  (a whole table). The syntax is in the header of [`tools/3-assets/model_map.py`](tools/3-assets/model_map.py).
- **Naming convention.** A row shows the name first and the id beside it, and only the id when there is no name.
  Names are tidied the same way everywhere: words separated by single spaces (underscores and camelCase become
  spaces), each word starting with a capital, no parentheses. Ids (hex offsets, table addresses, the game's own
  identifiers) are never changed.
- **Naming things.** Edit [`models.txt`](models.txt) and rerun the tool, or use a model viewer that opens this folder and writes
  the `name` and `table` lines for you, into two sorted blocks at the end of the file, so a naming session is a small
  `git diff`. Commit the diff.

## Equivalent C and shared library code

How strong an Equivalent function is depends on its test cases, so [`tools/sim/equiv.py`](tools/sim/equiv.py) reports how many of the original's instructions they
run. The original's code is kept as one assembly file per function, the baseline the build keeps checking. C written by [`tools/5-generated/gen_equiv`](tools/5-generated/gen_equiv) is
script-generated: it is checked on generated cases, which are then widened (`gen_equiv --direct` and `--retest`, and cases by hand for the branches
nobody ran). A function that passes is done, and the total test coverage on the badge says how strong the evidence is. [`AGENTS.md`](AGENTS.md) lists the steps this decomp follows.

`src/<file>.c` with no `@unit` header is C checked for behaviour only: `python3 tools/sim/equiv.py src/<file>.c`
runs each function in an SH-4 interpreter twice per test case, the original bytes and your compiled C,
and they must agree on calls, memory writes, hardware accesses and the result ([`tools/sim/README.md`](tools/sim/README.md) has the full list). Passing functions are listed in
[`tests/equivalent.txt`](tests/equivalent.txt) and counted as done. The loop, and how to write many of them quickly, is in
[`AGENTS.md`](AGENTS.md); the method behind it is the kickoff skill's [Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md).

## Matching C units (the build tier)

A file `src/<name>.c` whose first line is `/* @unit <start>-<end> [shc options] */` replaces every
asm file in that address range. [`build.sh`](build.sh) compiles it with the SDK's `shc` to assembly, lays it
out exactly like the original ([`tools/1-2-baseline/fill.py`](tools/1-2-baseline/fill.py): alignment as nops, reserved gaps as `0xEE`, padded
to `<end>`), assembles it and links it in place; the result still has to `MATCH`. A unit with
constant data (initialised local arrays, const tables, string literals) also names where the
original link put that data: `/* @unit <start>-<end> @data <dstart>-<dend> [shc options] */`. The
data becomes its own piece at that range, in source order; both ranges must start and end on asm
file boundaries (add them to [`functions.txt`](functions.txt): `F <addr> 0 FUN_<addr>` for a function start,
`D <addr> 0 data_<addr>` for a data boundary, which is not counted as a function). A unit is one
original source file: all its functions share literal pools, so it goes in only when all of it
matches. A unit can sit in a folder of [`src/`](src/) (`src/<dir>/<file>.c`) and name pieces of its own (`@ddata`, `@bdata`); options starting with `+` in the header
(`+pool32`, `+synth16`, `+r04`, ...) are opt-in layouts and compilers for the files that need them; a unit that asks for none gets the default layout.
[`tools/common/fcmp.py`](tools/common/fcmp.py) and [`tools/7-reduction/permute.py`](tools/7-reduction/permute.py) compare and rewrite a unit function by function. A game with code overlays builds them with
`bash build_overlays.sh`. The options and overlays are described in [`tools/1-2-baseline/README.md`](tools/1-2-baseline/README.md) and [`tools/overlay/README.md`](tools/overlay/README.md).
`python3 tools/progress.py` reports the state,
each function in one bucket: done (equivalent C; matching C and SDK source part of it), named only (a name is
not done work), unnamed; plus documented functions and named globals. [`docs/equivalent.md`](docs/equivalent.md) holds
the evidence for each equivalent function.

## Names

Names come from signature matching against the Katana SDK's own libraries (only unique matches are applied);
small wrappers inherit the name of the function they call.

## How this was started

This repo was autogenerated using
[dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff) @SKILL_VERSION@. It follows the steps above; [`AGENTS.md`](AGENTS.md) says how.

## Legal

This is a fan exercise: taking @TITLE@ apart, function by function, to understand how a game we love works. It is
written down as readable equivalent C and notes for anyone who wants to look inside too.

- **No game data here.** This repository holds no executable, disc image, models, textures, sounds or text from the
  game. `setup.sh` reads what the build needs from your own disc, and that stays on your machine. Without a copy of the
  game, nothing here builds or runs.
- **Your own copy.** Use a backup of a disc you own. A mod made with what you learn is applied by each player to their
  own copy, within the game's licence and the law where you live.
- **Share your work, not the game.** Patches and code that hold none of the game's data are yours to share. Disc images,
  game files and builds that contain them are not, so please don't post or ask for them here. Such requests will be
  closed.
- **Not the original source.** The C was reverse engineered from the executable. It is not the developer's source code
  and contains none of it.
- **The SDK is not here either.** The build needs a Katana SDK, which you bring yourself. Repositories that hold such
  material (for example `Kochise/dreamcast-docs`) are named solely as examples of the type of material required. This
  project has no affiliation with, and makes no representation regarding, those repositories, their contents, or their
  licensing. You are solely responsible for determining whether you are entitled to obtain and use any such material.

All credit for the game goes to the team that made it. @TITLE@ and its publisher's trademarks belong to their owners,
and this project is not affiliated with or endorsed by them. Studying their work this closely only deepens the
admiration for it.
