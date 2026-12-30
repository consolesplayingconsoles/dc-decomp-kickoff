# Step 3: asset mapping

Step 3 maps the game's assets: text, models, textures and audio.

## How the step works

The maps are made from the disc and the executable alone, so the step runs right after the baseline and asks nothing.

- **Text** ([text_map.py](text_map.py)): every string of the executable with its address and encoding, the text density of
  every disc file, and the disc files that hold images. Three tiers: `quick` reads the executable (seconds), `standard` adds a 2 MiB sample of
  every disc file (seconds to a minute), `deep` reads whole files (minutes on a full disc). Density and the Shift-JIS count are counts, not a verdict: binary data scores as text sometimes. The game's own text files are the ones the repo lists in `models.txt`
  ([text_dump.py](text_dump.py) copies them as they are). `setup.sh` rebuilds the text map from `functions.txt`, so a cloned repo's `files.tsv` lists
  function-level users only; the kick-off's own run (from the full Ghidra report) has more.
- **Textures** ([textures.py](textures.py), `bash textures.sh <disc.gdi>`): every standard PVR texture decoded to PNG on one
  page with checkboxes (`text-map/textures/`), for a person to look through. A game that keeps its art in its own formats gets 0 here and a note saying so; its textures are then in the model map's `[textures]` section, if it has one.
- **Models and audio** ([model_map.py](model_map.py)): every NAOMI-library model in the disc files (records that parse exactly), the address each file is
  loaded at (found by matching the executable's pointers to the models' starts, no profile needed), every pointer to a model followed back to its
  table, and the table named by a rule in `models.txt` (curated: characters, cars, a skeleton, a texture list), a data symbol or the functions that use it.
  Texture lists matter: the texture's real size, type and format come from the game's own list, not the model records. The same file's `[audio]` section lists every CRI ADX / AHX stream the disc holds, inside AFS archives or on its own, found by its header,
  with channels, sample rate, samples and seconds; a DTPK sound pack inside an AFS archive is opened and gives one row per sample
  (index = entry * 10000 + sample; the rate is nominal, the pack records none), a loose DTPK sound bank is listed as a bank. An AFS archive
  counts only when at least one entry is audio (a city or model archive is skipped). The archives carry no entry names, so a sound is
  `FILE:index`, named by a `sound <file> <entry> <name>` rule in `models.txt`. [find_extras.py](find_extras.py) finds a character's extra parts by running the branches
  of its draw function.

## The rules file and naming

- **No setup needed to start.** With no rules the map still lists every model it recognises, grouped by the table that holds it.
- **`models.txt` is what is known about the game's models**, one rule per line: `chars` and `structs` (tables whose
  layout is understood), `rig` / `bone` / `assemble` (a skeleton posed from a motion record), `nodes` / `nodelayout` (linked node
  structs in the executable, each character placed in its bind pose), `textures` (pairs a model file with a texture file of another
  name; matching names are found by themselves) and `note`. The ones a person adds by naming things are `name <file> <offset> <text>`
  (one model), `sound <file> <entry> <text>` (one sound), `image <file> <offset> <text>` (one picture) and
  `table <address> <group> <label>` (a whole table). The syntax is in the header of [model_map.py](model_map.py).
- **Naming convention.** A row shows the name first and the id beside it, and only the id when there is no name. Names are tidied the
  same way everywhere: words separated by single spaces (underscores and camelCase become spaces), each word starting with a capital,
  no parentheses. Ids (hex offsets, table addresses, the game's own identifiers) are never changed.
- **Naming things.** Edit `models.txt` and rerun the tool, or use a model viewer that opens the `model-map/` folder and writes the
  `name` and `table` lines for you, into two sorted blocks at the end of the file, so a naming session is a small `git diff`. Commit
  the diff.

## What to do

The kickoff runs this step, in both modes; `setup.sh` and `textures.sh` run its tools again in the repo.

### Tools for both paths

| tool | what it does |
|---|---|
| [find_extras.py](find_extras.py) | The `extra` rules of a character draw function, found by running its branches per character (draws behind state the run cannot know are listed as gated, not as rules). |
| [model_map.py](model_map.py) | Map the 3D models in a Dreamcast game's disc files and say what the executable calls them. |
| [text_dump.py](text_dump.py) | Dump the disc files a decomp lists as text (`text <path>` in `models.txt`), as they are, into `text-dump/`. |
| [text_map.py](text_map.py) | Map where a Dreamcast game keeps its text: the executable's strings, text per disc file, the list of images. A starting point for translation. |
| [textures.py](textures.py) | Decode every standard Dreamcast texture on a disc to PNG and build a contact sheet (`index.html`). `textures.sh`, in the repo, runs it as its own step. |

### Files it reads and writes

- Reads the disc image, the executable and its base, `functions.txt`, `models.txt` (the repo's rules: names for tables, text
  files, sounds).
- The model map is plain tab-separated text in sections (`[models]`, `[assemblies]`, `[rigs]`, `[bones]`, `[motions]`, `[images]`, `[audio]`, `[textures]`): every model it recognises, the table in the executable that holds it, the texture lists, every sound it recognises (CRI ADX and AHX streams, and the sound banks) and, where a skeleton is known, characters assembled from their parts. Regenerate it with `python3 tools/3-assets/model_map.py 1ST_READ.BIN "$(cat BASE)" functions.txt "<your disc>.gdi" model-map`.
- Writes `text-map/` and `text-dump/` (git-ignored: they hold the game's text) and `model-map/game.dcgs` (committed: addresses,
  offsets, sizes, our names and one standing pose's matrices, no bytes and no text). Its first line `# dcgs <version>` is the skill version (`KICKOFF`).
- In `text-map/`: `exe_strings.tsv`, every executable string: address, offset, encoding, length and text; `files.tsv`, text density per disc file;
  `images.tsv`, every disc file that holds images (PVR textures found in it, or an image file extension). It makes no guess about text in images:
  that is for a person to see, on the contact sheet.
- **OCR is not included, on purpose.** Finding baked text in single-language games would mean decoding every texture (PVR, often thousands per disc)
  and running OCR on each: tens of minutes to hours, plus an OCR engine and its Japanese data, and game fonts are stylised, so it misses text and
  flags noise. A contact sheet of all textures, looked at by a person, is the method this skill provides.

## Equivalence path

Nothing of its own at this step.

## Matching path

Nothing of its own at this step.
