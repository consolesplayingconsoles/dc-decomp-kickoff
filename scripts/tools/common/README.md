# Tools many steps share

Used by three steps or more, so no single step owns them.

## Tools

| tool | what it does |
|---|---|
| [layout.py](layout.py) | The executable's layout, for the tools that need it: `layout.txt` in the repo, one region per line. |
| [compiler_scan.py](compiler_scan.py) | Which compiler built a part of the game, for the tools that compile: `compiler_scan.txt` in the repo, address ranges and hints. |
| [consistency.py](consistency.py) | Every function with C in src/ has its cases where the check looks for them and a recorded outcome. Try it (`--fix`) when: After several runs overlapped, or before a commit. It is expensive: it needs the operator's approval each time. Measure: C defined twice, cases without C, C without a recorded pass, a call without an argument the original sets (`short call`). |
| [shcruntime.py](shcruntime.py) | The compiler's runtime helpers by name (a leading underscore alone does not make one). Not checked against the compiler's library. |
| [heartbeat.py](heartbeat.py) | The phase and item a long scan is on, printed to stderr every few seconds (used by consistency.py and protocheck.py). |
| [ledger.py](ledger.py) | Nothing the tools learn about a function is thrown away. |
| [boundaries.py](boundaries.py) | Function boundaries from reachability: which code addresses are functions of their own (a branch to another listed function is a tail jump). |
| [fcmp.py](fcmp.py) | Compare a C unit with the game function by function, instruction by instruction (`--score` for the permuter). |
| [rename.py](rename.py) | Rename functions (and globals) everywhere in the repo at once. |
| [docker_check.sh](docker_check.sh) | Checks Docker is installed and running, and whether Ghidra steps run one at a time (sourced by build.sh) |

## How they are used

These tools belong to no single step: more than one step's tools, the simulator or the build scripts call them, or they are
run by hand (`rename.py`, `fcmp.py`).
