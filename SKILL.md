---
name: dc-decomp-kickoff
description: "Kick off and run the decompilation of a Sega Dreamcast (Katana) game (a byte-identical build; functions done when their C is equivalent to the original or matches its bytes). Use when someone has a Dreamcast disc and wants a decomp project: names applied from SDK signatures, the executable split into one assembly file per function, a build that reproduces the original byte for byte, asset maps, and the C proven function by function, then built into the game, in nine steps."
---

# Kicking off a Dreamcast decomp

The goal is a decomp that goes from the disc to proven C for every function, and then to the game built from that C, in nine steps: it rebuilds the original executable
byte for byte, every function is its own file, the names come from the SDK, and the C is proven function by function.
A function is done when its C is **Equivalent** (`tools/sim/equiv.py` runs both
in an SH-4 interpreter on test cases and compares calls, writes and result) or **Matching** (its C rebuilds the original
bytes, one source file at a time). The repo's `MODE` in `status.txt` says which. The repo's build keeps matching the original either way.

## The steps (hard rules)

Every run follows these nine steps, in this order, under these exact titles: six to proven C for every function, then three to build,
run and stabilise the game from it. They are the milestones of the run, and the README table lists the same nine. What a decomp makes possible after them (the native port, mods, translations, optimizations) is not a step: [Decomp-based projects](#decomp-based-projects). The user can stop after any step or fork into their own strategy.

**The steps are linear**: one after the other, none skipped, reordered or merged. The only steps left out are an optional one (step 4) and the ones the repo's mode does not have (`matching` mode: steps 1 to 4, then one step, Matching C). A step can go back to an earlier one, as the diagram shows ([`docs/graphics/flow.svg`](docs/graphics/flow.svg), "Back to an earlier step").

| # | Title                               | What it covers                                                                                          | Where                                                 |
|---|-------------------------------------|---------------------------------------------------------------------------------------------------------|-------------------------------------------------------|
| 1 | Decomp project setup                | the tools, the disc, the executable and its base, which SDK, where the repo goes                        | [Step 1](#step-1-decomp-project-setup)                |
| 2 | Signature-driven baseline           | Ghidra, SDK names and types, the split, the repo and a byte-matching build, the compilers, the SDK's library source, the game build | [Step 2](#step-2-signature-driven-baseline)           |
| 3 | Asset mapping                       | text, model, texture and audio maps                                                                     | [Step 3](#step-3-asset-mapping)                       |
| 4 (optional) | Opportunity-driven optional boosts  | cheat codes, other regions, notes, a later port, a prototype, a sibling decomp                          | [Step 4](#step-4-opportunity-driven-optional-boosts)  |
| 5 | Incremental script-generated decomp | generated C, the polish pass                                                                            | [Step 5](#step-5-incremental-script-generated-decomp) |
| 6 | Experience-driven agentic decomp    | the hand-over, the repo's `AGENTS.md`, the loop                                                         | [Step 6](#step-6-experience-driven-agentic-decomp)    |
| 7 | Code size reduction                 | the proven C made small enough to fit where the original code was, still proven                         | [Step 7](#step-7-code-size-reduction)                 |
| 8 | Build from C                        | the executable built from the C, the image checks, a disc to play                                       | [Step 8](#step-8-build-from-c)                        |
| 9 | Runtime repairs                     | the disc run on the console or an emulator, each stop traced to its function and its step, `status.txt`; after a tools update, the survey of generated C worth writing again | [Step 9](#step-9-runtime-repairs)                     |

How a step is run:
1. **List the steps to the user, with their titles, before anything starts.**
2. **Delimit every step.** Print `=== Step N of 9: <title> ===` and one line on what it will do before it, and
   `=== Step N of 9 done: <title> ===` after it.
3. **Report results at the end of every step**, with the numbers from `python3 tools/progress.py` (Equivalent C with generated and
   hand-written C apart, matching C, named, and the instruction coverage `equiv.py` reports). A step with nothing to count says so.
4. **The user decides** at each boundary whether to go on. Interrupting is their risk; you repair nothing and keep no rollback state.
5. **Never look into the user's other code** (other repos, ports, prototypes, sibling decomps). Step 4 is an offer: use only what the
   user names or hands over.
6. **Step 6 hands over and continues.** Write the plan into the repo's `docs/plan.md` (what is left, by pocket: library, game code,
   runtime and tables). If the user chooses to continue in this session, `AGENTS.md` is your instructions from there on; if they open a
   new session in the repo, that file and the plan are all a guided agent needs to know where the run stands.

## Getting the tools (do this first)

This skill needs its own files (`scripts/`, `template/`, `docs/`); the README's install
(a clone) brings them. If `scripts/tools/1-2-baseline/split_asm.py` is not next to this file,
only `SKILL.md` was installed: fetch the tools yourself, without asking (they are this skill's own
public code, not third-party material), into a tools folder (default `~/dc-tools`). The tools folder always has to be
the latest version: clone it when it is absent, and when it exists update it (`git -C ~/dc-tools/dc-decomp-kickoff
pull --ff-only`; if that fails, delete the folder and clone again).

```
git clone https://github.com/consolesplayingconsoles/dc-decomp-kickoff ~/dc-tools/dc-decomp-kickoff
```

Then say one short line, "Tools ready: <version>" (the content of its `VERSION` file, or `git describe --tags --always`),
with no advice on how the user could avoid it: they cannot.

Then use that copy for every `scripts/...`, `template/...` and `docs/...` path below. Do not
rewrite the tools from this text unless the clone is impossible: they encode fixes that are easy to
get wrong (multi-track discs, link address, regex blowups, linker quirks).

## Requirements and the machine

**Requirements: Docker and Python 3, on any OS (Mac, Windows, Linux).** Docker is the default:
Ghidra and the Hitachi tools run in containers, so nothing else is installed. Only if Docker is
impossible and the machine is **Linux x86_64**: `DC_LOCAL=1` (opt-in, never a default) runs the
Hitachi tools through `wibo` on PATH and Ghidra from `GHIDRA_INSTALL_DIR` (Ghidra 12.x + JDK 21).
`DC_LOCAL` does not work on macOS or Windows (`wibo` is a Linux program): there, install Docker.
**In a cloud workspace** (a Claude conversation's own Linux machine) images often cannot be pulled,
and there is no Docker: use `DC_LOCAL=1` for every script. Install what it needs with
`bash scripts/tools/1-2-baseline/setup/setup_tools.sh --check` (reports what is missing, installs nothing), then
`bash scripts/tools/1-2-baseline/setup/setup_tools.sh` (wibo, unshield, JDK 21, Ghidra: pinned and checksummed, one step per line),
then `source` the `env.sh` the script prints (`~/dc-tools/env.sh` by default) in every shell that runs a script. The user's disc and SDK are in a folder of
that machine (ask for the folder); the repo is built there, so offer to hand it back to them at the end.

**Before starting, check the machine:**
- `python3 --version` works and is 3.6 or newer (on macOS, `python3` can be Apple's stub that
  opens an install dialog: then use another Python, e.g. from python.org or Homebrew).
- `docker info` works (no Docker on Linux x86_64: `bash scripts/tools/1-2-baseline/setup/setup_tools.sh --check`, then install, as above). Docker Desktop and colima share **only your home folder** with containers
  by default: keep the work folder, the repo and the SDK under your home folder, or mounts arrive
  empty (a build that "can't find" files it plainly has is this).
- About 4 GB free (Docker images ~1.5 GB, the SDK, the disc copy for the game image).

**Containers:**
- The compiler loop runs in its own container, whatever memory Docker has.
- Mount only folders under your home directory into containers (`/private/tmp` arrives empty).
- The compiler's temp folder (`SHC_TMP`) must exist inside the container.
- `SHC_LIB`, `SHC_INC` and `SHC_TMP` are Windows paths for `wibo`: `Z:\` is the container's `/`.

**The user brings the SDK and the game image, each as a folder they pick.**
Ask for the game image's folder and then for the SDK's: a path to a directory on the machine
the work runs on, never a download or an upload. Never fetch an SDK yourself, and never offer to. Never
search, list or browse the user's folders to find either one: ask and wait.

**The SDK folder can have any layout** (`bin/ shc/ shinobi/` as the disc images lay it out, or a
tree with `.../Utl/Dev/Hitachi` and `Lib`): scripts find `asmsh.exe`, `lbr.exe`, `lnk.exe` and the
`.lib` files by name. Point `SDK_PATH` at the SDK's top folder (quote it when it has spaces).

**A second SDK, optional: 1.55J (1999), for more names.** List it
to the user by its disc names and ask them to provide the images themselves; never download it:
"Dreamcast SDK (Sega Library) Ver.1.55J" **Vol.1 (Common Disc)** and **Vol.2 (For SHC Users)**
(Redump discs 87866 and 87867; Vol.3, CodeWarrior, is not needed). Lay it out with
`python3 scripts/tools/1-2-baseline/setup/sdk_from_iso.py <out folder> <Vol.1 .iso> <Vol.2 .iso>`: it checks each image
against its Redump record, then copies `bin/` (Vol.1) and `shc/` + `shinobi/` (Vol.2), about a second.
Without it everything below still works, with fewer names.

**Run the Ghidra actions one at a time.** Each needs ~1 GB; Docker Desktop and colima often default to
2 GB, so two at once get killed ("Killed" in the log). `sdk_sigs.sh` switches to one library per run
when Docker has under 3.5 GB (`docker_low_memory` in `docker_check.sh` reads it from `docker info`). **Every script fails loudly**: never continue past an empty table.
Ghidra projects are the costly part: `DC_GHIDRA_PROJECTS=<folder>` keeps them there instead of in
the output folder, so cleaning outputs never wipes them (ask the user where, if they have a place).

**Long actions print progress** (Ghidra analysis ~3 min, first build a few minutes, textures a
minute or two): tell the user what is running and roughly how long before starting each.

**Evidence:** what the skill did on each game it has been run on (numbers, what broke, what
changed) is in `docs/evidence.md`; the sections below state rules, not games. Everything the
skill uses is in its own folder.

## Run it one action at a time

Never present several questions in one message. Do one action, say what it is and roughly how long it takes, run it, show its result, 
then go to the next. One question per message, asked when its action comes: new decomp or upgrade, then the game image's folder, then
(only when a tool is missing) the install, action by action, then the SDK's folder once `sdk_scan.py` has named
the release, then each optional extra as its action reaches it. A missing tool is installed or reported at
the moment it is needed, one tool at a time, never as a list handed to the user.

Say what an action is and why it exists, in one line. When an action repeats an earlier one (the second Ghidra pass, a rebuild), say
that it is planned and what it adds. When it finishes, give the number it produced (coverage before and after, counts,
sizes), not just "done".

Never go from one long action straight into the next. When an action finishes (an install, the Ghidra analysis, a build), say
in a line what finished and how long it took, then what comes next and about how long that takes, and only then start it.
While a long action runs, run it detached with its own log, its input closed (`</dev/null`) and a time limit that fits it (a few times the action's usual duration, in
minutes: these actions are long), and give a line of state when the user asks: a message from the user interrupts a command that is still running, and then nothing
comes back. If a command comes back interrupted or rejected, say so plainly, and look at the log before saying why and
before running anything again.

**Every action has a log, and every message about it gives that log.** Each action (a script, a build, a generator band, a queue of
them) writes to a log file of its own. The message that starts it, and every later message about it (its state, its progress, its
result), names the log's full path and a `tail -f` command for it, so the user can follow it without asking.

Every question with a closed set of answers is a real multiple-choice question (the client's question tool,
`AskUserQuestion` in Claude Code), the recommended answer first: new or upgrade, which release
when several fit, each optional extra (provide it, or skip), continue or stop at a decision point. Ask for a folder by its path. A client with no question tool gets the options as a numbered
list and is asked for the number.

## Third-party sources

The procedure needs two kinds of material (a Katana SDK and the game's disc), both brought by the user as the folder that holds them; the rest is optional. The sources below are identified solely as
examples of where optional material has been seen, as search terms for the user: this skill never fetches an SDK. The authors of this skill have no affiliation with, and
make no representation regarding, those repositories, their contents, or their licensing. Nothing
is retrieved without the user's express confirmation. The user is solely responsible for
determining whether they are entitled to obtain and use any such material, and may substitute any
equivalent material lawfully in their possession.

| need                                                                                                                                                                                                                                                                                           | where it has been seen (search terms; the user brings SDKs)                                                                                                                                                                                                                                                                          | used for                                                                                                                                                                                                                                                                                    |
|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Katana SDK (libraries + Hitachi `asmsh`, `shc`, `lnk`, `lbr`, `elf2bin`)                                                                                                                                                                                                                       | any Katana SDK release, installed or as a disc image (the one this skill's tests build with: R10.1)                                                                                                                                                                                                                                  | SDK signatures, the matching build                                                                                                                                                                                                                                                          |
| other Katana SDK releases, optional (disc images: 0.20 Pre 7 to R11b, 1.55J Vol.1 + Vol.2, Network 1.04; Katana 0.40 Release.4 for 1998 games; R1.42J and 2.00J come as InstallShield 3 installers, `is3_extract.py`; R2 and 0.20 Pre 7 carry GNU `ar` libraries this skill does not hash yet) | archive.org item `official-katana-sdks` (`OFFICIAL KATANA SDKs.zip`, one image per release); 1.55J is also catalogued by Redump (discs 87866, 87867); 0.40 and the Shinobi/Kamui library sources from sega-dreamcast-info.com's SDK archive page (https://www.sega-dreamcast-info.com/en/dreamcast-develppement-sdk-library-archive) | the release the game was built with (step 2), more SDK names                                                                                                                                                                                                                                |
| the Shinobi and Kamui library sources, optional                                                                                                                                                                                                                                                | sega-dreamcast-info.com ("The source code of the Dreamcast Shinobi/Kamui development library")                                                                                                                                                                                                                                       | exact C and names for the SDK part of every game: reference source for the C loop, their bundled `.LIB` files are one more signature table, and the Shinobi dump's `.LST` listings name statics (`sdk_masked.py --listings`)                                                                |
| the Sega NAOMI SDK, optional (for games built on the NAOMI library: arcade ports with `nl*` functions)                                                                                                                                                                                         | archive.org item `NaomiSDK` ("Sega Naomi SDK 001002": `archive/naomi/libwin.zip`, `libsgi.tgz`, `smpwin1-7.zip`, `doc.tgz`)                                                                                                                                                                                                          | the `nl*` / `nla*` / `nlsnd*` library (math, matrices, textures, sprites, print): one more signature table (`sdk_sigs.sh`, with a Katana SDK's `lbr.exe`/`lnk.exe` beside the libraries), its sample programs (`t.map` + `t.mot`) as another, and the API pages as each function's contract |
| cheat codes, optional                                                                                                                                                                                                                                                                          | gamehacking.org (per-game pages, public); the Dreamcast-Talk compiled CodeBreaker list (members' attachment, credits its code authors); the community's widescreen code lists                                                                                                                                                        | named variables (`scripts/tools/4-boosts/cheat_leads.py`)                                                                                                                                                                                                                                                  |
| a later port, a prototype, other decomps, optional                                                                                                                                                                                                                                             | the user's own copies (ports and prototypes), GitHub, hiddenpalace.org, tcrf.net, segaretro.org                                                                                                                                                                                                                                      | step 4                                                                                                                                                                                                                                                                                      |
| an older SDK, optional                                                                                                                                                                                                                                                                         | archive.org item `dcsdk-9e` (SDK R9 Europe, Nov 1999, disc 1: SHC 5.1 Release 08)                                                                                                                                                                                                                                                    | a period compiler for games built in 1999-2000; so far it gave the same bytes as R10.1's (Release 11)                                                                                                                                                                                       |

Ask before fetching anything from them (never an SDK). Never commit the SDK, the game's files, or anything that carries their bytes or
text (assembly, hash tables, the text map) to the new repo: its `.gitignore` already excludes them. What only
describes them (addresses, offsets, sizes, names: `functions.txt`, `globals.txt`, `models.txt`, `model-map/`) is
committed: the repo shares as much as is safe.

## New decomp or upgrade (ask first)

Before anything else, ask the user one question: start a new decomp, or upgrade one this skill
started? Ask it as a real multiple-choice question (the client's question tool, `AskUserQuestion` in Claude Code) with two options, "New decomp" (recommended, first) and "Upgrade an existing decomp"; plain text only when
there is no such tool. For an upgrade, ask for the repo's folder, then follow `UPGRADE.md` (it asks for
the target version: the latest tag recommended, `main` offered as the dev version, never recommended) and skip the
procedure below.

## Procedure

The nine steps, in order. Each one is announced and closed as the section above says.

### Step 1: Decomp project setup

**Before starting this step, read `scripts/tools/1-2-baseline/README.md`**: how the step's tools work and fit together.

- **Name the conversation after the game.** As soon as IP.BIN gives the title (step 1), rename
   the session if your client lets you (e.g. "Dreamcast decomp kick-off: <title>"), so a user
   running several games can tell the conversations apart.
- **Disc to executable.** Ask the user for the path of the folder that holds the game image (a `.gdi` with its track files: only `.gdi` is supported). Never ask them to attach or upload files, and never explain how to set up the client. (`scripts/tools/1-2-baseline/gdi_read.py`). Check the
   boot file in IP.BIN; `0WINCEOS.BIN` means Windows CE: stop, this skill does not apply.
   **Check it is the game before splitting.** Look for the game's own text (menus, item or place
   names) in the executable. A big `.BIN` next to the boot file can be a bundled application
   instead (a web browser shipped for online registration: `http` strings, a perfect SDK match and
   none of the game's text). A boot file with none of the game's text may only be a core that
   loads the game's code at runtime from other files (relocatable modules): this skill handles one
   executable at a fixed address, so stop and say so (`docs/evidence.md` has an example).
- **Base and fingerprint**: `scripts/tools/1-2-baseline/setup/linkbase.py`, `scripts/tools/1-2-baseline/setup/banners.py`. Note the SDK version the game used.
   **Which SDK to ask for:** `python3 scripts/tools/1-2-baseline/setup/sdk_scan.py scripts/tools/1-2-baseline/setup/sdk-banners.tsv <1ST_READ.BIN>`
   (`docs/sdk-releases.md` lists every release with the file names it has been seen under, as
   search terms for the user)
   ranks the publicly preserved Katana releases by how many of the game's library builds they
   contain. A full match: ask the user for the path of the folder where they keep that release, and only that. The
   SDK's library sources are asked for in step 2, and the other extras in step 4. None: say the game was built with a
   release not in the list, and to pick a close one; suggest the one or two the script names. Other forms an SDK comes in (several at once, InstallShield cabinets,
   self-extractors, a samples zip): the step's README.
- **The game's other builds.** Look the game up on Hidden Palace and Redump, and note each region's and each prototype's
   build date and version in the repo's `README.md`, beside the disc's own. Where the user has the disc, its header is the
   fact: a date that differs from it is noted as the site's. (Why, and what the dates are for: the step's README.)
- **The repo: ask the user where to put it.** Suggest a default (a sibling of the current folder,
   named from the IP.BIN title: lowercase, spaces to hyphens, plus `-decomp`, e.g.
   `SOME GAME` -> `<parent>/some-game-decomp`), always written as an **absolute path**. Create it,
   then confirm the resolved absolute path back to the user in one line. From here on, every path
   you show (commands, summaries, the final report) is absolute: never `cd <name>` alone.

### Step 2: Signature-driven baseline

**Before starting this step, read `scripts/tools/1-2-baseline/README.md`**: how the step's tools work and fit together.

**The SDK's code: look before doing it alone.** [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide) points to what is already known about the libraries games
link. Follow its `AGENTS.md` once the functions are split and named (this step), and again for library functions in steps 5 and 6. It reads
other projects, so it asks the user before each one; without it, go on as below.

- **Ghidra** (Docker; no Linux machine needed, the image builds on first use), with the
   executable in `<work>`:
   ```
   scripts/tools/1-2-baseline/setup/ghidra/dghidra.sh <work> /work proj -import /work/1ST_READ.BIN -overwrite \
     -loader BinaryLoader -loader-baseAddr <base> -processor SuperH4:LE:32:default \
     -scriptPath /scripts -preScript DcPre.java -postScript DcReport.java /work/report.txt
   ```
   Import at the base `linkbase.py` picked: at the wrong one Ghidra finds a fraction of the code.
   Never copy the `.java` scripts into `<work>`: Ghidra then finds two copies and fails to load them.
   How much it finds, and what to do when a region stays unreached: the step's README.
- **Names**:
   - SDK-wide: `scripts/tools/1-2-baseline/setup/sdk_sigs.sh <SDK folder> <out>` -> `<out>/katana-sdk.sigs`. Details and gotchas: `docs/sdk-signatures.md`.
     With the 1.55J folder too, run it again into a second folder (`<out155>/katana-sdk.sigs`) and
     apply both tables.
   - **Apply every table you have, all in one Ghidra run**, then `DcReport.java`:
     all the SDK tables merged into one (`cat` them into one file), with `ApplySigs.java <sigs>
     <out> apply`. Report as suspect the short names that make no
     sense where they sit; why, in the step's README.
   - **Types from the SDK's headers**, once the names are in: `scripts/tools/1-2-baseline/setup/sdk_headers.py <SDK folder>
     <out>` copies the headers in a form Ghidra's C parser reads, then, in the same Ghidra run as
     `DcReport.java` or on its own, `ApplyHeaders.java <out>/shinobi/include
     <out>/shinobi/include/SHC <out>/shc/include <out>/stub -D__SHC__ -D_SH4`. Use the headers
     of the release `sdk_scan.py` picked.
   **Split**: `scripts/tools/1-2-baseline/split_asm.py <1ST_READ.BIN> <base> <report> <repo>`: one `.src` per function,
   data words, exported labels, `objects.txt` in link order.
- **Make the repo publishable and build it.** A pushed repo holds no game bytes, so it must be
   able to regenerate them from each user's own disc. Into the repo:
   - copy `template/` (`build.sh`, `setup.sh`, `get_compilers.py`, `disc.sh`, `textures.sh`, `Makefile`, `models.txt`, `symbols.txt`, `compiler_scan.txt`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `KICKOFF`, `status.txt`, `port/` (the native ports' shared runtime and the code of each port that has a skeleton: its README), `examples/` (a starting mod that builds the base game: its README)),
     and `template/gitignore` as **`.gitignore`**, `template/env.sample` as **`.env.sample`** (shipped without the dot: some installs drop
     dotfiles);
   - copy `scripts/tools/` whole as **`tools/`** (without `__pycache__` and without `1-2-baseline/setup/`, the kickoff's own
     scripts, which run from this skill before the repo exists): one folder per step (`1-2-baseline/` to `8-build/`,
     each with a README of its tools), `sim/` (the simulator, its checker and the disassembler), `common/` (the tools many
     steps share), and at the top `progress.py` and `toolpath.py` (every folder on the import
     path), `hooks/` and `tools-image/` (so a cloned repo builds its own tools image, nothing pulled from anyone else).
     The repo's `tools/` and this folder stay identical: a tool changes here first. The repo does not commit it: `.gitignore`
     has `/tools/`, `KICKOFF` names the version, and the repo's README ("Tools") and `AGENTS.md` ("Get the tools first") give
     the two commands that download it into a fresh clone. A tool written for this game alone (a `gen_*` file) is the repo's
     own and is tracked, by the exception `.gitignore` shows;
   - write `sdk.txt`: `scripts/tools/1-2-baseline/sdk_txt.py <repo>/functions.txt <base> <1ST_READ.BIN>
     <SDK ApplySigs output>`. It marks the boot block
     and the SDK library block;
   - write the base to `BASE` (hex, no `0x`); `split_asm.py` already wrote `functions.txt`;
   - fill the placeholders: in `setup.sh` and `disc.sh` `@BOOT@` (boot file from IP.BIN) and `@SHA1@` (of that
     file); in `README.md` `@TITLE@`, `@RELEASE@` (IP.BIN: title, product number, version, date,
     region), `@BOOT@`, `@SIZE@` (with thousands separators: `1,477,040`), `@SHA1@`, `@BASE@`, `@SDK@` (main banners), `@FUNCS@`, `@NAMED@`,
     `@NAMED_SDK@`, `@SKILL_VERSION@` (the skill version the repo came from: `v0.5` for a tagged release,
     `v0.5+1a2b3c4` for a dev version, the commit `1a2b3c4` after tag `v0.5`; in a git checkout it is
     `git describe --tags --exact-match` if that succeeds, otherwise the last tag + `+` + the short commit;
     without git, the content of this skill's `VERSION` file (the last release); also in
     `KICKOFF`, the version an upgrade starts from: `UPGRADE.md`), and `@PROGRESS@` (after the first `MATCH`: the
     output of `python3 tools/progress.py` in a ``` fence). No `@...@` may remain in those files
     (`grep -n '@[A-Z_]*@' README.md setup.sh disc.sh Makefile KICKOFF`; `tools/` has its own `@N@` tokens, ignore).
     In `README.md` keep the `<!-- MODE: ... -->` block for the repo's mode (`status.txt`'s `MODE` line; none: equivalent) and
     delete the other block; then delete the marker lines of the one kept (`grep -n 'MODE:' README.md` finds nothing).
     `@NAMED@` = functions whose name is not `FUN_...` (what `split_asm.py` prints). It can exceed
     `@NAMED_SDK@`: small wrappers (thunks) inherit the name of what they call.
   - **no licence**: the repo gets no `LICENSE` file and no licence section. Its contents derive
     from the game's own code, whose rights are the publisher's: claiming ownership or granting
     others rights would overreach, and default copyright says nothing more than it should.
   - `chmod +x build.sh setup.sh tools/hooks/pre-commit` (tell the user; it is one command).
   - the pre-commit hook (`tools/hooks/pre-commit`, from `scripts/tools/hooks/`) does two things on every commit: it keeps the README's
     Progress block current, and it runs two quick checks (retcheck, and the audit of `tests/equivalent.txt`; `SKIP_COMMIT_CHECKS=1` skips them). It also refuses a commit with a staged file over 50 MB (`PRE_COMMIT_MAX_MB`) or when `progress.py` fails. It does not
     build, and it does not prove the staged sources again: each function was proven when its C was written, and checking every staged file again cost about a
     minute a file (Virtua Tennis, 297 files: about five hours). Enable it with `git config core.hooksPath tools/hooks`.
   - write `.env` in the repo with `SDK_PATH="<absolute SDK folder>"` (gitignored, machine-local),
     so the user can rebuild with a plain `bash build.sh` later.
   Then put the original executable in as `1ST_READ.BIN` and run `bash build.sh`. It must print `MATCH`. First run assembles every file (minutes); later runs only
   changed ones. Always invoke scripts with `bash`/`python3`: downloads can lose execute bits.
   Finally prove the published layout works: empty `asm/`, `objects.txt`, `text-map/`, then
   `bash setup.sh <disc.gdi>` and `bash build.sh` again: `MATCH` again.
   Then the masked SDK pass, with every table folder from the names above (and, with the Shinobi or
   Kamui source dump, `--listings <dump folder>`): `python3 scripts/tools/1-2-baseline/sdk_masked.py <repo>
   <repo>/1ST_READ.BIN <table folder>... [--listings <folder>] --apply`, then `split_asm.py`
   and `bash build.sh` (`MATCH`).
   Then `python3 tools/1-2-baseline/missed_funcs.py 1ST_READ.BIN <base> functions.txt`. Report the count
   and leave the list for review: adding an entry never changes the bytes (still `MATCH`), only
   `python3 tools/progress.py` gives the starting state.
   Then the routines listed code reaches or hands on: `python3 tools/common/boundaries.py --discover --apply`,
   then `split_asm.py` and `bash build.sh` (`MATCH`). To read the plan first, leave `--apply` out, write the output to a file and give
   `boundaries.py` the file.
   Then `python3 tools/1-2-baseline/checksizes.py --extend --write`, `split_asm.py` and `bash build.sh` (`MATCH`).
   Then, with the rules folder of [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/tree/main/rules):
   `python3 tools/1-2-baseline/compiler_rules.py <rules folder> --write`. Before it, write the game's date into `compiler_scan.txt`
   when it is known, `dated <YYYY-MM-DD>` (the date in the disc's header): a release built after it is then left out.
   Then ask the user for the SDK's own library source (a folder's path, or "no"); in a matching project say it is highly recommended. With it:
   `python3 tools/1-2-baseline/sdk_source.py --sweep <source folder>...`, which names the compiler that built the libraries.
   Then the repo's two defaults, written once into `compiler_scan.txt`: `default game <compiler> <release>` and
   `default sdk <compiler> <release>`, the compiler the rules and the sweep named for the game's code and for the library's. For SHC the
   release is the one named inside the `shc.exe` beside the SDK's `asmsh.exe` (`Ver. 5.1(Release11)` is `5.1r11`); for CodeWarrior, the one of the SDK that
   brings it (`tools/common/codewarrior-releases.tsv`). No compiler is assumed: every tool that compiles C stops until both are defined.
   Then, with that library source: `python3 tools/1-2-baseline/sdk_source.py <source folder>...` keeps every library function the
   source reproduces byte for byte (`sdk-verified.txt`; the step's README: "Library sources").
- **Game build**: `bash disc.sh <original .gdi>` writes `build/disc/`. To change the executable from a modified copy, `tools/1-2-baseline/apply_bin.py <repo> <original>
   <modified>` writes the changes into the asm data words; then `bash build.sh` (it prints DIFFERS,
   expected; `DC_EXPECT_CHANGES=1` makes that exit 0).

### Step 3: Asset mapping

**Before starting this step, read `scripts/tools/3-assets/README.md`**: how the step's tools work and fit together.

- **Asset maps**: all of them, with no question to answer. **Text map** (for translators, English included: any language can be a source as well as a
   target): `scripts/tools/3-assets/text_map.py <1ST_READ.BIN> <base> <repo>/text-map <disc.gdi> [tier]`.
   - **Text files:** the skill detects nothing here. A decomp lists its text files in `models.txt` (`text <disc path>`, one per line, the path as in `files.tsv`) and `setup.sh` runs `scripts/tools/3-assets/text_dump.py`, which copies exactly those files, as they are, into `text-dump/` (git-ignored: it holds the game's text). Shuriken's Text tab shows that folder, a page of lines at a time.
   - Textures are their **own step** (`bash textures.sh <disc.gdi>`, seconds to a minute).
   - **Model map** (`scripts/tools/3-assets/model_map.py <1ST_READ.BIN> <base> <report> <disc.gdi> <repo>/model-map
     [<repo>/models.txt]`).
     `models.txt` starts as only its syntax comments; fill it from the notes as tables are understood. A game
     whose models are in another format lists none here, and the step says so.
   - **OCR is not included, on purpose** (what it would cost: the step's README). If a user wants it, warn them of that cost first.

The maps open in [Shuriken Explorer](https://github.com/consolesplayingconsoles/dc-shuriken-explorer), which reads them to show the game's models, textures, sounds and text.

### Step 4: Opportunity-driven optional boosts

**Before starting this step, read `scripts/tools/4-boosts/README.md`**: how the step's tools work and fit together.

- **Extra material: ask the user, one short form.** Open with: "These are optional; the
   kick-off works without them, but each one saves work in every step after it, the earlier the better. Not all games have a later
   port or a prototype, but where they do, providing them is encouraged, as they can be the strongest source of information
   available." Then
   ask these as separate questions (a form where the client has one, a numbered list otherwise),
   each answered with a folder or file, a link, or "no". Most likely first:
   1. **Cheat codes for this game** (a saved code list in CodeBreaker/Xploder format, or a saved
      gamehacking.org page). Every code is an address with a meaning: named variables. Widescreen
      codes count too (the community's CodeBreaker/hex widescreen hacks, one or two codes per
      game): each is the game's projection or aspect value, a named global.
   2. **Other regions or revisions of the game.** Same code: names and addresses carry across.
   3. **Existing reverse-engineering notes or a partial decomp** (a repo, thread or wiki page).
      Reference names and pitfalls.
   4. **A later port** (Android `.apk`, iOS, PC, another console). The big one when it kept its
      symbol table: it can name a large share of the functions and globals.
   5. **A decomp of the same game on another console.** Structures, class names and logic;
      no bytes match.
   6. **A prototype, debug build or dev kit dump.** Pre-release discs sometimes carry the
      linker's `.ELF` or `.MAP`, or a build log inside a data file, with every name; a studio's
      dev kit dump can hold the project folder with its link maps, ELFs with debug info
      (`scripts/tools/4-boosts/elf_debug_names.py`) and source. Whether one exists for the game:
      the two catalogues in `docs/sdk-releases.md` ("Prototypes and dev kit dumps as material"). With no ELF or map, still diff
      its strings against the release: debug readouts and menus left in early builds carry their
      own labels (`printf("Act    = %d", ...)` names the field it prints).
   7. **A sibling decomp** (same team: games that link the same in-house library, an engine or maths layer no SDK table knows).
      An offer, never a search: work only with a repo whose path the user gives you, and never look through their other folders for one.
   Record each answer in the game's evidence entry. Only 1, 4, 6 and 7 feed a tool: 1 ->
   `scripts/tools/4-boosts/cheat_leads.py` (globals candidates); 4 -> `docs/port-symbols.md`,
   symbols check first; 6 -> its names before anything else (an `.ELF` with debug info: `scripts/tools/4-boosts/elf_debug_names.py`; a linker `.MAP`: `scripts/tools/1-2-baseline/setup/map_names.py`), then the strings diff; 7 -> `scripts/tools/4-boosts/sibling_names.py`. 2, 3 and
   5 become references in the repo's docs, and names only when the source is itself a matching
   decomp (`ExportSigs.java`).
   Never go looking for any of it: use what the user gives (a path, or a link they provide, which you may read). Never fetch
   games, SDKs or any extra that contains IP (a later port, a prototype, other regions): the user supplies those as paths.
   - **Cheat codes** (when the user gave a list): `scripts/tools/4-boosts/cheat_leads.py <list.txt> <title>
     <1ST_READ.BIN> <base>` (what it prints, and a list for another region: the step's README). `cheat_leads.py fetch <title>` takes the list from libretro-database.
   - **Sibling decomp** (when the user gave a path): `python3 scripts/tools/4-boosts/sibling_names.py <sibling repo> <repo>`: `--apply`, then `split_asm.py` and `bash build.sh` (`MATCH`).
   - **The C of a sibling decomp** (when the user gave a path): `python3 scripts/tools/4-boosts/port_equiv.py <source repo> <destination repo>`
     carries the sibling's Equivalent C and cases for the shared library code, and the destination's own `equiv.py` decides
     (`docs/equivalent-pipeline.md`, step 4). Port one way only, from the richer decomp to the other. After every port, run `build.sh` and
     the full `equiv.py` sweep, then `tools/5-generated/remaining.py --table` and `tools/progress.py`, so what is left and the progress
     figures show what the port moved. The user names the repo (it can be one of their own), and nothing else is read.
   - **A later port, a prototype**: as above (`docs/port-symbols.md`; the names from its ELF or map), then `split_asm.py` and `bash build.sh` (`MATCH`).
   - End the step with `python3 tools/progress.py`: the names the extras added.

### Step 5: Incremental script-generated decomp

Writes C by script: generated C checked against the original in the
simulator; in a matching project, matching C one original source file at a time.

**Read `scripts/tools/5-generated/README.md` (in the repo: `tools/5-generated/README.md`) and follow it**: "What to do", then the path of
the repo's mode (`MODE` in `status.txt`), the equivalence path or the matching path, each with the tools only it uses.

### Step 6: Experience-driven agentic decomp

**Before starting this step, read `scripts/tools/6-agentic/README.md`** and `scripts/tools/sim/README.md` (what the check compares): how the step's tools work and fit together.

**Library functions:** check [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide) first (step 2).

- **Matching C.** Matching C, one source file at a time, is also written here (`docs/matching-c.md`).
- **An outlier function is done in parts, never in one long run.** A function far larger than the rest (several KB, over every band's
  limit, or a timeout on its own) is not given a longer time limit or a bigger band: a whole run of it blocks the machine for hours and
  ends in a timeout.
  Map it (`python3 tools/6-agentic/parts.py map <name>`), read each part (`parts.py read <name>`), join the parts by hand into
  one function, and prove the joined function at the coverage bar of step 7. Each of the four in full: "Outliers" in the step's README.
- **Hand over**: `template/AGENTS.md` is the steps and where each one's loop is; write the repo's plan into `docs/plan.md` (what is left, by pocket), which an upgrade leaves alone.
   **Print the run as an evidence entry** (the format at the top of `docs/evidence.md`:
   game, SDK by banners, counts, MATCH, text-map highlights, and what broke or surprised), and
   tell the user they can send it to the skill's repo as an issue so the next version learns from
   their game. Never write into the skill's own folder.
- **GitHub (optional)**: print, do not run, the commands for the user:

   ```
   cd "<absolute repo path>" && git init && git config core.hooksPath tools/hooks && git add -A && git commit -m "Kick off: byte-matching split, <n> named"
   # check first: git ls-files must show no asm/, 1ST_READ.BIN or other game files
   gh repo create <owner>/<repo dir name> --public --source . --push
   ```

### Step 7: Code size reduction

Read `scripts/tools/7-reduction/README.md` (in the repo: `tools/7-reduction/README.md`) and follow it: "What to do" in its equivalence path. In order: measure with
`make c`, the rewrite passes, then the regenerating shrink, one pass at a time, every rewrite held to the coverage bar.

Starts when every function that can have C is proven. The goal: the code compiled from that C fits the space the original game
code had, so the build of step 8 leaves every other address of the executable where it was.

### Step 8: Build from C

Read `scripts/tools/8-build/README.md` (in the repo: `tools/8-build/README.md`) and follow it: "What to do" in its equivalence path. In order: `layout.txt`,
what to settle before the first build, `make c`, then `make disc GDI="..."`.

### Step 9: Runtime repairs

Read `scripts/tools/9-runtime/README.md` (in the repo: `tools/9-runtime/README.md`) and follow it: "What to do" in its equivalence path. The user runs the disc and
reports each stop; each is traced to one function and the step that caused it, by reading first, then Flycast's debugger, then the serial debugger on the console.

- **Badges**: `badges/progress.svg` has the metrics and `badges/status.svg` four checks (BUILDS FROM C, BOOTS TO MENU, PLAYABLE, STABLE) for Flycast, Dreamcast and each port,
  read from `status.txt`: the marks and their rules are in the step's README. The status badge appears with the first target that builds from C.
  `status.txt` also says the repo's mode on a line of its own, `MODE: equivalent` (the default, also when the line is missing) or `MODE: matching`: in a matching project a function is done only when its C rebuilds byte for byte, `progress.py` reports "done: matching C" without test coverage, and the repo's `AGENTS.md` says which of its sections apply to each mode. Every layout or build option beyond the default is opt-in (a `+` option in a unit's header, `--overlay` on `build.sh`, the overlay report only when `overlays.tsv` exists): a repo that uses none of them builds and reports as it always did, and `tests/fillopts`, `tests/units` and `tests/progress_mode` guard that. `scripts/tools/1-2-baseline/README.md` and `scripts/tools/overlay/README.md` describe them.

### When the decomp is complete

A decomp is complete when the build from C boots, plays and is stable (`status.txt`) and `python3 tools/progress.py` has nothing left. A complete repo is read by people who
want to play it, mod it or port it, not by someone starting a decompilation, so in one commit:

1. Ask the user to confirm before touching `README.md`: they may have edited it, and what they wrote is theirs. Then merge, never overwrite. The complete shape is
   `template/README-complete.md` of dc-decomp-kickoff at the version in `KICKOFF`. Fill its `@TOKENS@` from the old README, keep the block of the repo's mode
   (delete the other and every marker), delete each section marked "delete if" that does not apply, and keep the `progress` block as it is (the pre-commit hook updates it).
   Where the old README has text of the user's own (a section, a wording, a table, a link) keep it in its place; take the template's order and sections for the rest. Show the user
   what changed before committing.
2. Take the Katana SDK out of the README, `AGENTS.md` and `.env.sample`: the build uses the compilers `get_compilers.py` fetches (it is in the repo's root, from the template), and `SDK_PATH` may also name the user's own SDK. It fetches each SHC release the repo names as well (`@shc <release>` in a unit's header, a range or a default of `compiler_scan.txt`) and writes `DC_SDK_ROOT`. CodeWarrior comes with the user's SDK only: a repo with a CodeWarrior range or default keeps asking for the SDK, and its README says the Katana SDK is needed, and why, where the template says none is.
3. Do not commit `tools/`: it stays git-ignored and the README says where to get it.
4. Commit all of it together, through the pre-commit hook.

## Decomp-based projects

What a decomp makes possible. None of them is a step: A, B and C can start once enough C is proven and D as soon as the maps of step 3 exist; the user decides whether and when,
and each is announced by its letter and title (`=== Decomp-based project A: Native ports ===`). The README lists the same four.

|   | Decomp-based project | What it is                                                                      | Where |
|---|----------------------|---------------------------------------------------------------------------------|-------|
| A | Native ports         | tooling to run the game somewhere else from the proven C                        | [A: Native ports](#decomp-based-project-a-native-ports) |
| B | Game mods            | a layer of source changes over the decomp, built into a copy of the user's disc | [B and C](#decomp-based-projects-b-and-c-game-mods-and-optimizations) |
| C | Optimizations        | changes to the game's own code for speed, as a mod                              | [B and C](#decomp-based-projects-b-and-c-game-mods-and-optimizations) |
| D | Language translation | the game's text in another language; it is built like the game and needs no C   | [D](#decomp-based-project-d-language-translation) |

### Decomp-based project A: Native ports

**Before starting it, read `scripts/tools/A-port/README.md`**: how its tools work and fit together.

Runs the game somewhere else from the proven C. Starting the project, ask the user which ports they want, one or more. It needs nothing from steps 7 to 9, so it can start once enough functions are proven; what it finds goes back to steps 2, 5 and 6. It is reached when the port's `PORT` line in `status.txt` ticks PLAYABLE: the game plays on the host. The ports, the three tasks of a host port, the runtime they share and how to debug a port: that README.

### Decomp-based projects B and C: game mods and optimizations

Both are mods, and a mod is the decomp plus a layer: `layer.patch`, a diff of source changes, applied to a copy of the
decomp and built by the decomp's own `make` and `make disc`. The decomp itself is never edited for a mod, so it stays a decomp.

- **The starting point** is `examples/sample-mod/` in the repo (from `template/examples/`): an empty layer that builds the base
  game as a disc named after the mod. Its `README.md` says how a mod is made from it; its `build.sh` is the whole build, with
  each step commented. A mod is a copy of that folder under its own name; the skill ships no mod tools beyond it.
- **After a change to the decomp** (a rename, a regenerated file) every mod is built again: a layer that no longer applies
  stops its build and is written again (`build.sh --layer`).
- **Optimizations** (project C): **before starting one, read `scripts/tools/C-optimizations/README.md`**. It is at an early stage
  and contributions are welcome: its first prompt is `scripts/tools/C-optimizations/PROMPT_sh4zam.md` (sh4zam's memory routines first, one link flag,
  then what the user chooses, on the `dreamcast-gcc` port of project A, whose setup offers it).

### Decomp-based project D: Language translation

**Before starting it, read `scripts/tools/D-translation/README.md`**: what the decomp gives a translation, what Shuriken Explorer
shows, and what earlier translations found. It is at an early stage and contributions are welcome.

A translation needs no C, since the build takes the assembly for whatever has no C yet, so it can start as soon as step 3 is done. The analysis that is the agent's and the rebuild: "What to do" in that README.

## Rules

- The build must match before handing over, and after every change.
- Names are only applied on unique matches; ambiguous hashes are listed, never guessed.
- Link order is address order; a file's size never changes unless its replacement matches.

## Scripts

Grouped by the step that first needs them (scripts, then templates, then docs within each group).

### Tools for step 1: Decomp project setup

Listed in `scripts/tools/1-2-baseline/README.md`.

### Tools for step 2: Signature-driven baseline

Listed in `scripts/tools/1-2-baseline/README.md`.

### Tools for step 3: Asset mapping

Listed in `scripts/tools/3-assets/README.md`.

### Tools for step 4: Opportunity-driven optional boosts

Listed in `scripts/tools/4-boosts/README.md`.

### Tools for step 5: Incremental script-generated decomp

Listed by path in `scripts/tools/5-generated/README.md`.

### Tools for step 6: Experience-driven agentic decomp

Listed in `scripts/tools/6-agentic/README.md`.

### Tools for step 7: Code size reduction

Listed in `scripts/tools/7-reduction/README.md`.

### Tools for step 8: Build from C

Listed in `scripts/tools/8-build/README.md`.

### Tools for step 9: Runtime repairs

Listed in `scripts/tools/9-runtime/README.md`.

### Tools for all steps

Listed in `scripts/tools/README.md` and `scripts/tools/common/README.md`; the repo's own files in `template/README.md`, the documents in `docs/README.md`.
