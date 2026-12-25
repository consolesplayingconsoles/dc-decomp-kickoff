<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/graphics/logo-dark.svg">
    <img src="docs/graphics/logo.svg" alt="Kickoff" width="360">
  </picture>
</p>

<h1 align="center">dc-decomp-kickoff</h1>

## Overview

dc-decomp-kickoff is a **full decomp toolset** for Dreamcast games, from your disc and a Katana SDK to a game that plays on real hardware and beyond (mods, translations, native ports...). Its tools name the functions, write the C, prove it against the original on an SH-4 simulator and build the game from it. Documentation and tested prompt files guide your AI agent through each game's own quirks, such as unusual assembly, edge cases and runtime bugs.

**Welcome to 1998!**

What you get, in short (every tool, step by step, is in the [tools tables](docs/README.md#tools-step-by-step)):

* **Byte-identical rebuild**, one assembly file per function
* **Functions named** from SDK signatures and your optional sources
* **SDK code** looked up in what other decomps have done, with [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide)
* **Compilers and options** read from the game's code, with the [rules](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/tree/main/rules) of dc-sdk-decomp-guide
* **Text, model, texture and audio maps**, browsable in [Shuriken Explorer](https://github.com/consolesplayingconsoles/dc-shuriken-explorer)
  * Visualizations of model skeletons and animations
  * Custom per-game plugin support for models, text, textures and audio
  * Side by side C/SH-4 assembly comparison per function
  * Text visualization for translators (translators please reach out with feature requests)
* **Equivalent C** checked on test cases in an SH-4 simulator, or **matching C** that rebuilds the original bytes
* **SH-4 simulator** trained on a real Dreamcast over the coder's cable
  * A more complete training on a NAOMI board (the same SH-4), over a much faster NetDIMM and OpenJVS setup (future versions)
* **Builds the game** and a disc image from the C
* **Runtime repair** with Flycast GDB (with extra debug functions if using the [flycast-debug fork](https://github.com/consolesplayingconsoles/flycast-debug))
* **Runtime repair** over a serial debugger (coder's cable required)
* **Agent plan, rules and tools** in [`AGENTS.md`](template/AGENTS.md)

What the decomp then enables (the [decomp-based projects](#decomp-based-projects)):

* **A. [Native ports](scripts/tools/A-port/README.md)**: a multi-port setup, one folder per target on a shared runtime (early stage, contributors welcome)
* **B. [Game mods](template/examples/sample-mod/README.md)** as layers over the decomp, starting from a sample mod
* **C. [Optimizations](scripts/tools/C-optimizations/README.md)** of the game's own code (early stage, contributors welcome)
* **D. [Language translations](scripts/tools/D-translation/README.md)**, from the text maps (no C needed; early stage, contributors welcome)

C and D come with the setup and the build only: the specialist tools are still to be written. If translating or optimizing games is what you do, your experience is welcome: please [contribute](CONTRIBUTING.md).

The process was worked out on real Dreamcast decomps and is refined with every game that goes through it, so each decomp is easier than the last.

## The decompilation steps

Claude uses the dc-decomp-kickoff skill to start the repo and follows these steps. **Following them can guide you all the way to 100%**, and you are free to fork at any moment and
follow your own strategy. Every step ends by printing the decomp's progress.

![The nine steps, where each one goes back to, and the decomp-based projects](docs/graphics/flow.svg)

  
| #  | Step                                    | You provide                          | What it does                                                                                                                                                                                  |
|----|-----------------------------------------|--------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1  | **Decomp project setup**                | The disc as a `.gdi`, a Katana SDK   | Installs the tools (Docker, Python 3) and checks your game disc and SDK.                                                                                                                      |
| 2  | **Signature-driven baseline**           |                                      | Splits the executable into one assembly file per function, rebuilds it **byte for byte**, names functions by signature.                                                                       |
| 3  | **Asset mapping**                       |                                      | Writes the text, model, texture and audio maps.                                                                                                                                               |
| 4 (optional)  | **Opportunity-driven optional boosts**  | [The materials](#install)            | Uses what you hand over (a later port, a prototype, cheat codes...) to save work in later steps.                                                                                              |
| 5  | **Incremental script-generated decomp** | SDK library sources                  | Matches the SDK's own library source against the original bytes, then checks script-generated C on test cases in a simulator, with directed cases for what they miss. Matching projects do matching C here.           |
| 6  | **Experience-driven agentic decomp**    |                                      | Takes what is left one pocket at a time, writing C and test cases until each function is checked equivalent on test cases in a simulator. The plan is in [`AGENTS.md`](template/AGENTS.md).                         |
| 7  | **Code size reduction**                 |                                      | Shrinks the compiled C to the size of the original game code, so the build from C fits where the original code was; a smaller function replaces the old one only if it still passes the check.                                                      |
| 8  | **Build from C**                        | The disc as a `.gdi`                 | Builds the executable and a disc image from the C (`make disc GDI="your disc.gdi"`). The SDK stays the original bytes by default; building it from C too is possible, and is work on your side.                                                                                                          |
| 9  | **Runtime repairs**                     | Flycast GDB, coder's cable (optional) | Traces each stop to its function and step, fixes it there and builds again, until the game is stable (`status.txt`: boots to menu, playable, stable). Flycast GDB and a serial debugger help. After a tools update, a read-only survey lists the generated functions worth generating again. |

**The SDK's code.** A game carries Sega's libraries beside its own code. The disc build keeps them as the original bytes, so C for them is optional there. For the progress figures a library function is set aside once its bytes are shown to be the SDK's own (from the SDK source or the SDK libraries you bring); one that is not proven counts like game code and needs C to reach 100%. A native port needs C for every SDK function except the hardware drivers. [More](docs/equivalent-pipeline.md#the-sdks-code).

**Note:** dc-decomp-kickoff never downloads games, SDKs or any material that contains IP, and the heavy files are yours to hand over. Claude Code is preferred: Claude chat is less automatic and will ask you to run some commands yourself.

## Decomp-based projects

What a decomp makes possible. They are not steps, so they have letters and no order: A, B and C can start once enough C is proven, D as soon as the maps of step 3 exist.

|   | Decomp-based project     | You provide                | What it is |
|---|--------------------------|----------------------------|------------|
| A | **Native ports**         | Your disc (`.gdi`)         | Native port tooling on top of the checked C, for running the game somewhere else. Crazy Taxi runs as an x86-64 Linux program; the ports are at an early stage and contributions are welcome ([README](scripts/tools/A-port/README.md)). For a port, every SDK function needs C except the hardware drivers. |
| B | **Game mods**            | Your disc (`.gdi`)         | A layer of source changes over the decomp, built by the decomp's own build into a copy of your disc. The decomp itself stays untouched. Every repo starts with one that builds the base game, [`examples/sample-mod/`](template/examples/sample-mod/README.md). |
| C | **Optimizations**        | Your disc (`.gdi`)         | Changes to the game's own code for speed, as a mod. At an early stage; contributions are welcome ([README](scripts/tools/C-optimizations/README.md)). |
| D | **Language translation** | Your disc (`.gdi`)         | The game's text in another language. It needs no C, since the build takes the assembly for whatever has no C yet: the text map and the text dump of step 3 say where the text is, and the game is rebuilt with the changed text and written into a copy of your disc. |

## What it reads

| Map        | Reads today                                                                                                                                                       | Otherwise                                                             |
|------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------|
| Executable | A boot file with the game at a fixed address                                                                                                                      | A game that loads its code from other files stops at step 1, like PSO |
| Text       | ASCII and Shift-JIS strings, with every pointer to them                                                                                                           | Other encodings and compressed text are counted per file              |
| Models     | The NAOMI library's flat format, Ninja models and motions, object trees stored as a memory image, tagged model blocks, PRM and TR4 meshes, ZIP and Quake 3 models | Other formats are not listed                                          |
| Textures   | PowerVR twiddled and VQ, through the executable's own lists, a model file's own lists, or a `textures` rule                                                       | Other formats are listed in `images.tsv`                              |
| Audio      | CRI ADX and AHX streams (loose or in AFS archives), WAV, sample streams, DTPK, SMLT and SMPB banks                                                                | Other formats are not listed                                          |

## Worked examples

Made a decomp with it? [Open an issue](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/issues) to have your project added, or to say it is now
complete.

### Complete

Game name links to the author's repository. A game is listed as complete if:
- 100% of the game's code functions have covered equivalent C, or the game has a full matching build
- It runs stable on Flycast

`Status` shows if it also runs on Dreamcast or has a native port.

| Started | Game | Status | Notes | Evidence |
|---|---|---|---|---|
| 2026-10-05 | [Crazy Taxi](https://github.com/consolesplayingconsoles/crazy-taxi-decomp) | ![Crazy Taxi progress](https://raw.githubusercontent.com/consolesplayingconsoles/crazy-taxi-decomp/main/badges/progress.svg) | Built for modding. Native port supports widescreen. | [Evidence](docs/evidence.md#crazy-taxi) |
| 2026-10-12 | [Virtua Tennis](https://github.com/consolesplayingconsoles/virtua-tennis-decomp) | ![Virtua Tennis progress](https://raw.githubusercontent.com/consolesplayingconsoles/virtua-tennis-decomp/main/badges/progress.svg) |  | [Evidence](docs/evidence.md#virtua-tennis) |
| 2026-10-16 | [Zombie Revenge](https://github.com/consolesplayingconsoles/zombie-revenge-decomp) | ![Zombie Revenge progress](https://raw.githubusercontent.com/consolesplayingconsoles/zombie-revenge-decomp/main/badges/progress.svg) |  | [Evidence](docs/evidence.md#zombie-revenge) |
| 2026-11-12 | [Power Stone](https://github.com/Subarasheese/powerstone-decomp) | ![Power Stone progress](https://raw.githubusercontent.com/Subarasheese/powerstone-decomp/main/badges/progress.svg) |  | [Evidence](docs/evidence.md#power-stone) |
| 2026-11-16 | [Power Stone 2](https://github.com/Subarasheese/powerstone2-decomp) | ![Power Stone 2 progress](https://raw.githubusercontent.com/Subarasheese/powerstone2-decomp/main/badges/progress.svg) |  | [Evidence](docs/evidence.md#power-stone-2) |
| 2026-11-24 | [Jet Set Radio](https://github.com/consolesplayingconsoles/jet-set-radio-decomp) | ![Jet Set Radio progress](https://raw.githubusercontent.com/consolesplayingconsoles/jet-set-radio-decomp/main/badges/progress.svg) |  | [Evidence](docs/evidence.md#jet-set-radio) |
| 2026-12-08 | [Crazy Taxi (NAOMI)](https://github.com/consolesplayingconsoles/crazy-taxi-naomi-decomp) | ![Crazy Taxi NAOMI progress](https://raw.githubusercontent.com/consolesplayingconsoles/crazy-taxi-naomi-decomp/main/badges/progress.svg) | NAOMI. |  |
| 2026-12-13 | [Power Stone 2](https://github.com/FrescoFlacko/power-stone-2) |  | Matching C, by FrescoFlacko. |  |
| 2026-12-20 | [Bangai-O](https://github.com/TimeLincoln/bangaio) | ![Bangai-O progress](https://raw.githubusercontent.com/TimeLincoln/bangaio/main/badges/progress.svg) | By TimeLincoln. Native port for Linux and Windows. |  |
| 2026-12-22 | [Power Stone](https://github.com/FrescoFlacko/power-stone) |  | Matching C, by FrescoFlacko. |  |

### In progress 

| Started | Game | Status | Notes | Evidence |
|---|---|---|---|---|
| 2026-11-16 | [Crazy Taxi 2](https://github.com/MemoryCard8MB/crazy-taxi-2-decomp) | ![Crazy Taxi 2 progress](https://raw.githubusercontent.com/MemoryCard8MB/crazy-taxi-2-decomp/main/badges/progress.svg) | By MemoryCard8MB. |  |
| 2026-12-07 | [Rayman 2: The Great Escape](https://github.com/Subarasheese/ray2dc-decomp) | ![Rayman 2 progress](https://raw.githubusercontent.com/Subarasheese/ray2dc-decomp/main/badges/progress.svg) |  |  |
| 2026-12-12 | [Donald Duck: Goin' Quackers](https://github.com/Subarasheese/donald_dc-decomp) | ![Donald Duck progress](https://raw.githubusercontent.com/Subarasheese/donald_dc-decomp/main/badges/progress.svg) |  |  |
| 2026-12-20 | [Crazy Taxi (NAOMI) for MiSTer](https://gitlab.com/catallo/crazy-taxi-naomi-port) |  | NAOMI, by catallo. Runs natively on the MiSTer. |  |
| 2026-12-22 | [Crazy Taxi and Crazy Taxi 2](https://github.com/SirGiggles2/crazy-taxi-matching) |  | Matching C, by SirGiggles2. |  |
| 2026-12-22 | [SoulCalibur](https://github.com/FrescoFlacko/soulcalibur) |  | Matching C, by FrescoFlacko. |  |

### Experiments

| Started | Game | What it is | Evidence |
|---|---|---|---|
| 2026-10-05 | [Boku Doraemon](https://github.com/consolesplayingconsoles/boku-doraemon-decomp) | A translation POC. | [Evidence](docs/evidence.md#boku-doraemon) |
| 2026-10-07 | Virtua Fighter 3tb | SDK function names for an existing decomp, celsowm's (a merged PR). | [Evidence](docs/evidence.md#virtua-fighter-3tb) |
| 2026-10-07 | Phantasy Star Online Ver. 2 | **Not compatible**. Its code loads from over 600 files at runtime, so the kickoff stops at step 1. | [Evidence](docs/evidence.md#phantasy-star-online-ver-2) |
| 2026-10-13 | [Illbleed](https://github.com/consolesplayingconsoles/illbleed-decomp) | A second translation POC. Translation being done by corrigo. | [Evidence](docs/evidence.md#illbleed) |
| 2026-10-15 | [Sonic Adventure](https://github.com/consolesplayingconsoles/sonic-adventure-decomp) | An experiment in matching decompilation. | [Evidence](docs/evidence.md#sonic-adventure) |

See the [list of games tested in Shuriken Explorer](https://github.com/consolesplayingconsoles/dc-shuriken-explorer/blob/main/GAMES.md) for its worked examples.

## Evidence and method

- [docs/evidence.md](docs/evidence.md): Records what dc-decomp-kickoff did on each game it has run on. If you run your own decomp please share the generated evidence so the tool can grow.

- [docs/equivalent-pipeline.md](docs/equivalent-pipeline.md): Explains how Equivalent C is written and checked at scale. [SKILL.md](SKILL.md) is the procedure Claude follows.

- [docs/matching-c.md](docs/matching-c.md): Explains how matching C is written, one source file at a time.

- [docs/](docs/README.md): The index of the rest: the method, the background, and each step's tools.

- [UPGRADE.md](UPGRADE.md): The procedure for bringing a decomp to a newer version of the skill.

- [scripts/](scripts/), [template/](template/) and [docs/](docs/): hold what it runs and copies into each repo.

## Install

dc-decomp-kickoff is a skill folder: [SKILL.md](SKILL.md) plus the [scripts/](scripts/), [template/](template/) and [docs/](docs/) it runs.
Install the whole folder when possible. Where only [SKILL.md](SKILL.md) can be added, dc-decomp-kickoff fetches the rest itself.

* **Claude Code:** clone it into your skills folder, then run `/dc-decomp-kickoff` to start a decomp of your game:
  ```
  git clone https://github.com/consolesplayingconsoles/dc-decomp-kickoff ~/.claude/skills/dc-decomp-kickoff
  ```
  The work runs on your machine, with your game and SDK images where they already are.

**What you provide:** the game disc as a `.gdi` with its track files (only `.gdi`) and a Katana SDK. dc-decomp-kickoff reads the disc and reports which SDK
release it was built with; that release's library sources, or those of another release, are accepted as well. Python 3 is required
wherever it runs, and Docker on any OS. Without Docker (Linux x86_64 only), [`scripts/tools/1-2-baseline/setup/setup_tools.sh`](scripts/tools/1-2-baseline/setup/setup_tools.sh) installs the tools
dc-decomp-kickoff needs, one step at a time. To debug the running game you need Flycast, or a coder's cable for real hardware.

**Optional, and worth having:** each of these saves work, and the earlier it is used the more it saves (the SDK's own source is the clearest case). dc-decomp-kickoff asks for them
one by one (a path, a link, or "no"), and only uses what you give it: it never fetches games, SDKs or any other material that contains intellectual property.

| # | Material                                               | What it gives you                                                                                                                                                                                                          |
|---|--------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1 | A later port                                           | The big one when it kept its symbol table: it can name a large share of the functions and globals. **Android** (an `.apk`) is particularly effective; **PC** ports rarely carry symbols. iOS and other consoles count too. |
| 2 | A prototype, debug build or dev kit dump               | Pre-release discs sometimes carry the linker's `.ELF` or `.MAP`, or a build log, with every name. Debug text left in early builds names what it prints.                                                                    |
| 3 | Cheat codes for the game                               | A saved code list (CodeBreaker or Xploder format, or a saved gamehacking.org page). Every code is an address with a meaning: named variables. Widescreen codes count too.                                                  |
| 4 | Other regions or revisions                             | The same code, so names and addresses carry across.                                                                                                                                                                        |
| 5 | Existing reverse-engineering notes or a partial decomp | A repo, thread or wiki page: reference names and pitfalls.                                                                                                                                                                 |
| 6 | A decomp of the same game on another console           | Structures, class names and logic; no bytes match.                                                                                                                                                                         |
| 7 | A sibling decomp                                       | Names for library code shared with another game from the same team: exact matches only, from a repo you name.                                                                                                              |

## Legal

- **What is here.** Tools, tests and documentation, the work of this repository's author and its contributors.
- **Credit, never profit.** If you use it, please say where it came from and link to this repository, and don't make money from it or from
  anything built on it.
- **Your own decomps are yours to share**, as long as they hold none of the game's data. Please consider contributing new tools and fixes,
  opening an issue to add your game to the list of worked examples, and adding it to the
  [games tested in Shuriken Explorer](https://github.com/consolesplayingconsoles/dc-shuriken-explorer/blob/main/GAMES.md).
- **No game is here.** No executable, disc image or assets. Please don't post or ask for them.
- **No SDK is here.** The tools need a Katana SDK, which you bring yourself.

The procedure needs a Katana SDK. The repositories
named in dc-decomp-kickoff are identified solely as examples of the type of material required. We have no
affiliation with, and make no representation regarding, those repositories, their contents, or
their licensing. Nothing is retrieved without your confirmation, and you are solely responsible for
determining whether you are entitled to obtain and use any such material.

The games and their trademarks belong to their owners, and this project is not affiliated with or endorsed by them.

## Acknowledgements

- [Contributors](CONTRIBUTORS.md)
- [Credits](CREDITS.md)

## About the author

📸 **Instagram:** [@consolesplayingconsoles](https://www.instagram.com/consolesplayingconsoles/)

🔗 **Everything else:** [beacons.ai/consolesplayingconsoles](https://beacons.ai/consolesplayingconsoles)

☕ **buymeacoffee:** [@consolesplayingconsoles](https://buymeacoffee.com/consolesplayingconsoles)
