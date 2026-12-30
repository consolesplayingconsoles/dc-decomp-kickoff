# Upgrading a decomp to a newer skill version

For the agent that works on the decomp. The repo was made from this skill at one version, and an upgrade brings it to a newer one: compare
the two versions with the repo, keep what is the game's, take the rest from the new version.

## Versions

A version is a tag (`v3.1`), or a commit after the last tag, written `<last tag>+<short commit>` (`v3.1+a1dd632`). The repo's is the one line
of `KICKOFF`. With no `KICKOFF`, ask the user which version the repo came from. `unstable` there is a person's choice to follow the skill's
main branch by hand: such a repo is never upgraded, and nothing but a person writes that word.

## What to do

1. **Pick the target.** Recommend the latest tag. `main` can be offered as what it is, unreleased. The user picks.
2. **Get both versions** from a git clone of the skill, each in a folder of its own (`git archive <version>`).
3. **Diff, then bring it over.** Three things are compared: the old version, the new one and the repo.
   - Where the repo has the old version's text, take the new one's.
   - Where the repo differs from the old version, that is the game's: keep it, and bring in what the new version changed around it. Ask the
     user when the two cannot both stay.
   - A file the new version moved takes the repo's edits to its new place. One it dropped goes, and one it adds comes in.

   | The skill's | In the repo |
   |---|---|
   | `scripts/tools/`, without `1-2-baseline/setup/` | `tools/` |
   | `template/` | the root (`gitignore` is `.gitignore`, `env.sample` is `.env.sample`) |

4. **Read what else changed**: `git log <old>..<new>` and the diff of `SKILL.md`, `README.md` and `docs/`. Tell the user what the new
   procedure produces that the repo lacks, and do what they accept.
5. **Write the new version in `KICKOFF`**, before the next action: the model map is stamped with it.
6. **Regenerate**: `bash setup.sh <the user's .gdi>`, `bash build.sh`, `python3 tools/progress.py`.

It is done when `build.sh` prints `MATCH` and `head -1 model-map/game.dcgs` shows the new version. Leave everything uncommitted and tell the user
what changed, what you kept, and why.

## Always the game's

Never replaced, whatever the diff says:

- `src/`, `sdk/`, `tests/`, `docs/`, the function and symbol lists, and the rules in `models.txt` and `compiler_scan.txt`;
- `port/runtime/game.h` and `port/runtime/game.c`, `port/runtime/nlib.c` staying out when the repo removed it, and any port the repo wrote;
- its own files in `tools/`: `gen_*`, and the flag sets `tools/1-2-baseline/shc_flags.<x>.txt`;
- `overlays.tsv`, `overlays/`, and its own mods in `examples/`.

## Worth knowing

- `AGENTS.md` is the skill's text: take the new one whole, and put back only lines the repo wrote itself.
- The tools that compile C stop without the two `default` lines of `compiler_scan.txt`. A repo that has none gets them now, with the compiler it
  has built with: for SHC, the release named inside the `shc.exe` beside the SDK's `asmsh.exe` (`Ver. 5.1(Release11)` is `5.1r11`).
- `status.txt` with three marks a line keeps its one badge. Two marks a line and a `PORT` line for each port give the status badge of its own.
- A repo with `tools/` committed keeps the `/tools/` line out of its `.gitignore`: with it, git skips the new tools.
- `tools/9-runtime/gen_dbg_patch.py` is written from a template of the skill: write it again when the template changed.
