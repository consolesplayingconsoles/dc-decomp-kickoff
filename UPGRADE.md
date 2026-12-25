# Upgrading a decomp to a newer skill version

A repo this skill started works with the skill's tools and template files at one version. Its `tools/` is a copy of the
skill's `scripts/tools/`, downloaded at the version in `KICKOFF` and kept out of git (the README's "Tools"); a repo whose
`.gitignore` has no `/tools/` line has it committed. An upgrade
brings a repo from the skill version it is at to a newer one. The decomp's own work is never touched:
`src/`, `tests/` cases, names in `functions.txt`, `globals.txt`, `symbols.txt`, the rules in
`models.txt`, `docs/`, the engine notes.
Files a decomp adds beside the tools are its own too: `tools/1-2-baseline/shc_flags.<x>.txt` (flag sets that `+<x>flags` units use), `overlays.tsv`
and `overlays/` (`tools/overlay/README.md`), and every `gen_*` file: a tool's output for this game, which the skill never ships. Copying the skill's `scripts/tools/` over a repo's `tools/` leaves them.
A `gen_*` copy of a template is rewritten from the new template after the copy. The serial debugger's patcher, `gen_dbg_patch.py`, is one: "How it is used" in `tools/9-runtime/README.md`.

## Versions

A version is a tag (`v0.6`) or a dev version: a commit after the last tag, written
`<last tag>+<short commit>` (`v0.6+a1dd632`). For the skill's git checkout:

```
git describe --tags --exact-match 2>/dev/null || echo "$(git describe --tags --abbrev=0)+$(git rev-parse --short HEAD)"
```

A copy of the folder without git carries the repo's `VERSION` file, the last release (it cannot tell a dev build apart). An upgrade
needs the skill's history, so without git clone the skill's repo first (Getting the tools).

The repo records its version in `KICKOFF` (one line). Every upgrade, and every hand sync of tools or
template files from the skill, rewrites it in the same change: it is what the next upgrade reads to
know what to bring over. It always holds a resolved version: an upgrade to `main` writes
`<last tag>+<commit>`, never `main`.

`unstable` is the one keyword: the repo follows the skill's main branch, synced in the same
change as every skill change, and is never upgraded. Only a person writes it, on purpose; a kickoff
or an upgrade never does, and a missing or unreadable `KICKOFF` is never taken to mean it.

## Actions

The upgrade does not know what each version changed: it compares the two versions, shows the user the difference, and applies
what they accept.

1. **The repo's version.** Read `KICKOFF`. `unstable`: stop, the repo is kept current by hand. With no `KICKOFF`, ask the user
   which version the repo came from.
2. **The target version.** List the tags (`git tag --sort=-v:refname`) and recommend the latest, always.
   Also offer `main` as the dev version, with what it adds over the latest tag
   (`git log --oneline <latest tag>..main`), but never recommend it: it is unreleased, even when it has
   more. The user picks. Going back to an older version is not an
   upgrade: stop.
3. **Both versions side by side.** `git worktree add <tmp>/from <from commit>` and the same for the
   target (or `git archive`). Every action below compares `<tmp>/from` with `<tmp>/to`, never with
   the working copy of the skill.
4. **Tools.** The target's `scripts/tools/` tree becomes the repo's `tools/`, without `1-2-baseline/setup/` (the kickoff's own
   scripts stay in the skill): a tool the target no longer has is removed, one it adds is copied in, the repo's own files stay.
   A tool edited in this repo (it differs from the from-version's copy) is not overwritten: show the user the diff between their
   copy and the target's, and merge what they accept.
5. **Template files**: `build.sh`, `setup.sh`, `get_compilers.py`, `disc.sh`, `textures.sh`, `Makefile`, `port/` (the shared runtime is replaced whole: remove the repo's copy of it and copy the target's in, with no merge; a port's own code in `port/<port>/` is the repo's. Warn the user: the runtime was reshaped to be shared by several ports, so the repo's own port code may need corrections where it joins the runtime), `README.md`, `CLAUDE.md`, `examples/` (the
   starting mod only: a decomp's own mods are its own), `models.txt` (header comments only: the rules are the repo's), `compiler_scan.txt` (header comments only, when the repo has none: its lines are the repo's; a repo that defines no default writes its two `default` lines now, with the compiler it has built with, for SHC the release `python3 tools/common/compiler_scan.py --own "$SDK_PATH"` prints: the tools that compile C stop without them),
   `template/gitignore` as `.gitignore` and `template/env.sample` as `.env.sample`. For each, show the user the diff between the
   repo's file and the target's (its placeholders filled as at kickoff) and apply what they accept; never guess a merge of the
   repo's own wording. A new template file is copied in and filled.
   **`AGENTS.md` is replaced, not merged**: the target's `template/AGENTS.md` becomes the repo's. Show the user what the old file
   had that the new one lacks (`git diff AGENTS.md`): lines of their own are theirs to put back.
6. **What else changed.** Read the skill's history between the two versions
   (`git log <from>..<to>` and `git diff <from> <to> -- SKILL.md UPGRADE.md README.md docs/`) and tell the user what the
   target's procedure produces that this repo lacks: a step renamed or moved, a tool at a new path that the repo's own files
   still name by the old one, a new generated or committed file, a pass that names more functions, a changed file format. Do
   what they accept, keeping the repo's own work (its names win over any a pass would add).
7. **Record the version, before regenerating.** Write the target version to `KICKOFF` (resolved: a tag,
   or `<last tag>+<commit>` for `main`; the commit is the one checked out in action 3, never the skill's
   uncommitted working copy). `KICKOFF` is the only record. This comes first because action 8 stamps it into what it writes: the
   model map's first line is the `KICKOFF` version.
8. **Regenerate.** `bash setup.sh <the user's .gdi>` (rewrites `asm/`, `text-map/` and `model-map/`
   with the new tools), then `bash build.sh`: it must print `MATCH`. Then `python3 tools/progress.py`
   and, where the README shows the progress block, that block.
9. **Check it is done.** The upgrade is done only when all of these hold; any that fails is fixed and
   checked again, never reported as done:
   - `cat KICKOFF` is the target version;
   - `head -1 model-map/game.dcgs` is `# dcgs <the target version>`;
   - every file of the target's tools is identical to the target's copy (`cmp`), but the tools this repo edited (action 4);
   - `bash build.sh` printed `MATCH`.
10. **Report.** Leave everything uncommitted (committing is the user's call, after they look) and end
   with one numbered table: each file group (tools, each template file, each change from action 6,
   regenerated outputs, `MATCH`, the action 9 checks) and what happened to it.
