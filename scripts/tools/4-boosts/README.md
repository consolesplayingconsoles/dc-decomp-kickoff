# Step 4: optional boosts

Step 4 uses what the user hands over (cheat codes, other regions, notes, a later port, a prototype, a sibling decomp) to save work in every step after it. It is optional.

## Tools

| tool | what it does |
|---|---|
| [port_equiv.py](port_equiv.py) | Equivalent C from one decomp into another that shares library code. |
| [port_names.py](port_names.py) | Names from one decomp for the same functions in another. |
| [sibling_names.py](sibling_names.py) | Carry names over from a sibling decomp: games by the same team often link the same in-house code. |
| [cheat_leads.py](cheat_leads.py) | Cheat codes as named-variable leads. |
| [elf_debug_names.py](elf_debug_names.py) | Function names and addresses from a Hitachi SHC ELF's DWARF 1 debug section (a prototype or dev build). |

## How the step works

Each boost turns something that already exists into names or C, so the later steps start further on. Each is independent.

- **A sibling decomp** (same team, same in-house library): [sibling_names.py](sibling_names.py) and
  [port_names.py](port_names.py) carry the names of functions whose code is the same; [port_equiv.py](port_equiv.py) carries
  the proven C, which is then checked on this game's own bytes like any other C.
- **A prototype or dev build**: [elf_debug_names.py](elf_debug_names.py) reads function names and addresses from an ELF's debug
  section.
- **Cheat codes**: [cheat_leads.py](cheat_leads.py) turns each code's address into a lead for a named variable.

## More

Naming library code by signature: [sdk-signatures.md](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/sdk-signatures.md). Names from a later port:
[port-symbols.md](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/port-symbols.md). Carrying C between games: [the Equivalent pipeline](https://github.com/consolesplayingconsoles/dc-decomp-kickoff/blob/main/docs/equivalent-pipeline.md#step-4-boosts).
