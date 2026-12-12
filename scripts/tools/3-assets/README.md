# Step 3: asset mapping

Step 3 maps the game's assets: text, models, textures and audio.

## Tools

| tool | what it does |
|---|---|
| [find_extras.py](find_extras.py) | The `extra` rules of a character draw function, found by running its branches per character. |
| [model_map.py](model_map.py) | Map the 3D models in a Dreamcast game's disc files and say what the executable calls them. |
| [text_dump.py](text_dump.py) | Dump the disc files a decomp lists as text, as they are. |
| [text_map.py](text_map.py) | Map where a Dreamcast game keeps its text: a starting point for translation. |
| [textures.py](textures.py) | Decode every standard Dreamcast texture on a disc to PNG and build a contact sheet. |

## How the step works

The maps are made from the disc and the executable alone, so the step runs right after the baseline and asks nothing.

- **Text** ([text_map.py](text_map.py)): every string of the executable with its address and encoding, the text density of
  every disc file, and the disc files that hold images. Three tiers: `quick` reads the executable, `standard` adds a sample of
  every disc file, `deep` reads whole files. The game's own text files are the ones the repo lists in `models.txt`
  ([text_dump.py](text_dump.py) copies them as they are).
- **Textures** ([textures.py](textures.py), `bash textures.sh <disc.gdi>`): every standard PVR texture decoded to PNG on one
  contact sheet, for a person to look through.
- **Models and audio** ([model_map.py](model_map.py)): every NAOMI-library model in the disc files, the address each file is
  loaded at (found by matching the executable's pointers to the models' starts), every pointer to a model followed back to its
  table, and the table named by a rule in `models.txt`, a data symbol or the functions that use it. The same file lists every
  ADX / AHX stream and every DTPK sound bank (a bank inside an AFS archive sample by sample). [find_extras.py](find_extras.py) finds a character's extra parts by running the branches
  of its draw function.

## Files it reads and writes

- Reads the disc image, the executable and its base, `functions.txt`, `models.txt` (the repo's rules: names for tables, text
  files, sounds).
- Writes `text-map/` and `text-dump/` (git-ignored: they hold the game's text) and `model-map/game.dcgs` (committed: addresses,
  sizes and names, no game bytes).
