# Step 6: agentic decomp

Step 6 takes what the scripts leave: an agent works one function at a time, writing C and cases until each is checked Equivalent.

## Tools

### Scripts

| tool | what it does |
|---|---|
| [codeaddr.py](codeaddr.py) | Addresses of the game's own functions written as numbers in the C become the functions' names. |
| [gdbsnap.py](gdbsnap.py) | RAM snapshots of the running game over Flycast's GDB server, timelines, and what changed between two snapshots. |
| [frametest.py](frametest.py) | The C against the original on a real RAM snapshot of the game (the display lists, memory, results): finds a missing stack word or a wrong argument the cases cannot. |
| [live.py](live.py) | Check names against the running game (optional): RetroArch with the Flycast core, driven over its network ports, nothing typed into the emulator's window. |
| [handcase.py](handcase.py) | Prove a function on cases written by hand, with the C the generator writes. |
| [fuzzcases.py](fuzzcases.py) | Grow a function's cases by coverage-guided mutation of the original's inputs (the original runs only). |
| [poolconst.py](poolconst.py) | Turn the C's reads of the original code's literal pools into constants. |
| [poollist.py](poollist.py) | What a function's literal pool holds, and which of it still has no name. |
| [unpoke_code.py](unpoke_code.py) | Take the code out of what a test case may change. |
| [parts.py](parts.py) | An outlier function in parts: `map` cuts it along its dominator tree, `read` has the generator read each part in a scratch copy (state/parts/). |
| [casesearch.py](casesearch.py) | Hand cases for a function the random draw cannot cover. |

### Prompts

Work to hand to an agent, with its placeholders filled in; each carries the rules it needs.

| prompt | what it hands over |
|---|---|
| [PROMPT_parts.md](PROMPT_parts.md) | Write and prove an outlier function in parts: map, read, join by hand, prove. |
| [PROMPT_prove.md](PROMPT_prove.md) | Prove one function: read the original, check the C, raise its coverage with the tools above, explain a DIFFERS. |

## How the step works

One function at a time: read the original, write C, write cases that reach its branches, check, and keep it when
`tools/sim/equiv.py` calls it Equivalent. The tools here are what that loop needs beyond the generator's.

- **Cases.** [handcase.py](handcase.py) proves a function on cases written by hand. [fuzzcases.py](fuzzcases.py) grows a
  function's cases by mutating the original's inputs toward new coverage. [casesearch.py](casesearch.py) makes cases for a
  function the random draw cannot cover.
- **Literal pools.** [poollist.py](poollist.py) says what a function's pool holds; [poolconst.py](poolconst.py) and
  [codeaddr.py](codeaddr.py) turn reads of the original's pools and addresses of its functions into constants and names, so
  the C does not depend on where the original code sits. [unpoke_code.py](unpoke_code.py) takes the code out of what a case
  may change.
- **Outliers.** [parts.py](parts.py) cuts a function too big for one reading along its dominator tree, has the generator read
  each part, and leaves the join to be written by hand.
- **Live data.** [gdbsnap.py](gdbsnap.py) takes RAM snapshots of regions of the running game and says what changed between
  two. [frametest.py](frametest.py) checks the C against the original on a full snapshot, registers and RAM, as
  `tools/9-runtime/flycast_gdb.py snap` writes it. [live.py](live.py) checks names against the running game.

## More

The pockets the work comes in, how the C is written and what live data is for: [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md#step-6-agentic-decomp).
