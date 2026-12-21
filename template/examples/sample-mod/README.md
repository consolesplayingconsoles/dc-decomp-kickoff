# Sample mod

A mod of this game that changes nothing: it builds the base game from the decomp's C, as a disc named after the mod. It is
the starting point for a real one.

For mods made this way and released, see [Crazy Taxi Mod Maker](https://github.com/consolesplayingconsoles/crazy-taxi-mod-maker).

A mod is this decomp plus a **layer**: a patch of source changes, applied to a copy of the decomp and built by the decomp's own
`make`. The decomp itself is never edited, so it stays a decomp, and several mods can live beside each other.

| file | what |
|---|---|
| [config.json](config.json) | The mod's name. The disc that comes out is called `<your disc's file name> [<name>]` |
| [layer.patch](layer.patch) | The mod's source changes, as a unified diff over the decomp. Empty here |
| [build.sh](build.sh) | Copies the decomp, applies the layer, runs `make` and `make disc`, names the disc; `--layer` writes the layer from your changes |

## Build it

```
bash examples/sample-mod/build.sh "your disc.gdi"
```

Nothing from the game is shipped: you bring the disc and the Katana SDK, as for the decomp. The result is in
`examples/sample-mod/build/` (git-ignored).

## Make your own

1. Copy this folder under your mod's name (`examples/<mod>/`) and set `"name"` in `config.json`. Sign it there if you like
   (`"name": "Night Drive by you"`).
2. Change the source in the built copy, `examples/<mod>/build/tree/` (it exists after one build), and build inside it while
   you work: `cd examples/<mod>/build/tree && make disc GDI="your disc.gdi"`. The copy keeps its own `build/`, so only what
   changed is compiled. Do not run `build.sh` yet: it resets the copy to the decomp plus the layer.
3. Write the changes down as the layer: the difference between the decomp and your copy.
   ```
   bash examples/<mod>/build.sh --layer
   ```
4. Run `build.sh`: it builds from the layer alone, which shows that the patch is the whole mod.

A mod with its own disc files (a course, a texture, text) keeps them in its folder and writes them into the disc in
`build.sh`, with `tools/8-build/disc_patch.py`.

## When the decomp changes

A layer is a patch over the decomp as it was. After a change to the decomp (a rename, a regenerated file), build the mod
again: a layer that no longer applies stops the build, and is made again from step 2.
