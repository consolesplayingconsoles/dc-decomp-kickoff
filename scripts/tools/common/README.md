# Tools many steps share

Used by three steps or more, so no single step owns them.

## Tools

| tool | what it does |
|---|---|
| [layout.py](layout.py) | The executable's layout, for the tools that need it: `layout.txt` in the repo, one region per line. |
| [compiler_scan.py](compiler_scan.py) | Which compiler built a part of the game, for the tools that compile: `compiler_scan.txt` in the repo, address ranges, the repo's defaults and hints. |
| [cw_object.py](cw_object.py) | CodeWarrior's object as Hitachi assembly source, which `asmsh` assembles and the link takes like any other. |
| [cw_builtins.h](cw_builtins.h) | SHC's built-in functions for CodeWarrior, given to it before each file. |
| [consistency.py](consistency.py) | Every function with C in src/ has its cases where the check looks for them and a recorded outcome. Try it (`--fix`) when: After several runs overlapped, or before a commit. It is expensive: it needs the operator's approval each time. Measure: C defined twice, cases without C, C without a recorded pass, a call without an argument the original sets (`short call`), C that reads a constant from the game's code (`reads code`). |
| [shcruntime.py](shcruntime.py) | The compiler's runtime helpers by name (a leading underscore alone does not make one). Not checked against the compiler's library. |
| [heartbeat.py](heartbeat.py) | The phase and item a long scan is on, printed to stderr every few seconds (used by consistency.py and protocheck.py). |
| [ledger.py](ledger.py) | Nothing the tools learn about a function is thrown away. |
| [boundaries.py](boundaries.py) | Function boundaries from reachability: which code addresses are functions of their own (a branch to another listed function is a tail jump). |
| [fcmp.py](fcmp.py) | Compare a C unit with the game function by function, instruction by instruction (`--score` for the permuter). |
| [rename.py](rename.py) | Rename functions (and globals) everywhere in the repo at once. |
| [docker_check.sh](docker_check.sh) | Checks Docker is installed and running, and whether Ghidra steps run one at a time (sourced by build.sh) |

## The compiler of a file

`compiler_scan.txt`, in the repo, says which compiler builds each C file. `build.sh`, the check (`equiv.py`), the build from C
(`cbuild.py`) and `fcmp.py` all read it through [compiler_scan.py](compiler_scan.py), so a file is checked with the compiler that
builds it. One line each:

```
8c013c10 8c102760 codewarrior r9      a range of addresses: the compiler, its release, then any options
default game codewarrior r9           every game file no range covers
default sdk shc 5.1r13                every library file no range covers
```

A file's compiler is the first of these that says one: its `@unit` header, the narrowest range around it, the default for its
kind. No compiler is assumed: with no default defined for its kind the run ends, saying so. A library file is C under `sdk/` or
code at an address `sdk.txt` lists; any other is a game file.

A CodeWarrior file is compiled by the CodeWarrior of the user's SDK ([codewarrior-releases.tsv](codewarrior-releases.tsv)): the
command-line program, or the compiler plugin run through [mwccwrap](../tools-image/mwccwrap/README.md). Its object is read into
assembly source by [cw_object.py](cw_object.py) and goes on through the assembler and the linker every file goes through. C that
calls SHC's built-ins (`_builtin_sqrtf`, `_builtin_ld_ext` and the others) compiles as it is: the tools give CodeWarrior
[cw_builtins.h](cw_builtins.h) before the file.

## How they are used

These tools belong to no single step: more than one step's tools, the simulator or the build scripts call them, or they are
run by hand (`rename.py`, `fcmp.py`).
