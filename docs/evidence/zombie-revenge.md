# Zombie Revenge

The entries for this game, filed by step. The index and the rules are in [docs/evidence.md](../evidence.md).

## Steps 1 to 4: the kickoff run

### Europe, MK-51038 V1.000: the run and what it showed
- Run: skill `unstable` (`KICKOFF`); `status.txt` ticks builds from C, boots to menu, playable, stable
- Executable: 10299711 bytes, linked at 0C010000
- Functions: 5848, of which 5197 can be C and 160 have no C form; all 5197 are Equivalent C, total test coverage 68.5%
- Build: the movable build from the C (`make c`) plays
- What broke or surprised: "The last few percent" (with Virtua Tennis) and "Step 9 on Zombie Revenge", below

## Step 3: Asset mapping

### Where the skeletons stand, and a lead (2026-11-22)
Stopped after a first pass, not solved. What is known, so the next pass starts from it:
- Motions are the one entry of `MOT.AFS` (5,142,579 bytes at `0x80000`), the game's archive table calling it 319 entries (`0x013F0001`). The data is not compressed (zlib 60%) and reads as small signed 16-bit values (`0xC000` = -90 degrees): keyframed joint angles, no header or tag.
- No index was found for the 319 motions: not in the rest of the AFS (empty outside the one entry), and not in the executable (no ascending 319-entry offset table ending near the file size, no window of 319 sizes adding up to it).
- The lead: the executable's motion debug screen (`MOTION MAIN`, `MOTION SUB`, `KANSETSU`, `ANGLE X/Y/Z`, code around `0x0C0C1714` to `0x0C0C1C4C`, strings around `0x0C1E3B80`) reads a character record: the selected joint at +0x90, a joint array at +0x84. Its loader of the motion data and the character's bone tree are in the code that fills those fields. Reading that player is the way to the skeleton; a data-only search (tables, sizes, entropy) has been tried and gave nothing.
- The characters' parts are separate models in `POL.AFS` (entry 81 holds the playable characters); no bone tree is known for them.

## Step 9: Runtime repairs

### Step 9: the game reboots after the loading screen, and how long it took to see it was not a crash (2026-11-11)
- Symptom: after player selection and the intro video the game shows loading, then the console restarts from the BIOS and boots the
  disc again, in a loop. Movable build from C, 3,595 C functions. The previous session did eight builds and kept no record.
- **It is not a crash.** Flycast prints its own log to stdout when it is started from a terminal instead of `open`:
  `"$APP/Contents/MacOS/Flycast" -config config:Debug.GDBEnabled=no <gdi> > flycast.out 2>&1`, nothing attached, nothing slowed. At the
  reboot it printed `SB/HOLLY: System reset requested` (hw/holly/sb.cpp). A CPU fault with SR.BL set would print `Fatal: SH4 exception
  when blocked`; it never did. So the console was told to reset, by the game's own code.
- The code path (read from the original and the C, not yet seen running): the load wait `FUN_0c0cbe74` (`ADXF_OpenAfs`,
  `ADXF_ReadNw32`, then polls `FUN_0c0cbf40` = `ADXF_GetStat`) calls `FUN_0c0e40ec(0,0x100A0,0)` and `FUN_0c010a30` when the status is
  4 (read error). `FUN_0c010a30` is the shutdown routine (`syCfgExit`, `gdFsFinish`, `syRtcFinish`, `pdExitPeripheral`, `syHwFinish`),
  ending in `syBtExit`, which jumps through the BIOS vector at 8C0000E0 with r4 = 1 or 3. The last samples before every reset were in
  `FUN_0c0cbf40`, with the handle valid and its status byte 2 (reading). The question that remains is why the read of that AFS file
  ends in an error on this disc. Not checked yet: the disc image (the new executable is 170,181 bytes bigger than the original, so
  `disc_patch.py` moves it into free sectors and repoints its directory entry; whether anything reads those sectors by position).
- Leads that cost time and were wrong, so nobody repeats them: a stack-argument mismatch in `kmiFBControl` (it is in the kept SDK,
  never built); built C writing to fixed addresses the relocated SDK now occupies (the build rewrites those literals to symbols,
  `A_0C23EB08` = 0C2685E8, a +0x29AE0 shift; the dump I read at the old addresses held code bytes, which proved nothing); a null
  ADXF handle (it is valid); `trapa #16` in `FUN_0c0cbf40` (no breakpoint on the exception vector ever hit).
- What the GDB server cannot do, learned the hard way: (1) a sampler that stops the CPU to read it makes the game crawl (8
  samples a second, the intro video "plays" frozen); (2) a RAM snapshot taken after the reset shows a machine the BIOS has already
  cleared; (3) Flycast keeps a client's breakpoints after the client dies, so the next hit stops the CPU with nobody to resume it (black
  screen); (4) killing a client between a stop and the continue leaves the CPU halted; (5) the reset itself is invisible to
  breakpoints that sit on the exception vector, `trapa` or `A0000000`. None of these would have been needed had the emulator's own log
  been read first.
- -> the skill: Step 9 should say: when the console restarts instead of hanging, run the emulator from a terminal with the debugger off
  and read its log before placing any breakpoint; a `System reset requested` line means the game asked for it, so look for `syBtExit`
  callers (`FUN_0c010a30` here) and the condition that reaches them, instead of looking for a fault.
- Found by looking for what the movable build does to the code rather than at the C (2026-11-11): `vmsfs_c_fiber7` (`mov #7,r4`, then the
  routine it sets up) is built as `mov #7,r4` + 32 zero bytes, 32 bytes before `vmsfs_c_dispatch`; the same class as the
  `adxf_purge_all` / `vmsfs_c_fiber7` entry above, still open then. Fixed in `movecheck.groups()` (scripts/tools/1-2-baseline): a function
  that ends without an rts/jmp/bra before its delay slot, or on a branch whose slot is the next piece's first word, stays with the next
  piece (a pool word at its end is skipped). Test `tests/movecheck`: fails on the old code, passes on the new; the four game repos carry
  the same file. NOT known to be the cause of the reboot above: no build has been made with it. A scan of the other copied functions
  found 40 that fall into a neighbour; the two checked by hand in the loading code (`FUN_0c0c82dc`, `FUN_0c0cc3c8`) are C-built tail jumps
  and were fine.
- **The likely cause, found statically (2026-11-11, not yet confirmed by a build):** the game's own heap runs from its header at
  0C52315C up to an end address kept as a plain word at 0C20B184, inside the C library's `FUN_0c20ad7c` (one 3,504-byte function:
  its literal area). Nothing in that function loads the word; the allocator (`FUN_0c0e2400`) loads its address from a pool. So
  `pointers.py` never made it a candidate, the split wrote it as two halfwords (`H'315C H'0C94`), and the movable build copied it
  unchanged: the heap start moved with the data (+0x29AE0, to 0C54CC3C), its end stayed at 0C94315C, and the heap is 170 KB
  smaller than the original. The chain that fits every observation: after player selection `FUN_0c0a5ac4` allocates 0x5020 bytes,
  the allocator fails ("memory allocation error !!" to the debug console), the buffer pointer at 0C249908 becomes (0 + 31) & -32
  = 0, the character file (0x13D or 0x13E, partition 1) is read to address 0, the drive errors, the file system reports -23 (a
  command answer -29 in state 6, `FUN_0c20f2c4`), the game's error callback `FUN_0c0cedda` calls the shutdown, and the console
  resets ("System reset requested"). Every pre-crash snapshot shows 0C249908 = 0.
- -> the skill: `pointers.py` rule `dataref`: a word inside a listed function whose address other code loads from a pool, holding a
  4-aligned address in the image, is an address. On Zombie Revenge it changes 3 decisions (this word and two self-pointing words at
  0C10BC48 and 0C10DB4C, stale in the same way); on Crazy Taxi and Virtua Tennis none. Test `tests/pointers`: fails on the old code.
  Lesson: the checks that came out clean compared the build with the original only for words some instruction loads; a data
  word inside a "function" that is only read by address was invisible to all of them.

### Step 9: file opens that passed nothing, through the file system's dispatchers (2026-11-15)
- The file-system layer opens files, reads sizes, changes directory and so on through seven small dispatchers (`FUN_0c210336` to
  `0c21045c`), each jumping through the table at `*(0C2393D0)` and passing r4-r7 on untouched. Never reading those registers
  themselves, they were counted as taking no arguments: their C passed nothing on and every C caller dropped its arguments (the file
  name, the 0, the info buffer, the sector range). ADX voice and music streams never opened.
- Fixed from the table's side: each offset names a driver function (`gdFs...G`) whose parameters say what every call passes. The five
  dispatchers that carry arguments take `a4`-`a7` and forward them, as the original's `jmp` does; the two ADX file opens and the
  program loader pass `(name, 0)`, `ADXSTM_OpenRange` its three, the three ADXSTM info reads `(a4, &info)`, `gdFsChangeDir`
  `(name, 0)`, and the disc-error handler is installed with the original's address. All Equivalent; the streams open.
