<!--
The README of a COMPLETE decomp. AGENTS.md ("When the decomp is complete") says when and how to swap it in for README.md:
fill the fields (the words between two @) the same way as README.md, keep one MODE block, and delete every section marked "delete if" that does not apply.
Delete this comment too.
-->
# @TITLE@ decomp

![decomp progress](badges/progress.svg?p=0.0)

**A complete [dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff)-based decompilation of the Dreamcast @TITLE@**. It builds and plays<!-- say where it was checked: emulators, a Dreamcast, an optical drive emulator -->. No issues are known, please report any.

**This repository contains no game code or data.** You supply your own disc; [`setup.sh`](setup.sh) generates everything game-derived on
your machine, and `.gitignore` keeps it out of git.

_**This is not a traditional, human-idiomatic decompilation.** It is structured and documented for AI consumption. It is a solid
starting point for a human-idiomatic rewrite, as a fork or a new project: equivalent C, the asset maps, the Shuriken Explorer views, the
build and the notes in [docs/engine.md](docs/engine.md)._

<!-- optional: delete this whole section if the decomp has no mods; with mods, write the examples/README.md it links -->
## Examples

Mods built on top of this decomp, running on a real Dreamcast: <!-- one line per mod -->.
Pictures, how to build them and their licences are in the [examples README](examples/README.md).

## Build and run

<!-- delete this line if there is no port -->
This builds the game for the Dreamcast; the native Linux port is under [Ports](#ports).

You need: your own copy of the disc as a `.gdi` with its track files, Python 3 and Docker. **No Katana SDK is needed:** the build uses
Hitachi's compiler, assembler and linker, which a script fetches (step 1). Your own SDK works too.
Docker must be running: the first build makes a small tools image and assembles every file (a few minutes). On Linux
x86_64 without Docker, `DC_LOCAL=1` runs the tools through `wibo` instead.

1. Get the compilers (once). The script checks each download and writes `SDK_PATH` into `.env`:

   ```
   python3 get_compilers.py ../compilers .
   ```

   To use your own Katana SDK instead, run `cp .env.sample .env` and set `SDK_PATH` in it.

2. Get the tools (once):

   ```
   git clone https://github.com/consolesplayingconsoles/dc-decomp-kickoff ../dc-decomp-kickoff
   v=$(cat KICKOFF); git -C ../dc-decomp-kickoff checkout "${v##*+}"   # a tag, or the commit after the + of a dev version
   ```

   ```
   mkdir -p tools && cp -R ../dc-decomp-kickoff/scripts/tools/. tools/
   ```

3. Read your disc and split the executable (once):

   ```
   make setup GDI="path/to/your disc.gdi"
   ```

4. Check the split rebuilds the original byte for byte (ends with `MATCH`):

   ```
   make
   ```

5. Build the game from the C into a copy of your disc:

   ```
   make disc GDI="path/to/your disc.gdi"
   ```

6. Play `build/disc-cbuild/<name of the disc image>.gdi` in a Dreamcast emulator, or on the console from an optical drive emulator (ODE), such as a GDEMU, from its SD card.

## Tools

They come from [dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff), at the version in [`KICKOFF`](KICKOFF): step 2 of
[Build and run](#build-and-run) fetches them. Only the ones that apply are listed; the kickoff's skill describes the rest.

| To | Use |
|---|---|
| Build the game from the C | `make c`, `make disc` (`tools/8-build/`) |
| Check a change to the C | `python3 tools/sim/equiv.py src/<file>.c` |
| Trace a crash on the running game | `tools/9-runtime/` |
<!-- delete this row if there is no port -->
| Build the native port | `tools/A-port/` |
| Name a function | `python3 tools/common/rename.py` |
| Name a model, sound or picture | [`models.txt`](models.txt), then `tools/3-assets/model_map.py` |
| Read the progress | `make progress` |

<!-- optional: delete this whole section if there is no port -->
## Ports

The game also runs natively on x86-64 Linux, and ports to other platforms are welcome: macOS, Windows, Android, the web or another
console.

<!-- this repo's own port (port/), and ports by others that credit this decomp; delete the sentence above if the repo has no port of its own -->
| Port | Platform | By |
|---|---|---|

## How it's built

<!-- MODE: equivalent (keep this block when status.txt says MODE: equivalent or has no MODE line; delete it and its markers otherwise) -->
The executable rebuilds byte for byte, one assembly file per function. Each function then has C that behaves like the original's code:
[`tools/sim/equiv.py`](tools/sim/equiv.py) runs both on test cases and compares every register and memory write the original makes.
[`docs/equivalent.md`](docs/equivalent.md) lists the evidence per function. The game is built from that C (`make c`), laid out where the
original code was, keeping the original's data and library code at their addresses. Names come from signature matching against the SDK's
libraries and from reading the code.
<!-- /MODE: equivalent -->

<!-- MODE: matching (keep this block when status.txt says MODE: matching; delete it and its markers otherwise) -->
The game is built from the C, and the build is the original's bytes: each original source file is a C unit that compiles to the
original's object code. Names come from signature matching against the SDK's libraries and from reading the code.
<!-- /MODE: matching -->

It was made with [dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff) @SKILL_VERSION@, whose skill describes the steps and how
the C is checked. [`AGENTS.md`](AGENTS.md) has this repo's own rules.

## Supported version

| Item | This decomp |
|---|---|
| Release | @RELEASE@ |
| `@BOOT@` | @SIZE@ bytes, SHA-1 `@SHA1@` |
| Linked at | `0x@BASE@` |
| SDK era | @SDK@ |

Other releases are different builds: [`setup.sh`](setup.sh) refuses them rather than produce a broken split.

## Progress

<!-- progress -->
@PROGRESS@
<!-- /progress -->

Updated on every commit by [`tools/hooks/pre-commit`](tools/hooks/pre-commit) (enable once per clone:
`git config core.hooksPath tools/hooks`).

## What is here

| path | what |
|---|---|
| [AGENTS.md](AGENTS.md), [KICKOFF](KICKOFF) | This repo's rules for working on the C, and the version of dc-decomp-kickoff it follows |
| [functions.txt](functions.txt), [symbols.txt](symbols.txt), [sdk.txt](sdk.txt), [BASE](BASE) | Every function (`FUN_<addr>` = not named yet), the addresses the C uses that no file defines, which code is library, and the link address |
| [src/](src/), [sdk/](sdk/) | The game's C, and the library functions' C |
| [tests/](tests/), [docs/equivalent.md](docs/equivalent.md) | Each function's test cases, and the evidence for each |
| [docs/engine.md](docs/engine.md) | The author's notes: the particularities of this game's code and data |
| [models.txt](models.txt), [model-map/](model-map/) | What is known about the game's models, and the map made from it |
| [setup.sh](setup.sh), [get_compilers.py](get_compilers.py), [Makefile](Makefile), [build.sh](build.sh), [disc.sh](disc.sh) | The setup, the compiler fetch and the build |
| [badges/](badges), [status.txt](status.txt), [.recomp.json](.recomp.json) | The progress and status badges, the statuses and the project's metadata |

What the build writes locally (`tools/`, `asm/`, `build/`, `state/`, your executable) is git-ignored: [Build and run](#build-and-run) makes it.

## Model map

[`model-map/game.dcgs`](model-map/game.dcgs) lists every model, sound and picture the tools recognise in the disc, by name and address. [`models.txt`](models.txt) holds what is known about the game's models. How the map is made is in the kickoff's [3-assets tools](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/scripts/tools/3-assets/README.md).

## Legal

A fan project: @TITLE@ taken apart, function by function, to understand how a much loved game works.

<!-- the owner's own terms for reuse (these three bullets): keep, change or delete -->
- **What was made here.** The tools, the test cases that check the C, and the documentation are the work of this repository's author.
- **Credit, never profit.** If you use this decomp, please say where it came from and link to this repository and to [dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff), whose tools it was made with, and don't make money from
  it or from anything built on it.
- **Your own decomps are yours to share.** Made one of another game with
  [dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff)? Share it, as long as it holds none of the game's data.
- **The game is not here.** No executable, disc image or assets: the build reads them from your own disc. Please don't post or ask for them.
- **Not the original source.** The C was reverse engineered from the executable and contains none of the developer's code.
- **No SDK is in this repository.** The build fetches the compilers, or uses your own Katana SDK.

All credit for the game goes to the team that made it. @TITLE@ and its publisher's trademarks belong to their owners, and this project
is not affiliated with or endorsed by them.

## Related projects

| Project | What it is |
|---|---|
| 🔍 **[Shuriken Explorer](https://consolesplayingconsoles.github.io/dc-shuriken-explorer/)** | See the game's models, animations, textures, sounds, text and code in your browser |
| 📚 **[SDK decomp guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide)** | An index of work on the SDK code Dreamcast games link, with a guide |
| 🎮 **[dc-decomp-kickoff](https://github.com/consolesplayingconsoles/dc-decomp-kickoff)** | The toolset and skill this decomp was made with; its worked examples list the other games decompiled with it |
