# Evidence: games the skill has been run on

One file per game, filed by step: an entry for the run that started it, then an entry for each later step. The rest of the skill states rules without naming games; what each game showed,
and what changed in the skill because of it, lives here. A lesson that comes back on several games
belongs in the rules; one that stays with a single game is that game's quirk.

The skill's last step prints a run in this format: paste it here (or send it to the skill's repo
as an issue) to add a game.

## Entry format

```
### <Region>, <product number> <version>: the run and what it showed (<date>)
- Run: <date>, skill <version or commit>, on <OS / cloud workspace>
- Executable: <size> bytes, linked at <base>; SDK by banners: <release, n/m library builds>; SDKs used: <...>
- Functions: <n>; named: <n> (<n> SDK signatures, <n> sibling decomp); build: MATCH (also after setup.sh)
- Text map: <strings, with pointers>; file tables: <files with a table in the executable>; textures: <n decoded>
- Missed functions: <n candidates>
- C units: <matched units, functions>
- What broke or surprised -> what changed in the skill
```

Work after the run (a build, a port, a debugging session) is an entry of this shape in the game's section:

```
### Step <n>: <what was reached, or what blocked it> (<date or date range>)
- State at the start: <progress, what builds, what was never tried>
- What stopped it, in the order met: <symptom> -> <cause> -> <what changed in the skill, and its test>
- Where it ended, and what is still open
```

**For agents: keep this layout.**
- One file per game, `docs/evidence/<game>.md`, named after the game alone (lowercase, hyphens). The library code the games link is
  filed the same way in `evidence/sdk.md` of [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md); its `##` here sits before `Not tied to one game`. Inside it one `##` per step (`## Step N: <title>`, in step order; a run entry goes under `## Steps 1 to 4: the kickoff run`), and the entries are `###` in the step section where the work happened, added after that section's last entry. A new game gets a new file and a new `##` section here after the last game; the `Not tied to one game` section stays last.
- An entry that spans steps lives in the step where it happened; the other step's section gets one line pointing to it.
- Every entry is listed in both indexes below (by step and by game), by its title, linked.
- Do not reorder, merge or reword the entries already there.
- A title does not repeat the game's name. It is `<what> (<qualifiers, ><date>)`: qualifiers such as `with Virtua Tennis` first, the date last, as
  `YYYY-MM-DD` or `YYYY-MM-DD to YYYY-MM-DD`. A run entry uses the first shape above, later work the second.
- No game's own data here: no function names, addresses to reuse, or notes. Those belong in that game's decomp. Counts, causes, what changed in the
  skill and which test covers it belong here.
- Other docs link to titles by their anchor (the README's table links the `##` of each game below). Renaming a title or a game means updating those links in the same change.

## Index by step

Every game's entries for a step, in one place. Read the entries of every step your work touches, not only the one you are on: a stop seen at one step is often caused at another.

**Steps 1 to 4: the kickoff run** (each game's first entry covers steps 1 to 4 together)

- Crazy Taxi: [Europe, MK-51035 V1.000: the run and what it showed (2026-10-05)](evidence/crazy-taxi.md#europe-mk-51035-v1000-the-run-and-what-it-showed-2026-10-05)
- Virtua Tennis: [USA, MK-51054 V1.001: the run and what it showed (2026-10-12)](evidence/virtua-tennis.md#usa-mk-51054-v1001-the-run-and-what-it-showed-2026-10-12)
- Zombie Revenge: [Europe, MK-51038 V1.000: the run and what it showed](evidence/zombie-revenge.md#europe-mk-51038-v1000-the-run-and-what-it-showed)
- Boku Doraemon: [Japan, T-41802M V1.003: the run and what it showed (2026-10-05)](evidence/boku-doraemon.md#japan-t-41802m-v1003-the-run-and-what-it-showed-2026-10-05)
- Virtua Fighter 3tb: [US, MK-51001 V1.002: the run and what it showed (2026-10-07)](evidence/virtua-fighter-3tb.md#us-mk-51001-v1002-the-run-and-what-it-showed-2026-10-07)
- Phantasy Star Online Ver. 2: [US, MK-51193 V1.004: the run and what it showed (2026-10-07)](evidence/phantasy-star-online-ver-2.md#us-mk-51193-v1004-the-run-and-what-it-showed-2026-10-07)
- Illbleed: [Japan (Crazy Games), T45601M V1.003: the run and what it showed (2026-10-13)](evidence/illbleed.md#japan-crazy-games-t45601m-v1003-the-run-and-what-it-showed-2026-10-13)
- Sonic Adventure: [Europe, MK-51000 V1.003: the run and what it showed (2026-10-15)](evidence/sonic-adventure.md#europe-mk-51000-v1003-the-run-and-what-it-showed-2026-10-15)

**Step 1: Decomp project setup**

Steps 1 to 4 were run together on every game: read the kickoff run entries, listed above under **Steps 1 to 4: the kickoff run**.

- (no entries of its own)

**Step 2: Signature-driven baseline**

Steps 1 to 4 were run together on every game: read the kickoff run entries, listed above under **Steps 1 to 4: the kickoff run**.

- The SDK: [SDK headers as types (R10.1 headers, also tried on the Boku project, 2026-10-08)](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md#sdk-headers-as-types-r101-headers-also-tried-on-the-boku-project-2026-10-08)
- Crazy Taxi: [Step 2 again: what the tools of the checker backlog list on this game (2026-12-01)](evidence/crazy-taxi.md#step-2-again-what-the-tools-of-the-checker-backlog-list-on-this-game-2026-12-01)
- NAOMI: [The program out of the cart, and bogus or short entries in the function list (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#the-program-out-of-the-cart-and-bogus-or-short-entries-in-the-function-list-with-crazy-taxi-2026-12-08)

**Step 3: Asset mapping**

Steps 1 to 4 were run together on every game: read the kickoff run entries, listed above under **Steps 1 to 4: the kickoff run**.

- Zombie Revenge: [Where the skeletons stand, and a lead (2026-11-22)](evidence/zombie-revenge.md#where-the-skeletons-stand-and-a-lead-2026-11-22)
- Power Stone 2: [The `recordparts` rule: a skeleton stored in the model file (2026-11-22)](evidence/power-stone-2.md#the-recordparts-rule-a-skeleton-stored-in-the-model-file-2026-11-22)

**Step 4: Opportunity-driven optional boosts**

Steps 1 to 4 were run together on every game: read the kickoff run entries, listed above under **Steps 1 to 4: the kickoff run**.

- (no entries of its own)
- NAOMI: [C carried over from Dreamcast decomps (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#c-carried-over-from-dreamcast-decomps-with-crazy-taxi-2026-12-08)
- NAOMI: [Carrying over again, for the functions left at the end (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#carrying-over-again-for-the-functions-left-at-the-end-with-crazy-taxi-2026-12-08)

**Step 5: Incremental script-generated decomp**

- Crazy Taxi: [The Equivalent tier: `src/extrand.c` (2026-10-12)](evidence/crazy-taxi.md#the-equivalent-tier-srcextrandc-2026-10-12)
- Crazy Taxi: [Equivalent C past 40%: where the cheap gains end (with Virtua Tennis, 2026-10-17)](evidence/crazy-taxi.md#equivalent-c-past-40-where-the-cheap-gains-end-with-virtua-tennis-2026-10-17)
- Crazy Taxi: [gen_equiv reads branches and loops (2026-10-18)](evidence/crazy-taxi.md#gen_equiv-reads-branches-and-loops-2026-10-18)
- Crazy Taxi: [From 50% to 62%, and Virtua Tennis 29% to 48% (2026-10-19)](evidence/crazy-taxi.md#from-50-to-62-and-virtua-tennis-29-to-48-2026-10-19)
- Crazy Taxi: [How good "Equivalent" is: instruction coverage (2026-10-19)](evidence/crazy-taxi.md#how-good-equivalent-is-instruction-coverage-2026-10-19)
- Crazy Taxi: [Finding functions, slow draws, hand cases (with Virtua Tennis, 2026-10-31)](evidence/crazy-taxi.md#finding-functions-slow-draws-hand-cases-with-virtua-tennis-2026-10-31)
- Virtua Tennis: [The last few percent: what blocked the remaining functions (with Zombie Revenge, 2026-10-27 to 2026-10-28)](evidence/virtua-tennis.md#the-last-few-percent-what-blocked-the-remaining-functions-with-zombie-revenge-2026-10-27-to-2026-10-28)
- Jet Set Radio: [Step 5: generated C from 83% to 95% of the functions, and the generator fixes on the way (2026-11-23 to 2026-11-24)](evidence/jet-set-radio.md#step-5-generated-c-from-83-to-95-of-the-functions-and-the-generator-fixes-on-the-way-2026-11-23-to-2026-11-24)
- Jet Set Radio: [Step 5 again with the 3.0 tools: correct C that differed on a null pointer (2026-12-01)](evidence/jet-set-radio.md#step-5-again-with-the-30-tools-correct-c-that-differed-on-a-null-pointer-2026-12-01)
- Jet Set Radio: [Step 5: draws that failed the C on a pointer drawn as a number (2026-12-02)](evidence/jet-set-radio.md#step-5-draws-that-failed-the-c-on-a-pointer-drawn-as-a-number-2026-12-02)
- Jet Set Radio: [Step 5: a routine inside another's listed range (2026-12-03)](evidence/jet-set-radio.md#step-5-a-routine-inside-anothers-listed-range-2026-12-03)
- The SDK: [The generator's C against the library's own source (63 library functions, 2026-11-24)](evidence/sdk.md#the-generators-c-against-the-librarys-own-source-63-library-functions-2026-11-24)
- The SDK: [Four library strip walkers that differed on registers spilled around a call (Jet Set Radio, 2026-12-03)](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md#four-library-strip-walkers-that-differed-on-registers-spilled-around-a-call-jet-set-radio-2026-12-03)
- The SDK: [Two library strip streamers that store the caller's r9 (Jet Set Radio, 2026-12-03)](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md#two-library-strip-streamers-that-store-the-callers-r9-jet-set-radio-2026-12-03)
- NAOMI: [The generator on a NAOMI program (with Crazy Taxi, functions up to 128 bytes, 2026-12-08)](evidence/naomi.md#the-generator-on-a-naomi-program-with-crazy-taxi-functions-up-to-128-bytes-2026-12-08)
- NAOMI: [Stack words the caller reads back after a call (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#stack-words-the-caller-reads-back-after-a-call-with-crazy-taxi-2026-12-08)
- NAOMI: [Fixed delays that the check cannot run (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#fixed-delays-that-the-check-cannot-run-with-crazy-taxi-2026-12-08)

**Step 6: Experience-driven agentic decomp**

- Jet Set Radio: [Step 6: hand-written functions from 199 left to none, and what the checker got wrong on the way (2026-11-25)](evidence/jet-set-radio.md#step-6-hand-written-functions-from-199-left-to-none-and-what-the-checker-got-wrong-on-the-way-2026-11-25)
- Jet Set Radio: [Step 6: a game function counted as having no C form, written by hand (2026-12-03)](evidence/jet-set-radio.md#step-6-a-game-function-counted-as-having-no-c-form-written-by-hand-2026-12-03)
- NAOMI: [Functions that timed out (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#functions-that-timed-out-with-crazy-taxi-2026-12-08)

**Step 7: Code size reduction**

- Crazy Taxi: [Step 8 after the argument fix: what regenerating cost (2026-10-23)](evidence/crazy-taxi.md#step-8-after-the-argument-fix-what-regenerating-cost-2026-10-23)
- Power Stone 2: [Step 8: a C image 376 KB over the limit, and what brought it down (2026-11-23 to 2026-11-24)](evidence/power-stone-2.md#step-8-a-c-image-376-kb-over-the-limit-and-what-brought-it-down-2026-11-23-to-2026-11-24)
- Power Stone 2: [Step 8: what a day of studies and passes gave against 79 KB, and what was measured wrong (2026-11-24)](evidence/power-stone-2.md#step-8-what-a-day-of-studies-and-passes-gave-against-79-kb-and-what-was-measured-wrong-2026-11-24)
- Power Stone 2: [Step 8: fourteen passes as one stack, and hand rewrites from the repeats list (2026-11-24 to 2026-11-25)](evidence/power-stone-2.md#step-8-fourteen-passes-as-one-stack-and-hand-rewrites-from-the-repeats-list-2026-11-24-to-2026-11-25)
- Power Stone 2: [Step 8: the image fits (2026-11-25)](evidence/power-stone-2.md#step-8-the-image-fits-2026-11-25)

**Step 8: Build from C**

- Crazy Taxi: [From proven C to a build from C (2026-10-22 to 2026-10-23)](evidence/crazy-taxi.md#from-proven-c-to-a-build-from-c-2026-10-22-to-2026-10-23)
- Virtua Tennis: [Steps 8 and 9: a build with no spare room (2026-10-30)](evidence/virtua-tennis.md#steps-8-and-9-a-build-with-no-spare-room-2026-10-30)
- Power Stone 2: [Step 8: the first disc build from C of a decomp made elsewhere (2026-11-22 to 2026-11-23)](evidence/power-stone-2.md#step-8-the-first-disc-build-from-c-of-a-decomp-made-elsewhere-2026-11-22-to-2026-11-23)
- Jet Set Radio: [Step 8: the build from C refused routines that were never listed (2026-11-25 to 2026-11-26)](evidence/jet-set-radio.md#step-8-the-build-from-c-refused-routines-that-were-never-listed-2026-11-25-to-2026-11-26)
- Jet Set Radio: [Step 8: C for the added routines that called into nothing, and two entries that were no routines (2026-11-29 to 2026-11-30)](evidence/jet-set-radio.md#step-8-c-for-the-added-routines-that-called-into-nothing-and-two-entries-that-were-no-routines-2026-11-29-to-2026-11-30)
- Jet Set Radio: [Step 8: the build at 100%, compared with the last one (2026-12-03)](evidence/jet-set-radio.md#step-8-the-build-at-100-compared-with-the-last-one-2026-12-03)

**Step 9: Runtime repairs**

- Crazy Taxi: [Step 9: from a disc that fits to one that plays (2026-10-24)](evidence/crazy-taxi.md#step-9-from-a-disc-that-fits-to-one-that-plays-2026-10-24)
- Crazy Taxi: [Step 9: plays in the emulator, black screen on the console (2026-10-25)](evidence/crazy-taxi.md#step-9-plays-in-the-emulator-black-screen-on-the-console-2026-10-25)
- Virtua Tennis: [Step 9: plays in the emulator, hangs on Start on the console (2026-11-06)](evidence/virtua-tennis.md#step-9-plays-in-the-emulator-hangs-on-start-on-the-console-2026-11-06)
- Virtua Tennis: [The simulator against the console: hwverify (2026-11-22)](evidence/virtua-tennis.md#the-simulator-against-the-console-hwverify-2026-11-22)
- Virtua Tennis: [Steps 8 and 9: a build with no spare room (2026-10-30)](evidence/virtua-tennis.md#steps-8-and-9-a-build-with-no-spare-room-2026-10-30)
- Zombie Revenge: [Step 9: the game reboots after the loading screen, and how long it took to see it was not a crash (2026-11-11)](evidence/zombie-revenge.md#step-9-the-game-reboots-after-the-loading-screen-and-how-long-it-took-to-see-it-was-not-a-crash-2026-11-11)
- Zombie Revenge: [Step 9: file opens that passed nothing, through the file system's dispatchers (2026-11-15)](evidence/zombie-revenge.md#step-9-file-opens-that-passed-nothing-through-the-file-systems-dispatchers-2026-11-15)
- Power Stone: [Step 9: from a disc that restarts at boot to playable on Flycast and the Dreamcast (2026-11-21)](evidence/power-stone.md#step-9-from-a-disc-that-restarts-at-boot-to-playable-on-flycast-and-the-dreamcast-2026-11-21)
- Power Stone 2: [Step 9: from a disc that stops at the licence screen to one that plays in the emulator (2026-11-25)](evidence/power-stone-2.md#step-9-from-a-disc-that-stops-at-the-licence-screen-to-one-that-plays-in-the-emulator-2026-11-25)
- Power Stone 2: [Step 9: a library call narrowed to its wrapper's one-parameter C (2026-12-02)](evidence/power-stone-2.md#step-9-a-library-call-narrowed-to-its-wrappers-one-parameter-c-2026-12-02)
- Power Stone 2: [Step 9: a hang at fight start, from C built with `#pragma noregalloc` (2026-12-02)](evidence/power-stone-2.md#step-9-a-hang-at-fight-start-from-c-built-with-pragma-noregalloc-2026-12-02)
- Jet Set Radio: [Step 9: from a first build that quit to the BIOS at "Now Loading" to the next loading screen (2026-11-26)](evidence/jet-set-radio.md#step-9-from-a-first-build-that-quit-to-the-bios-at-now-loading-to-the-next-loading-screen-2026-11-26)
- Jet Set Radio: [Step 9: looking at a restart at a loading screen, and the debug script moved into the skill (2026-11-26)](evidence/jet-set-radio.md#step-9-looking-at-a-restart-at-a-loading-screen-and-the-debug-script-moved-into-the-skill-2026-11-26)
- Jet Set Radio: [Step 9: a restart traced to two generator bugs around a table switch (2026-11-26)](evidence/jet-set-radio.md#step-9-a-restart-traced-to-two-generator-bugs-around-a-table-switch-2026-11-26)
- Jet Set Radio: [Step 9: a hang on the title screen, from a copy the generator removed (2026-11-30)](evidence/jet-set-radio.md#step-9-a-hang-on-the-title-screen-from-a-copy-the-generator-removed-2026-11-30)
- Jet Set Radio: [Step 9: loading screen that never ends on the console, found through the serial payload (2026-12-01)](evidence/jet-set-radio.md#step-9-loading-screen-that-never-ends-on-the-console-found-through-the-serial-payload-2026-12-01)
- Jet Set Radio: [Step 9: a sound slot taken twice, from a call moved past a read of its buffer (2026-12-02)](evidence/jet-set-radio.md#step-9-a-sound-slot-taken-twice-from-a-call-moved-past-a-read-of-its-buffer-2026-12-02)

**Decomp-based project A: Native port**

- Crazy Taxi: [Decomp-based project A: a native port whose play frames lacked the world (2026-11-18)](evidence/crazy-taxi.md#decomp-based-project-a-a-native-port-whose-play-frames-lacked-the-world-2026-11-18)
- Crazy Taxi: [Decomp-based project A: the port built the Virtua Tennis way, from boot to play (2026-11-19)](evidence/crazy-taxi.md#decomp-based-project-a-the-port-built-the-virtua-tennis-way-from-boot-to-play-2026-11-19)
- Crazy Taxi: [Decomp-based project A: stalls, the save file, the pause screen and the street objects (2026-11-20)](evidence/crazy-taxi.md#decomp-based-project-a-stalls-the-save-file-the-pause-screen-and-the-street-objects-2026-11-20)
- Charge 'N Blast: [Decomp-based project A: from a black screen to the title, through the interpreter and a renderer's own register convention (2026-12-22)](evidence/charge-n-blast.md#decomp-based-project-a-from-a-black-screen-to-the-title-through-the-interpreter-and-a-renderers-own-register-convention-2026-12-22)
- Charge 'N Blast: [Decomp-based project A: a debug print that read its format from a register nobody set (2026-12-24)](evidence/charge-n-blast.md#decomp-based-project-a-a-debug-print-that-read-its-format-from-a-register-nobody-set-2026-12-24)
- Cosmic Smash: [Decomp-based project A: three runtime gaps between a build that ran to the first draw and one that drew (2026-12-27)](evidence/cosmic-smash.md#decomp-based-project-a-three-runtime-gaps-between-a-build-that-ran-to-the-first-draw-and-one-that-drew-2026-12-27)

**Decomp-based project D: Language translation**

- Boku Doraemon: [Decomp-based project D: the story script grown past its slot (2026-10-05)](evidence/boku-doraemon.md#decomp-based-project-d-the-story-script-grown-past-its-slot-2026-10-05)
- Illbleed: [Decomp-based project D: a Spanish translation target and the four jobs it needs (2026-10-13)](evidence/illbleed.md#decomp-based-project-d-a-spanish-translation-target-and-the-four-jobs-it-needs-2026-10-13)

Entries that belong to no game are under `Not tied to one game`, below.

## Crazy Taxi

File: [docs/evidence/crazy-taxi.md](evidence/crazy-taxi.md)

- [Europe, MK-51035 V1.000: the run and what it showed (2026-10-05)](evidence/crazy-taxi.md#europe-mk-51035-v1000-the-run-and-what-it-showed-2026-10-05)
- [Step 2 again: what the tools of the checker backlog list on this game (2026-12-01)](evidence/crazy-taxi.md#step-2-again-what-the-tools-of-the-checker-backlog-list-on-this-game-2026-12-01)
- [The Equivalent tier: `src/extrand.c` (2026-10-12)](evidence/crazy-taxi.md#the-equivalent-tier-srcextrandc-2026-10-12)
- [Equivalent C past 40%: where the cheap gains end (with Virtua Tennis, 2026-10-17)](evidence/crazy-taxi.md#equivalent-c-past-40-where-the-cheap-gains-end-with-virtua-tennis-2026-10-17)
- [gen_equiv reads branches and loops (2026-10-18)](evidence/crazy-taxi.md#gen_equiv-reads-branches-and-loops-2026-10-18)
- [From 50% to 62%, and Virtua Tennis 29% to 48% (2026-10-19)](evidence/crazy-taxi.md#from-50-to-62-and-virtua-tennis-29-to-48-2026-10-19)
- [How good "Equivalent" is: instruction coverage (2026-10-19)](evidence/crazy-taxi.md#how-good-equivalent-is-instruction-coverage-2026-10-19)
- [Finding functions, slow draws, hand cases (with Virtua Tennis, 2026-10-31)](evidence/crazy-taxi.md#finding-functions-slow-draws-hand-cases-with-virtua-tennis-2026-10-31)
- [Step 8 after the argument fix: what regenerating cost (2026-10-23)](evidence/crazy-taxi.md#step-8-after-the-argument-fix-what-regenerating-cost-2026-10-23)
- [From proven C to a build from C (2026-10-22 to 2026-10-23)](evidence/crazy-taxi.md#from-proven-c-to-a-build-from-c-2026-10-22-to-2026-10-23)
- [Step 9: from a disc that fits to one that plays (2026-10-24)](evidence/crazy-taxi.md#step-9-from-a-disc-that-fits-to-one-that-plays-2026-10-24)
- [Step 9: plays in the emulator, black screen on the console (2026-10-25)](evidence/crazy-taxi.md#step-9-plays-in-the-emulator-black-screen-on-the-console-2026-10-25)
- [Decomp-based project A: a native port whose play frames lacked the world (2026-11-18)](evidence/crazy-taxi.md#decomp-based-project-a-a-native-port-whose-play-frames-lacked-the-world-2026-11-18)
- [Decomp-based project A: the port built the Virtua Tennis way, from boot to play (2026-11-19)](evidence/crazy-taxi.md#decomp-based-project-a-the-port-built-the-virtua-tennis-way-from-boot-to-play-2026-11-19)
- [Decomp-based project A: stalls, the save file, the pause screen and the street objects (2026-11-20)](evidence/crazy-taxi.md#decomp-based-project-a-stalls-the-save-file-the-pause-screen-and-the-street-objects-2026-11-20)

## Virtua Tennis

File: [docs/evidence/virtua-tennis.md](evidence/virtua-tennis.md)

- [USA, MK-51054 V1.001: the run and what it showed (2026-10-12)](evidence/virtua-tennis.md#usa-mk-51054-v1001-the-run-and-what-it-showed-2026-10-12)
- [The last few percent: what blocked the remaining functions (with Zombie Revenge, 2026-10-27 to 2026-10-28)](evidence/virtua-tennis.md#the-last-few-percent-what-blocked-the-remaining-functions-with-zombie-revenge-2026-10-27-to-2026-10-28)
- [Steps 8 and 9: a build with no spare room (2026-10-30)](evidence/virtua-tennis.md#steps-8-and-9-a-build-with-no-spare-room-2026-10-30)
- [Step 9: plays in the emulator, hangs on Start on the console (2026-11-06)](evidence/virtua-tennis.md#step-9-plays-in-the-emulator-hangs-on-start-on-the-console-2026-11-06)
- [The simulator against the console: hwverify (2026-11-22)](evidence/virtua-tennis.md#the-simulator-against-the-console-hwverify-2026-11-22)

## Zombie Revenge

File: [docs/evidence/zombie-revenge.md](evidence/zombie-revenge.md)

- [Europe, MK-51038 V1.000: the run and what it showed](evidence/zombie-revenge.md#europe-mk-51038-v1000-the-run-and-what-it-showed)
- [Where the skeletons stand, and a lead (2026-11-22)](evidence/zombie-revenge.md#where-the-skeletons-stand-and-a-lead-2026-11-22)
- [Step 9: the game reboots after the loading screen, and how long it took to see it was not a crash (2026-11-11)](evidence/zombie-revenge.md#step-9-the-game-reboots-after-the-loading-screen-and-how-long-it-took-to-see-it-was-not-a-crash-2026-11-11)
- [Step 9: file opens that passed nothing, through the file system's dispatchers (2026-11-15)](evidence/zombie-revenge.md#step-9-file-opens-that-passed-nothing-through-the-file-systems-dispatchers-2026-11-15)

## Boku Doraemon

File: [docs/evidence/boku-doraemon.md](evidence/boku-doraemon.md)

- [Japan, T-41802M V1.003: the run and what it showed (2026-10-05)](evidence/boku-doraemon.md#japan-t-41802m-v1003-the-run-and-what-it-showed-2026-10-05)
- [Decomp-based project D: the story script grown past its slot (2026-10-05)](evidence/boku-doraemon.md#decomp-based-project-d-the-story-script-grown-past-its-slot-2026-10-05)

## Virtua Fighter 3tb

File: [docs/evidence/virtua-fighter-3tb.md](evidence/virtua-fighter-3tb.md)

- [US, MK-51001 V1.002: the run and what it showed (2026-10-07)](evidence/virtua-fighter-3tb.md#us-mk-51001-v1002-the-run-and-what-it-showed-2026-10-07)

## Phantasy Star Online Ver. 2

File: [docs/evidence/phantasy-star-online-ver-2.md](evidence/phantasy-star-online-ver-2.md)

- [US, MK-51193 V1.004: the run and what it showed (2026-10-07)](evidence/phantasy-star-online-ver-2.md#us-mk-51193-v1004-the-run-and-what-it-showed-2026-10-07)

## Illbleed

File: [docs/evidence/illbleed.md](evidence/illbleed.md)

- [Japan (Crazy Games), T45601M V1.003: the run and what it showed (2026-10-13)](evidence/illbleed.md#japan-crazy-games-t45601m-v1003-the-run-and-what-it-showed-2026-10-13)
- [Decomp-based project D: a Spanish translation target and the four jobs it needs (2026-10-13)](evidence/illbleed.md#decomp-based-project-d-a-spanish-translation-target-and-the-four-jobs-it-needs-2026-10-13)

## Sonic Adventure

File: [docs/evidence/sonic-adventure.md](evidence/sonic-adventure.md)

- [Europe, MK-51000 V1.003: the run and what it showed (2026-10-15)](evidence/sonic-adventure.md#europe-mk-51000-v1003-the-run-and-what-it-showed-2026-10-15)

## Power Stone

File: [docs/evidence/power-stone.md](evidence/power-stone.md)

- [Step 9: from a disc that restarts at boot to playable on Flycast and the Dreamcast (2026-11-21)](evidence/power-stone.md#step-9-from-a-disc-that-restarts-at-boot-to-playable-on-flycast-and-the-dreamcast-2026-11-21)

## Power Stone 2

File: [docs/evidence/power-stone-2.md](evidence/power-stone-2.md)

- [The `recordparts` rule: a skeleton stored in the model file (2026-11-22)](evidence/power-stone-2.md#the-recordparts-rule-a-skeleton-stored-in-the-model-file-2026-11-22)
- [Step 8: a C image 376 KB over the limit, and what brought it down (2026-11-23 to 2026-11-24)](evidence/power-stone-2.md#step-8-a-c-image-376-kb-over-the-limit-and-what-brought-it-down-2026-11-23-to-2026-11-24)
- [Step 8: what a day of studies and passes gave against 79 KB, and what was measured wrong (2026-11-24)](evidence/power-stone-2.md#step-8-what-a-day-of-studies-and-passes-gave-against-79-kb-and-what-was-measured-wrong-2026-11-24)
- [Step 8: fourteen passes as one stack, and hand rewrites from the repeats list (2026-11-24 to 2026-11-25)](evidence/power-stone-2.md#step-8-fourteen-passes-as-one-stack-and-hand-rewrites-from-the-repeats-list-2026-11-24-to-2026-11-25)
- [Step 8: the image fits (2026-11-25)](evidence/power-stone-2.md#step-8-the-image-fits-2026-11-25)
- [Step 8: the first disc build from C of a decomp made elsewhere (2026-11-22 to 2026-11-23)](evidence/power-stone-2.md#step-8-the-first-disc-build-from-c-of-a-decomp-made-elsewhere-2026-11-22-to-2026-11-23)
- [Step 9: from a disc that stops at the licence screen to one that plays in the emulator (2026-11-25)](evidence/power-stone-2.md#step-9-from-a-disc-that-stops-at-the-licence-screen-to-one-that-plays-in-the-emulator-2026-11-25)
- [Step 9: a library call narrowed to its wrapper's one-parameter C (2026-12-02)](evidence/power-stone-2.md#step-9-a-library-call-narrowed-to-its-wrappers-one-parameter-c-2026-12-02)
- [Step 9: a hang at fight start, from C built with `#pragma noregalloc` (2026-12-02)](evidence/power-stone-2.md#step-9-a-hang-at-fight-start-from-c-built-with-pragma-noregalloc-2026-12-02)

## Jet Set Radio

File: [docs/evidence/jet-set-radio.md](evidence/jet-set-radio.md)

- [Step 5: generated C from 83% to 95% of the functions, and the generator fixes on the way (2026-11-23 to 2026-11-24)](evidence/jet-set-radio.md#step-5-generated-c-from-83-to-95-of-the-functions-and-the-generator-fixes-on-the-way-2026-11-23-to-2026-11-24)
- [Step 5 again with the 3.0 tools: correct C that differed on a null pointer (2026-12-01)](evidence/jet-set-radio.md#step-5-again-with-the-30-tools-correct-c-that-differed-on-a-null-pointer-2026-12-01)
- [Step 5: draws that failed the C on a pointer drawn as a number (2026-12-02)](evidence/jet-set-radio.md#step-5-draws-that-failed-the-c-on-a-pointer-drawn-as-a-number-2026-12-02)
- [Step 5: a routine inside another's listed range (2026-12-03)](evidence/jet-set-radio.md#step-5-a-routine-inside-anothers-listed-range-2026-12-03)
- [Step 6: hand-written functions from 199 left to none, and what the checker got wrong on the way (2026-11-25)](evidence/jet-set-radio.md#step-6-hand-written-functions-from-199-left-to-none-and-what-the-checker-got-wrong-on-the-way-2026-11-25)
- [Step 6: a game function counted as having no C form, written by hand (2026-12-03)](evidence/jet-set-radio.md#step-6-a-game-function-counted-as-having-no-c-form-written-by-hand-2026-12-03)
- [Step 8: the build from C refused routines that were never listed (2026-11-25 to 2026-11-26)](evidence/jet-set-radio.md#step-8-the-build-from-c-refused-routines-that-were-never-listed-2026-11-25-to-2026-11-26)
- [Step 8: C for the added routines that called into nothing, and two entries that were no routines (2026-11-29 to 2026-11-30)](evidence/jet-set-radio.md#step-8-c-for-the-added-routines-that-called-into-nothing-and-two-entries-that-were-no-routines-2026-11-29-to-2026-11-30)
- [Step 8: the build at 100%, compared with the last one (2026-12-03)](evidence/jet-set-radio.md#step-8-the-build-at-100-compared-with-the-last-one-2026-12-03)
- [Step 9: from a first build that quit to the BIOS at "Now Loading" to the next loading screen (2026-11-26)](evidence/jet-set-radio.md#step-9-from-a-first-build-that-quit-to-the-bios-at-now-loading-to-the-next-loading-screen-2026-11-26)
- [Step 9: looking at a restart at a loading screen, and the debug script moved into the skill (2026-11-26)](evidence/jet-set-radio.md#step-9-looking-at-a-restart-at-a-loading-screen-and-the-debug-script-moved-into-the-skill-2026-11-26)
- [Step 9: a restart traced to two generator bugs around a table switch (2026-11-26)](evidence/jet-set-radio.md#step-9-a-restart-traced-to-two-generator-bugs-around-a-table-switch-2026-11-26)
- [Step 9: a hang on the title screen, from a copy the generator removed (2026-11-30)](evidence/jet-set-radio.md#step-9-a-hang-on-the-title-screen-from-a-copy-the-generator-removed-2026-11-30)
- [Step 9: loading screen that never ends on the console, found through the serial payload (2026-12-01)](evidence/jet-set-radio.md#step-9-loading-screen-that-never-ends-on-the-console-found-through-the-serial-payload-2026-12-01)
- [Step 9: a sound slot taken twice, from a call moved past a read of its buffer (2026-12-02)](evidence/jet-set-radio.md#step-9-a-sound-slot-taken-twice-from-a-call-moved-past-a-read-of-its-buffer-2026-12-02)

## Charge 'N Blast

File: [docs/evidence/charge-n-blast.md](evidence/charge-n-blast.md)

- [Decomp-based project A: from a black screen to the title, through the interpreter and a renderer's own register convention (2026-12-22)](evidence/charge-n-blast.md#decomp-based-project-a-from-a-black-screen-to-the-title-through-the-interpreter-and-a-renderers-own-register-convention-2026-12-22)
- [Decomp-based project A: a debug print that read its format from a register nobody set (2026-12-24)](evidence/charge-n-blast.md#decomp-based-project-a-a-debug-print-that-read-its-format-from-a-register-nobody-set-2026-12-24)

## Cosmic Smash

File: [docs/evidence/cosmic-smash.md](evidence/cosmic-smash.md)

- [Decomp-based project A: three runtime gaps between a build that ran to the first draw and one that drew (2026-12-27)](evidence/cosmic-smash.md#decomp-based-project-a-three-runtime-gaps-between-a-build-that-ran-to-the-first-draw-and-one-that-drew-2026-12-27)

## NAOMI

File: [docs/evidence/naomi.md](evidence/naomi.md)

- [The program out of the cart, and bogus or short entries in the function list (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#the-program-out-of-the-cart-and-bogus-or-short-entries-in-the-function-list-with-crazy-taxi-2026-12-08)
- [C carried over from Dreamcast decomps (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#c-carried-over-from-dreamcast-decomps-with-crazy-taxi-2026-12-08)
- [Carrying over again, for the functions left at the end (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#carrying-over-again-for-the-functions-left-at-the-end-with-crazy-taxi-2026-12-08)
- [The generator on a NAOMI program (with Crazy Taxi, functions up to 128 bytes, 2026-12-08)](evidence/naomi.md#the-generator-on-a-naomi-program-with-crazy-taxi-functions-up-to-128-bytes-2026-12-08)
- [Stack words the caller reads back after a call (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#stack-words-the-caller-reads-back-after-a-call-with-crazy-taxi-2026-12-08)
- [Fixed delays that the check cannot run (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#fixed-delays-that-the-check-cannot-run-with-crazy-taxi-2026-12-08)
- [Functions that timed out (with Crazy Taxi, 2026-12-08)](evidence/naomi.md#functions-that-timed-out-with-crazy-taxi-2026-12-08)
- [The last functions by hand, to 100% (with Crazy Taxi, 2026-12-09)](evidence/naomi.md#the-last-functions-by-hand-to-100-with-crazy-taxi-2026-12-09)
- [Code in a spare region of the cart (with Crazy Taxi, 2026-12-09)](evidence/naomi.md#code-in-a-spare-region-of-the-cart-with-crazy-taxi-2026-12-09)

## The SDK

File: [dc-sdk-decomp-guide, evidence/sdk.md](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md)

- [SDK headers as types (R10.1 headers, also tried on the Boku project, 2026-10-08)](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md#sdk-headers-as-types-r101-headers-also-tried-on-the-boku-project-2026-10-08)
- [The generator's C against the library's own source (63 library functions, 2026-11-24)](evidence/sdk.md#the-generators-c-against-the-librarys-own-source-63-library-functions-2026-11-24)
- [Four library strip walkers that differed on registers spilled around a call (Jet Set Radio, 2026-12-03)](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md#four-library-strip-walkers-that-differed-on-registers-spilled-around-a-call-jet-set-radio-2026-12-03)
- [Two library strip streamers that store the caller's r9 (Jet Set Radio, 2026-12-03)](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/evidence/sdk.md#two-library-strip-streamers-that-store-the-callers-r9-jet-set-radio-2026-12-03)

## Not tied to one game

### Dev kit dumps (sega-dreamcast-info.com, 11 "Set 5" Katana kits on archive.org, 2026-10-08)
- Run: 2026-10-08, three kits opened (Tower of Babel 70 MB, Rage Software 0.2 GB, Eurocom 1.4 GB)
- The disk images are the studios' project folders (NBA Hoopz, Hydro Thunder, UEFA Striker), no
  SDK install on any of them; the recovered-files archives hold the useful pieces. By design: the
  dev box's own disk holds GD-ROM emulation images (`.HCD`/`.VDS`), the SDK lives on the Windows
  host, so no dev box dump will ever carry an SDK release
- Tower of Babel: the demo's `1ST_READ` (Sep 1998) and its Hitachi link map, linked against
  `C:\KTN505` (Set 5.05, Aug 1998); the map matches the binary (the start-up stub's jump). 1,005
  code symbols -> `map_names.py` + `ExportSigs.java`: 690 signatures, the earliest table there is
  (`nw`, `kmi`/`km`, `gd`, `vms`, `mpd`, `sd`, `sy`, `kd`, `bu`). Set 5 era only: VF3tb +0
- Eurocom: `Hydro.elf` (Jul 1999, 26 MB) is the game's ELF with a 23 MB DWARF-1 `.debug` section
  and no symbol table; a 60-line DWARF-1 walk gives 2,753 named functions with addresses, all
  Eurocom's own code (the SDK libraries were linked without debug info), so it is a named
  reference for a Hydro Thunder decomp, not an SDK table. `kmtransform*.c` are VideoLogic's 1998
  KMTools sample sources
- Rage: UEFA Striker DC betas without maps, PSX source in a zip, nothing to take
- Hydro Thunder (Jul 28, 1999 prototype, Hidden Palace / archive.org, 258 MB): its `HYDRO.ELF` is
  the kit's, byte for byte, and `LOO3.R2` (a data pack) embeds the Hitachi link map of the Jul 16
  build: 3,027 code symbols, 1,032 of them library code. `sdk_scan.py` on the ELF: 18/18 library
  builds = Release 8 (Europe), and 964 of those 1,032 names are already in the R8E table; the 68
  left are Eurocom/Midway wrappers (`Bup*`, `dc*`, `SN_*`). Nothing new to hash, two things
  confirmed: `sdk_scan.py` works on an ELF, and a prototype's data files can carry the link map
- Also pulled (`~/cpc/dreamcast/prototypes/`): Crazy Taxi Dec 3 / Dec 13 1999, Jan 14 2000 (the
  untitled "Dreamcast prototype" item is the same Jan 14 build) and VF3tb Jul 27 1999: only
  `1ST_READ.BIN` on each, no ELF or map; earlier revisions of the executable. A strings diff
  against the release still paid: Dec 3 keeps a debug readout ("Beta Version DEBUG ASCII") whose
  printf labels name the cab driver's struct fields (`ManType`, `Act`, `Mode`, `ParamA`, `ParamB`,
  `Addr`, `Frm`, `isIp`), and pairing functions build to build (pools, pool addresses and `bsr`
  offsets allowed to move) shows what changed late: Jan 14 differs from the release in 58 functions
- What changed: dev kit dumps added as extra material (link maps, ELFs with debug info, source);
  a DWARF-1 reader is worth a script if a second ELF like this turns up

### The generator's C against a game's own source, read twice (98 functions, 2026-11-24)
- What was compared: a small Dreamcast game whose C source is public, compiled here with SHC 5.1 and linked with the real libraries; the
  generator run on the result; source, original listing and generated C side by side for all 98 functions. Two readings, the second by a
  reader given the material and none of the first one's conclusions. Sizes only, nothing proven; some generated functions of this scratch image
  pass the wrong arguments (a callee missing from the function list comes out as a call by address carrying leftover registers).
- Sizes: generated C 1.46 times the original under `-size` (35,546 to 51,966), 1.88 under the sample makefile's release flags. By original
  size: under 100 bytes 1.04, 100 to 500 1.19, 500 to 1,000 1.51, over 1,000 1.65. 14 functions were refused until their listed size was cut to
  the last instruction (the next function's literals sat in the pool after them).
- Both readings, the same first cause: a pointer the code steps as it writes (`p += 8; *--p = x`, the vertex macros) comes out as a fixed base
  plus a growing constant, or a new temporary per run: 7,400 of the 16,400 excess bytes; one function 7,028 to 3,180 against 2,774. The
  compiler stops folding the constant chain past a nesting depth. A game that does not draw through those macros does not have it (0 matches in
  the game this was done for).
- Declarations: the compiler hands its saved registers to `register` variables in the order declared, and in a large function a `register`
  variable nothing names still takes part: 11 such lines cost one function 1,710 bytes, and ordering by use gave 4,138 over the sample. Dropping
  `register` everywhere makes the sample worse by 1,282; in the flat form it is essential.
- The compiler has two regimes: a generated loop compiled alone was smaller than the source's form of it (488 against 550) and bloated inside
  its full function. A test on small functions says little about the large ones.
- Smaller, measured: frame words in the array 806 net (the gate that chooses the form runs before the other passes and chose wrong where
  unfolded chains hid the gain); an element's address once 132 net; code after a loop once per exit 76; a void function's carried result about
  nothing; a same-file callee 58 in one function. No gain: float literals from the pool, members against casts, an index form for tables, a
  multiply for the shift chain, constants carried through switch arms. No waste in float operations themselves: it is values and addresses
  going through memory.
- Eight text passes stacked took the sample from 1.46 to 1.13. The second reader's account of the rest: the generator names values where the
  original has registers. One variable per register live range, updated in place; `register` only for what the original kept in saved
  registers; scratch values left inside expressions; nothing declared that is not named. All of it is in the binary.
- What changed in the skill: `order_registers` and `drop_unused_locals` as last passes (`tests/test_rewrites_regorder`,
  `tests/test_rewrites_unused`). The walking pointer and the register-shaped variables are generator work not started.

### The backlog: checker soundness and shared rules (from 2026-11-29)

No entry in this section was seen on a game: no game was built or checked. Where an entry names a game's files, they were only read.

- A runtime helper was any name with a leading underscore (`equiv.py`, `casesearch.py`, `diverge.py`, the drawer, the generator's call
  reads, `classify.callee_keeps`). The `functions.txt` of seven games (Crazy Taxi, Jet Set Radio, Power Stone, Power Stone 2,
  Sonic Adventure, Virtua Tennis, Zombie Revenge) have 8 to 65 such names each, 96 different ones: 17 are the compiler's
  helpers (`_divls`, `_quick_odd_mvn`, `_bfslu` ...), 79 are not: the C library's own functions (`_fmtout`, `_in_coss`, `_power`,
  `_xtostr`, `_calcnpw` ...), start-up routines (`_INITSCT`) and game or SDK functions named with an underscore (`_njDrawModelSub`,
  `_jtActionSet`, `_pd_peripheral_error`). Power Stone has helpers only; Jet Set Radio has 10 helpers and 55 others.
  A call to one of the others ran on both sides and was compared on nothing (arity 0, 0), so a C passing it wrong arguments was Equivalent;
  the generator read every argument register for it. The helpers are now a list (`tools/common/shcruntime.py`; not checked against the
  symbols of the compiler's library): division and modulo, shifts, block copies, string compare and copy, bit fields, double
  arithmetic and conversions. Any other name is an ordinary callee (`tests/test_runtimenames`). Checked on those seven games' code
  (`classify.no_c_form` on every underscore function): none of the 79 left off the list takes a register C does not pass (the only
  remark is double-precision code, in `_fmtout`, `_xtostr`, `_xti`, `_log10`), so no helper seen in a game is missing from it. Not
  run again: callers of those functions proven before must be checked again, and their cases need answers for calls that used to run.
The next four entries describe changes whose tests use made-up code. Their accounts of the old behaviour were not verified again.

- Jump tables were read in six places, each its own way: the checker's walk (`shdis.reachable`) followed tables of 16-bit offsets only;
  the classifier's walk (`classify.reachable`) followed none, so the size checks and every classifier rule saw no arm; the generator had
  one finder for `mov.w` / `braf` and one for `mov.l @(r0,rX),r0` / `jmp @r0`, and a third copy for the liveness. A table whose entry is
  loaded into another register (`mov.l @(r0,rX),r3` / `jmp @r3`) matched none of them: the generator wrote a call through the function's
  own table, `((int (*)(int, int, int, int))(t0))(a4, a5, a6, a7)`, and the checker, mocking that call the same on both sides, passed it.
  One reader now (`shdis.switch_at`): both table forms, any register, the count from `cmp/hs` or `cmp/hi` against a constant or a pool
  word, the table ending where its first arm begins; `shdis.reachable` is the one walk, and `classify.reachable` and the generator's
  `find_switches` / `braf_targets` call it (`tests/test_switchwalk`, `tests/test_abstable`).
- The walk also keeps the address a register holds (a pool constant, a `mova`, a copy, two ORed) up to a `jmp @rN`: a jump to the
  function's own code by another mirror, a pool word or its own label ORed with `A0000000`, stays inside the function, and a register set
  again before the jump no longer counts (`tests/test_switchwalk`).
- The checker's instruction total was the listed bytes minus the words any decoded pool load pointed at, minus the `nop`s no case had
  run. The float 0.01 is the words `D70A 3C23`, and `D70A` decodes as `mov.l @(disp,pc),r7`: the code that "load" pointed at left the
  total. A `nop` in a delay slot joined the total only once a case ran it, so the total grew with the cases. The total is now the walk
  from the entry (`equiv.instruction_total`), a body before the entry walked with it, the same whatever ran (`tests/test_switchwalk`).
  Not measured on a game: every function's coverage figure can change, and the proof cache does not carry over.
- The parts map (`parts.py graph`) gave a `braf` the next instruction as its successor and a `jmp` the shared exit: the first arm of a
  jump table read as the continuation of the jump and the other arms as code nothing reaches, and every delay slot of a return or a
  jump ran on into what followed it. The jump now goes, through its delay slot, to the arms `shdis.switch_at` reads, and a return's or
  a jump's slot leads nowhere (`tests/test_parts` TestTables).

The entries below come from reading the code and from small made-up routines and C files. They show what the tools did with those, not
that a game was affected.

- A mocked call leaves r4-r7 and fr4-fr11 as they were, so a register loaded with the same value before two calls and one loaded
  before the first only compared as equal. Call records now say which argument registers were assigned since the mocked call before,
  and one the original assigned and the C did not shows `UNSET` (`tests/test_mockscramble`). Overwriting the registers instead broke
  `tests/test_fill`. A correct C may now fail where the original wrote a register for another use; not measured.
- A `bra` to another listed function counted as taking no argument, and a call to such a routine was compared on none. It is now a
  tail call (`gen_core.tail_bra`, `tests/test_bratail`).
- A `jmp @rN` to a listed function loaded from a pool word was "not known" to `entry_reads`, and a caller declaring it `(void)` was
  compared on none of its arguments. It now reads what the target reads (`gen_core.tail_jmp_known`, `tests/test_jmptail`). A table
  jump and a register loaded from memory stay unknown.
- A short function calling a leaf that writes none of r4-r7 before handing r4 on counted no argument; `entry_reads` took every call to
  destroy r4-r7; a float register set in a call's delay slot counted as incoming. Fixed (`tests/test_handon`).
- `protocheck.py` did not recognise a definition with a return type other than the basic ones, or `static`
  (`tests/test_protocheck_types`).
- `protocheck.py` did not list a short call from a file declaring the callee nowhere, or only with `...` while its definition takes a
  fixed list (`scan_undeclared`, `scan_variadic`, `tests/test_protocheck_undeclared`). `consistency.py`'s `short call` list now has
  those callers too, under its existing condition (`tests/test_consistency_undeclared`).
- `protocheck.py` did not list a short call through a cast of the callee's name, or from a file declaring it only inside a function.
  Both are listed now (`scan_cast`, `scan_undeclared`, `tests/test_protocheck_undeclared`); a complete cast call is not
  (`tests/test_protocheck`), and an empty `()` declaration is still left alone.
- The drawer's values did not include `case` labels (read in the code; no switch it missed was produced). Labels are drawn now
  (`gen_drv.compared_values`, `tests/test_drawcases_switch`).
- Power Stone 2, one source file read before and after its fix (commit `022405a`): the C loaded the word a call pushes as a statement of
  its own (`*(volatile int *)0xC309BDC;`) and called `FUN_0c187cac` without it. `protocheck.py` lists this now (`scan_discarded`,
  `tests/test_protocheck_discarded`): on the file before the fix it lists 10 calls in FUN_0c0122e4, FUN_0c012cb8 and FUN_0c013848, on the
  file after it none. A device read in the same place would be listed too.
- Callers short of a stack word or a float, or of a register the original does not write, were on no list of `consistency.py`. Every
  caller `protocheck.py` finds short is now printed (`short, listed:`), never dropped and not counted as out of step, since some are
  harmless (`tests/test_consistency_listed`). Made-up files only; how many a game lists was not measured.
- A mocked call answered fr0 with one of 0.5, 1.0, 2.5, -3.0, 100.0 or 0.1 (read in the drawer's code). It now also answers each float
  the function's text writes and the float on either side of it, taken on the bits (`gen_drv.float_answers`,
  `tests/test_drawcases_floatedges`; the drawer tests pass). A threshold computed at run time is not in the text. Not run on a game.
- In a function with a loop the drawer dropped every constant above 0x100 but those just below zero, one tested with `==` too (read in
  the drawer's code). Constants used with `==`, `!=` and `case` are kept with one past each side; `<` and `>` ones are still dropped
  (`gen_drv.loop_values`, `tests/test_drawcases_loopconsts`; the drawer tests pass). A loop ending on `!=` can now run longer. Not run
  on a game.
- The generated switch over a jump table is on the scaled position (`case 0:`, `case 2:`; read in the generator's code), so its labels
  are not the values the function switches on, and only the number subtracted before the table reached the drawer. The values are now
  read from the original, from the bounds check's count and what is added before it, with one past each side
  (`gen_drv.selector_values`, `tests/test_drawcases_selector`; synthetic code). Not run on a game.
- A mocked call's fill through a pointer into the caller's frame had the case's length, whatever the object. The simulator now stops it
  where the callee's own run (on a copy of memory) stops writing, when that run returns and wrote there; otherwise the fill is whole
  (`tests/test_fillextent`; synthetic code).
- Every fourth candidate case of a function reading tables now gives each slot a list that ends in 0, -1 or a value tested for equality
  (`gen_drv.list_pokes`, `tests/test_drawcases_lists`). Neither was run on a game.
- The searches only `missed_funcs.py` had (pointers into gaps and bodies, prologues and tiny leaves in gaps, addresses the C names) are
  in `boundaries.gap_candidates`; `missed_funcs.py` prints them from there (same output on a made-up program) and
  `boundaries.py --discover --gaps` adds them (`tests/test_boundaries_gaps`). On that program `--discover` alone missed four of six
  placed routines. Not run on a game.
- The build's unlisted-routine check did not count an address kept in a local and handed on afterwards (`t5 = 0xC057824; f(t5);`). A
  local that is later a call's argument, stored to memory or returned before being set again counts now, read in the order of the text
  (`mbuild.passed_values`, `tests/test_handed_local`). A callback loaded only in a jump-table arm was already found by
  `boundaries.py --discover --values` (`tests/test_boundaries_arm`). Made-up code only; no game was built.
- Unlisted routines: `boundaries.py --discover --apply` repeats until a round adds nothing; `consistency.py` prints `D` entries that
  listed code branches or jumps to, that the C calls by address, or that it hands on and that decode as a routine
  (`tests/test_rounds_dentry`). Running the discovery after each generation is an instruction to the agent (`SKILL.md`, the project's
  `AGENTS.md`), not part of any tool. Made-up code only; not run on a game.
- C that calls a value it reads from inside its own function (a jump table taken for a table of functions) passed the check, the call
  being answered the same on both sides. `equiv.py` now fails it and `consistency.py` lists it (generated C also under `stale size`,
  which `--fix` drops) (`consistency.calls_own_table`, `tests/test_owntable`). Read from the C's text; the checker's path was not run
  with the compiler. Not run on a game.
- The checker compared the register the C declares, so a definition declared `float` whose original returns in r0, or the other way
  round, passed when both sides left the declared register alone. It now compares the original's register for the definitions
  `retcheck.py` refuses (`equiv.original_results`, `tests/test_resultreg`). A `void` definition whose original returns a result that
  another C file uses now fails (`equiv.void_but_used`, the condition `retcheck.py` warns on); a caller that is still assembly is not
  seen. Made-up code only; not run on a game.
- `ocbi`, `ocbp` and `ocbwb` ran as no-ops, so a C that left one out passed (the Step 5 entry on Jet Set Radio notes its four cache
  routines were not observed). The simulator records them and the checker compares each operation and its 32-byte line, in order among
  themselves, not against device or memory accesses (`tests/test_cacheops`). Made-up code only; the routines of that entry were not
  checked again.
- A generator fix reaches no function already written (the Decomp-based project A entry on Crazy Taxi's `nlFloor`: generated before the fix, never
  written again). `tools/9-runtime/survey.py` lists what the generator writes otherwise, read-only (`tests/test_survey`); it takes the
  place of `regenone.py`, which also wrote the text into the file. Made-up code and a stand-in compiler only: not run with the compiler
  or on a game, its time not measured, and it cannot tell a generator change from a size pass or an edit.
- A frame record reached through a pointer kept in another one was compared only when it happened to lie above the record passed.
  The simulator now follows those pointers, up to four deep, and the checker compares what the callee reads there by the way to it,
  not the place in the frame (`tests/test_reach_nested`). Made-up code only; not run on a game.
- A float literal one bit off the original's constant (`3.6f` for `1.2f * 3.0f`) passes when no case shows it. The checker now warns
  on a passing function, also with `-q` (`equiv.near_floats`, `tests/test_floatonebit`). It does not fail. Made-up code only; not run
  on a game, so how often it warns on right C is not known.
- Entries, each on made-up programs; none run on a game:
  - a routine that saves pr, found behind a table of addresses, was refused as "a case of the jump" and never added; the plan now
    takes it (`boundaries.saves_pr`, `tests/test_boundaries_tablefuncs`). A target that saves no pr is still a case;
  - `checksizes.py` reports an entry that is, or holds, a case of another entry's table, and `--hidden` a routine behind a table
    inside the entry (`tests/test_checksizes_tables`);
  - a short entry running on into a listed function that something else reaches was "no rts in the body", and `--merge` took the
    two as one. It is a second entry point: said, not counted, not merged (`tests/test_checksizes_secondentry`). A data word that
    happens to hold the address counts as a caller;
  - `rawcalls.py` prints C that calls a listed function by its address (`tests/test_rawcalls_listed`). That such a call does harm
    was not shown: the build links the address to the function;
  - a function named like a runtime routine is left by the generator and counted with the functions that have no C form
    (`tests/test_runtime_defs`). The compiler's refusal of such a definition (error 2020) was not reproduced here;
  - a pool constant pointing at a routine in a gap or inside another entry was already listed (`tests/test_boundaries_poolprologue`).
- A table of pointers listed as a function was counted with the functions that have no C form (its words decode as code reading
  registers nothing set), so it was on no list. An entry with no C form that also branches to a place where no function is, is now
  left out of the report's table and listed by `remaining.py` for cleanup (`classify.likely_not_function`, `tests/test_notfunction`).
  The bytes of two such tables were copied from Crazy Taxi into the test; the tools were not run on a game. A table with no word that
  decodes as a branch is not caught.
- A call to a thunk that jumps through a table (the class of the file-system trampolines on Crazy Taxi, Virtua Tennis, Zombie Revenge and
  Jet Set Radio) was compared on its C definition, `(void)`: on nothing. It is now compared on the argument registers the original
  wrote for the call and did not read back before it (`gen_core.unresolved_thunk`, `gen_core.passed_unread`, `equiv.thunk_args`,
  `tests/test_thunkargs`). A value the caller read itself may be a scratch value and is left alone, so a dropped argument the caller
  also used is missed. A routine with a body of its own that calls through a pointer is compared as before. Made-up code only; not run
  on a game.
- The project's `AGENTS.md` now has `remaining.py` run after every generation, with the discovery and `rawcalls.py`: its last list is
  the entries that are likely no functions.
- The generator wrote a trampoline that jumps through a table as `(void)`, calling its target with nothing: its callers passed their
  arguments (fixed earlier) and the trampoline dropped them, the class fixed by hand on Zombie Revenge's dispatchers. It now reads such
  a routine in its pass-through form, taking r4-r7 and passing them on (`gen_core.run`, `tests/test_gen_tablethunk`). Floats are not
  passed on, and a trampoline that takes its table from r14 stays a function with no C form. The generated text only: not compiled,
  not proven, not run on a game.
- The checker printed how many of a function's instructions its cases ran, not which: wrong C passed in the part never run (the
  entries on `nlFloor`, on the title-screen hang and on Power Stone 2's case files). It now prints the original's addresses no case
  ran, as ranges, under the function's line and in `docs/equivalent.md` (`equiv.unrun_text`, `tests/test_unrun`). No verdict changes.
  Made-up code only; not run on a game.
- The generator wrote a float product inside the sum or difference it feeds, `f6 + (f4 * f5)`: the reader kept the product apart
  (`tests/test_faddsep`, after Zombie Revenge's one-bit differences) and the pass that folds a temporary used once put it back. That
  pass now leaves it (`gen_drv.inline_single`, `tests/test_gen_fproductsum`); the `use` line of `tests/test_fmulchain`, a control
  written before the fused operation was known, says so now. The generated text only: nothing was compiled, so that the compiler
  fuses the one expression is taken from the earlier entry, and the size cost of the extra temporary is not known.
  Looked for on six made-up shapes after it and not found: the generator regrouping a chain of sums, or moving a product out of the
  branches that compute it. A product computed once before a branch is written again in each arm, with the same operands.
- A trampoline to a routine that takes the address of its stack words (a variadic print) was written `int thunk(int a4) { return
  callee(a4); }`: its callers pass the pushed words (the Power Stone 2 fixes), and the trampoline dropped them. C cannot hand on a
  variable list of stack words, so such a trampoline now has no C form and the generator leaves it (`classify.variadic_trampoline`,
  `gen_core.run`, `tests/test_variadic_thunk`). No game record of this shape was found; made-up code only. Nothing was found behind
  "callees reading the caller's saved state".
- A mocked call's fill through a pointer into the caller's frame could reach the registers the caller saved on entry: with a smaller
  local in the compiled C, right under its saved return address, the C "crashed" and a correct function differed (the shape of
  Power Stone 2's 32-byte answer into a 12-byte vector). The fill now stops before the first saved register above the pointer, on
  both sides (`sh4sim.py`, `tests/test_fillsaved`). Made-up code only; not run on a game.
- Three readers still took a pool load from any word of a function, a constant after its return included: `sdk_identical.py` (it
  named two more words as filled in by the linker and left them out of the comparison with the library), `checksizes.py --inner`
  (the "loaded" word as an address handed on) and `classify.py`'s search back from a call for its register. They read reached
  instructions only now (`tests/test_poolreach`). The build's tools already did. Left as they are: the two that read bytes where no
  walk exists (unlisted gaps, seeding before a function list). Made-up code only; not run on a game.

### 3.1: the fixes before the release (2026-12-08)

- What a callee takes was read from its listing in a straight line, pool words included. A constant in a pool the code branches over
  can decode as an instruction: one that reads r1 as it came in is the mark of a routine that saves the caller's registers, which
  counts only its buffer. Jet Set Radio's cache-discard routine reads r4 and r5 and counted no arguments for that reason, so its
  caller, the loader of the console's loading-screen stop, was written with none (the Step 9 entry of 2026-12-01). The scan reads
  only the instructions the code reaches (`gen_core._reached_lines`, `tests/test_arity_poolwords`). On Jet Set Radio's 7,265
  functions the count changes for 63, and for 29 of them it goes from none to some. C written before is as it was: nothing was
  generated again.
- A wrapper that hands an argument register on untouched sets nothing for the call, on either side, so the call was compared on
  nothing and a C declared with fewer parameters passed (Jet Set Radio's record getters written `(void)`, the Step 9 entry of
  2026-11-26). At a call with no mocked call before it, a register neither side set that the callee's code reads for certain is
  the function's own argument, and its C needs a parameter for it (`equiv.passed_on`, `tests/test_equiv_passedon`). Made-up code
  only: which proven functions fail it was not measured, and a proof stands until the function is checked again.
- The walk's fix for a branch that lands on a delay slot had no test of its own (`tests/test_walk_delayslot`, seen to fail on a copy
  of `shdis.py` without the fix).
- `remaining.py` asked "is this entry likely no function" with only the functions still to do as the places a function is, so a
  routine with no C form that branches to a function already proven was listed for removal; `progress.py` asked with every listed
  function and did not list it. Both ask the same way now (`tests/test_remaining_donetarget`).
