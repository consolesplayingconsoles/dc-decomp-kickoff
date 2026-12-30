# Step 4: optional boosts

Step 4 uses what the user hands over (cheat codes, other regions, notes, a later port, a prototype, a sibling decomp) to save work in every step after it. It is optional.

## How the step works

Each boost turns something that already exists into names or C, so the later steps start further on. Each is independent.

- **A sibling decomp** (same team, same in-house library): [sibling_names.py](sibling_names.py) and
  [port_names.py](port_names.py) carry the names of functions whose code is the same; [port_equiv.py](port_equiv.py) carries
  the proven C, which is then checked on this game's own bytes like any other C.
- **A prototype or dev build**: [elf_debug_names.py](elf_debug_names.py) reads function names and addresses from an ELF's debug
  section.
- **Cheat codes**: [cheat_leads.py](cheat_leads.py) turns each code's address into a lead for a named variable. It prints one line per code: address, size, write or compare, the cheat's name. Those are globals candidates with their meaning (health, timer, cash...). Most are RAM variables beyond the executable. A list for another region of the game names the same variables at other addresses, and not by one constant shift (one build moved its game state block by 0x22E0 and its option flags by 0x2358): find each by its use in the code before applying it.

## What to do

The kickoff runs this step, in both modes, with what the user hands over.

### Tools for both paths

| tool | what it does |
|---|---|
| [port_equiv.py](port_equiv.py) | Equivalent C from one decomp into another that shares library code. |
| [port_names.py](port_names.py) | Names from one decomp for the same functions in another. |
| [sibling_names.py](sibling_names.py) | Carry names over from a sibling decomp: games by the same team often link the same in-house code. It proposes the sibling's names for exact masked matches that are unique both ways and lists the twins. |
| [cheat_leads.py](cheat_leads.py) | Cheat codes (a CodeBreaker/Xploder list) as named-variable leads. |
| [elf_debug_names.py](elf_debug_names.py) | Function names and addresses from a Hitachi SHC ELF's DWARF 1 debug section (a prototype or dev build). |

### More

Naming library code by signature: [sdk-signatures.md](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/sdk-signatures.md). Names from a later port:
[port-symbols.md](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/port-symbols.md). Carrying C between games: [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md#step-4-boosts).

## Equivalence path

Nothing of its own at this step.

## Matching path

Nothing of its own at this step.
