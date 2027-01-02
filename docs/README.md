# Docs

What the skill is built on: its method, its background and the record of every game it has run on. How a step's tools work is
told once, in that step's own README beside the tools. What an agent does is in the instruction files at the end.

## Method

| doc | what it explains |
|---|---|
| [equivalent-pipeline.md](equivalent-pipeline.md) | Equivalent C at scale: what the check compares, how good a pass is, the generator, the cases, the agentic decomp |
| [matching-c.md](matching-c.md) | Getting a source file to match: units, flags, layout, idioms, the compare loop |
| [sdk-signatures.md](sdk-signatures.md) | Naming library code by signature, masked comparison, position and listings |
| [port-symbols.md](port-symbols.md) | Names from a later port that kept its symbols |

## Background

| doc | what it holds |
|---|---|
| [sdk-releases.md](sdk-releases.md) | Where the Katana SDK releases, the compiler each ships, prototypes and dev kit dumps are listed; what the tools get from each release |
| [memory-map.md](memory-map.md) | Dreamcast addresses worth labelling on sight |
| [flow.svg](graphics/flow.svg) | The nine steps, where each one goes back to, and the decomp-based projects |

## Evidence

[evidence.md](evidence.md) is the index, by step and by game, of what each run showed and what changed in the skill because of
it. One file per game is in [evidence/](evidence/).

Findings about the SDK's library code are in the sibling project [dc-sdk-decomp-guide](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide).

## Tools, step by step

| step | README |
|---|---|
| All tools | [scripts/tools/](../scripts/tools/README.md) |
| 1-2 Setup and baseline (and the `@unit` header of matching C) | [1-2-baseline/](../scripts/tools/1-2-baseline/README.md) |
| 3 Asset mapping | [3-assets/](../scripts/tools/3-assets/README.md) |
| 4 Optional boosts | [4-boosts/](../scripts/tools/4-boosts/README.md) |
| 5 Script-generated decomp | [5-generated/](../scripts/tools/5-generated/README.md) |
| 6 Agentic decomp | [6-agentic/](../scripts/tools/6-agentic/README.md) |
| 7 Code size reduction | [7-reduction/](../scripts/tools/7-reduction/README.md) |
| 8 Build from C | [8-build/](../scripts/tools/8-build/README.md) |
| 9 Runtime repairs | [9-runtime/](../scripts/tools/9-runtime/README.md) |
| Decomp-based project A: native ports | [A-port/](../scripts/tools/A-port/README.md) |
| Decomp-based project C: optimizations | [C-optimizations/](../scripts/tools/C-optimizations/README.md) |
| Decomp-based project D: language translation | [D-translation/](../scripts/tools/D-translation/README.md) |
| Decomp-based projects B and C: game mods, optimizations | [template/examples/sample-mod/](../template/examples/sample-mod/README.md) |
| The simulator and its checker | [sim/](../scripts/tools/sim/README.md) |
| Tools many steps share | [common/](../scripts/tools/common/README.md) |
| Code overlays | [overlay/](../scripts/tools/overlay/README.md) |
| Working on the skill itself | [scripts/dev/](../scripts/dev/README.md) |

## Instructions

| file | who follows it |
|---|---|
| [SKILL.md](../SKILL.md) | The agent running the kickoff, step by step |
| [UPGRADE.md](../UPGRADE.md) | The agent bringing a decomp to a newer version of the skill |
| [template/AGENTS.md](../template/AGENTS.md) | An agent working in a game repo: it becomes that repo's `AGENTS.md` |
| [AGENTS.md](../AGENTS.md), [CONTRIBUTING.md](../CONTRIBUTING.md) | Whoever changes the skill ([CLAUDE.md](../CLAUDE.md) points Claude Code at the first) |
