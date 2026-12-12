# Step 5: script-generated decomp

Step 5 writes C by script: the SDK's own library source where it reproduces the bytes, then generated C checked against the original in the simulator, then more cases for what the first ones missed.

## Tools

| tool | what it does |
|---|---|
| [audit_equivalent.py](audit_equivalent.py) | Every function tests/equivalent.txt calls Equivalent must have C behind it. |
| [classify.py](classify.py) | Which functions can have Equivalent C written for them (tools/sim/equiv.py), and which not. |
| [diverge.py](diverge.py) | Why the generated C of one function differs from the original. |
| [gen_equiv/](gen_equiv) | Writes Equivalent C for the functions that need no thinking, and checks each against the original. |
| [overreads.py](overreads.py) | Which Equivalent C reads memory the original does not: reruns the cases with junk in unused RAM and reports the functions that now differ. |
| [remaining.py](remaining.py) | Every function that is not done yet, by its current state and the cause it shares with others. |
| [sdk_source.py](sdk_source.py) | Library functions the SDK's own source reproduces; the source files that reproduce whole are written as C units a build can take (`sdk-source/units/`). |
| [sdk_place.py](sdk_place.py) | The SDK's C in its library's folder: `sdk/<library>/`, out of the game's `src/`; `--fix` moves a one-library file whole and splits a mixed one by function; the generator and `handcase.py` write there through `where()`; `--check` and `--leaks` are the pre-commit hook's. |
| [rawcalls.py](rawcalls.py) | C that calls original code by a raw address no function in `functions.txt` starts at: it passes `equiv.py` but a build from C has nothing to call; a ratchet list that only shrinks. |
| [srcmap.py](srcmap.py) | The original source files of the executable, from the code alone: runs of functions tied by shared literal pools, `bsr` and branches (cells), written to `state/srcmap.tsv`. |
| [status.py](status.py) | What is running in this repo right now, and where to follow it. |
| [watch.py](watch.py) | One line of progress with an estimate per running generator run, every few minutes, and a result line when all are done. |

## How the step works

**The order.** The SDK's own source first ([sdk_source.py](sdk_source.py)): a library function its source reproduces needs no
generated C. Then the generator ([gen_equiv/](gen_equiv)) over everything else, and then more cases for what the first ones
missed. [classify.py](classify.py) says beforehand which functions can have C at all, and [remaining.py](remaining.py) says
afterwards where each function that is not done stands.

**The generator.** `python3 tools/5-generated/gen_equiv [max size]` writes C and test cases and keeps only the functions
`tools/sim/equiv.py` calls Equivalent, in `src/gen_<letter>.c` and `tests/gen_<letter>/`. How it reads a function (three
readings, each tried when the one before cannot write it) and how it draws the cases (random, grown by coverage, directed):
[the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md#step-5-script-generated-decomp).

**A run** goes once over every function up to the size limit (`[max size]`, 200 bytes when none is given) that has no C yet,
prints a progress line every 25 functions and a `drawn` line per function, and checks and writes the passing functions batch
by batch as it goes. [status.py](status.py) says what is running and [watch.py](watch.py) follows it. `--direct NAME ...` aims new cases at the
branches the named functions' cases never flip; `--retest` draws again for functions already generated.

**Writing functions again.** `python3 tools/5-generated/gen_equiv --regen <name> ...` writes functions again whose generated C exists, after a generator
fix: the old C, cases and `tests/equivalent.txt` line are taken out (kept in `state/regen/`), the run picks the functions as
having no C, and whatever the run does not prove gets its old C back, also when the run is stopped. Hand-written C and C
marked `manual` are skipped.

**After the run.** [diverge.py](diverge.py) says why one function's generated C differs; [overreads.py](overreads.py) reruns
the cases with junk in unused RAM; [audit_equivalent.py](audit_equivalent.py) and [rawcalls.py](rawcalls.py) check what the
run recorded.

## Files it reads and writes

- `state/results.jsonl` (`tools/common/ledger.py`) records every outcome; a case set is archived before it is replaced.
- `state/kept/<function>.json` keeps the C, the cases and the first difference of everything that reached the check and did
  not pass. `gen_equiv --recheck [--rebuild]` checks it again in seconds after a fix to the checker or the C writer, with no
  new draw; cases are reused only while the draw is the version that made them.
- Named runs (`--run NAME --jobs N`) have their own log and report and take turns on `state/.gen.lock` for the shared steps.
  Results are checked and written in **byte batches** (`GEN_BATCH`, default 8000 bytes of original code), biggest functions
  first, so one slow function never holds the rest back and an interrupted run loses only the draws in flight. The log has one
  line per function with its bytes and seconds. `GEN_TIME_FACTOR` gives a slow machine more time. A draw that times out is usually CPU time, not load: the run prints at
  its end a second pass for exactly those functions (`GEN_TIME_FACTOR=8`, one job, smallest first); a function the original
  never finishes on is not in it.
- `tools/common/consistency.py [--fix]` reports and repairs C defined twice, cases without C, C without a recorded pass: what
  overlapping runs leave behind.
