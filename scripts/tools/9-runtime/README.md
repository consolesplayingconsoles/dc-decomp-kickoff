# Step 9: runtime repairs

| tool | what it does |
|---|---|
| [flycast_gdb.py](flycast_gdb.py) | The running game over Flycast's GDB server: wait for it, sample it, the states before it resets, which code ran first and last, calls counted, memory read, written and dumped. |

## Which emulator

Say which one a run used.

- **Stock build**: upstream Flycast built with `-DENABLE_GDB_SERVER=ON`. Everything on this page is about it unless it says otherwise.
- **Our fork**, `github.com/consolesplayingconsoles/flycast-debug`: what it adds does not exist in a stock build. Its additions are
  listed here and nowhere else:
  - A jump to address 0 from main RAM stops there, with registers and call stack, before the boot ROM runs.
  - `monitor limit <address> <value>` (hex) stops once, as soon as the word at the address is over the value; `monitor limit`
    clears it. The `limit` command of the script uses it.

## What the debugger offers

Read its source (`core/debug/gdb_server.cpp`), not only what the script does.

- It keeps a call stack (`monitor stack`; `trail ... --stack` keeps it with every state): take callers from it, not from stack words.
- With the debugger on it runs its interpreter. Single step and range step run only the CPU, with no timers, interrupts or graphics:
  they cannot run the game to a fault.
- A reset clears the registers and the call stack: read them before it.

## Before suspecting a function

- Check it is built from C: in `build/mbuild/game.map`, `ENT` is compiled C and `DAT` is moved original code.
- Run the control: the original executable booted the way the build boots its own (`8-build/disc_patch.py <gdi> <out>
  <the file the build writes>=1ST_READ.BIN`). If it passes where the build stops, the fault is in what the build produces.
- Compare on real memory before made-up cases: `snaps` on the control, then original and C on a case with `"dump"`, `"regs"`,
  `"gbr"` and `"real"`. Believe a difference only if the callee reads what differs; a function that calls itself differs falsely.

## Running it

- `trail ... --after <s>` runs at full speed to the moment first. Samples closer than 0.02 s may not let the game advance: check
  the program counter moves.
- Stop a run at the fault (`--vbr`), and check early that its log still grows.

