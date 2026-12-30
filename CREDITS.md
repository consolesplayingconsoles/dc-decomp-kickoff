# Credits

| Who | For |
|---|---|
| **celsowm** | Whose Virtua Fighter 3tb decompilation inspired the pivot of the tooling towards equivalence (for now). |
| **corrigo** | Proved that dc-decomp-kickoff can serve translation work, by starting a French translation of Illbleed and enabling its subtitles. |
| **decomp.me** | [decompme/compilers](https://github.com/decompme/compilers), the archive `get_compilers.py` fetches Hitachi's compilers from, so building a complete decomp needs no SDK. |
| **decompals** | [wibo](https://github.com/decompals/wibo), which runs Hitachi's Windows tools natively on Linux in the tools image. |
| **encounter** | [mwccwrap](https://github.com/encounter/mwccwrap), which runs CodeWarrior's compiler plugins from the command line: the tools image builds it for the units Katana R9's CodeWarrior compiles. |
| **Flycast** | flyinghead and contributors: the [Dreamcast emulator](https://github.com/flyinghead/flycast) used heavily throughout, for testing the games the decomps build and for runtime repairs. |
| **FrescoFlacko** | Completed the first matching decompilation of a game started with dc-decomp-kickoff: Power Stone 2. |
| **Ghidra** | The reverse engineering framework used in analysing the games' binaries. |
| **lhsazevedo** | Completed the first equivalent decompilation of a Dreamcast game, which inspired this project. |
| **Pimentoso** | Reported that the port's shared runtime compiled only on x86 ([#4](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/pull/4)). |
| **reshaped** | Completed the first (and the second) matching decompilation of a Dreamcast game, proving it can be done. The SuperH plugin support in mwccwrap is from [Jet Set Radio](https://github.com/reshaped/jet-set-radio). |
| **TimeLincoln** | Reported functions whose callers read a register they leave, now caught in step 5 ([#3](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/pull/3)). |
