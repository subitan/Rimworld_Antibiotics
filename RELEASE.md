# Developing and releasing

The tooling is `scripts/release.py`. It needs Python 3.9+ (macOS ships 3.9) and git, and works
on Windows and macOS. Run it as `py -3 scripts/release.py …` on Windows and
`python3 scripts/release.py …` on macOS; the examples below use `release.py` for short.

## How the game sees the mod

Keep the git checkout **outside** the game's Mods folder. The game sees the mod through a single
link, `Mods/Antibiotics` (a junction on Windows, a symlink on macOS), which points at one of two
places:

| Mode | The link points at | Use it for |
| --- | --- | --- |
| dev | the checkout | everyday work: the game loads your working tree as it is, uncommitted edits included |
| release | `dist/`, built from a clean commit | the release gate, the spawn test and the Workshop upload |

`dist/` holds only what ships (`About`, `Defs`, `Textures` and the other content folders, version
folders, `LoadFolders.xml`, `LICENSE`, `LICENSE.md`, `README.md`, `Version.txt`), so scripts,
docs, CI and `.git` are never uploaded. It is git-ignored. `release.py build` builds it from
HEAD; `release.py build --worktree` builds your uncommitted working tree instead, for testing.

Only one copy of the mod may be in the Mods folder: the game loads one copy of a packageId and
logs an error for the rest. `release.py link` refuses to run while another copy is there. A
Workshop subscription doesn't count: the game renames a Workshop copy's packageId with a
`_steam` suffix, so your local copy stays the active one.

`release.py link status` shows the current mode and what `dist/` was built from.

## One-time setup

1. Clone the repo anywhere outside the game folder.
2. Move any other copy of this mod out of the game's Mods folder.
3. Run `release.py link dev`.

The game, its Mods folder and its user-data folder are found from your Steam libraries. If that
fails, pass `--game-dir` (the RimWorld folder; on macOS the folder that holds the `.app`),
`--mods-dir`, `--user-dir` or `--log-file`, or set `RIMWORLD_DIR`. The macOS defaults are
untested; check them the first time you run the gate on a Mac.

## Releasing

A release is a tagged commit on `main` that has passed the release gate on every RimWorld version
it claims in `About/About.xml`. Static checks and the tooling's own tests run in CI on every PR
(`.github/workflows/validate.yml`); the gate needs the game, so it runs locally.

1. Merge everything for the release into `main` and check it out. Bump `Version.txt` and commit.
2. Close RimWorld, then run the gate:

   ```
   release.py check
   release.py check --include-expansions
   ```

   It refuses uncommitted or untracked changes to shipped files. It builds `dist/` from HEAD,
   runs `scripts/validate_mod.py` on the build against the game's Defs, switches the link to
   release mode, and loads the game with only Core (or Core and the official expansions) and this
   mod. A temporary marker def proves the game loaded `dist/` and shows when loading has
   finished. It fails on load errors, and restores your mod list afterwards. The log and a
   summary are kept in `rimworld-release-check` in your temp folder. The link stays in release
   mode afterwards. (`--allow-dirty` builds the working tree instead, for a test run; such a run
   never qualifies a release.)
3. Both runs must print `PASS`. Repeat on each other game version in `supportedVersions` that you
   can run (for example through Steam's beta branches). The gate reads the 1.7 log format and
   stops with a clear message on older versions, so for those, load the game by hand in release
   mode and check the debug log. List every version you could not test in the release notes.
4. Spawn test, still in release mode, so it tests the bytes you will upload. Start the game with
   dev mode on, check that `release.py link status` shows release mode, then spawn Penicillin,
   Tetracycline and Luminomycin. Check that singles and stacks render and the info cards open,
   have a pawn take each one, and check the effect, its duration and the immunity gain on the
   Health tab. The debug log must show no errors.
5. Tag the commit (`git tag v<version>`), push the tag, and create the GitHub release with the
   game versions tested and the gate's summary lines.
6. Upload, still in release mode:
   1. In game with dev mode on, open **Mods**, open the menu on **Antibiotics** and choose
      **Update on Steam Workshop**.
   2. In the confirm dialog, untick **Build asset pack** (the gate tests the plain files, and
      packs are 1.7 only), leave **Don't upload source textures** and **Tag as translation**
      unticked, and confirm.
   3. The upload sets the title, preview image and version tags (from `supportedVersions`). It
      never changes the description, and its change note is auto-generated.
7. On the Workshop page: update the description if it changed, replace the auto-generated change
   note with real notes, and check the tags, preview and visibility.
8. Run `release.py link dev` to go back to everyday work.

## What the gate does not check

- Game versions you did not run it on.
- Behaviour in play (balance, whether the hediffs work as intended): that's what step 4 is for.
- Load-order interactions with other mods.
