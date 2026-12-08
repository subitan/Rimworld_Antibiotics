# Releasing

A release is a tagged commit on `main` that has passed the in-game load check on every RimWorld
version it claims in `About/About.xml`. Static checks run in CI on every PR
(`.github/workflows/validate.yml`); the in-game check needs the game, so it runs locally and gates
the release.

## Steps

1. Merge everything for the release into `main` and check it out. Bump `Version.txt`.
2. Close RimWorld, then run the gate from the mod folder:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\release-check.ps1
   powershell -ExecutionPolicy Bypass -File scripts\release-check.ps1 -IncludeExpansions
   ```

   It refuses a working tree with uncommitted or untracked files in the shipped folders, runs
   `scripts/validate_mod.py` against the game's Defs, loads the game with only Core (or Core and
   the official expansions) and this mod, and fails on load errors. Your mod list is restored
   afterwards. The log and a summary are kept in `%TEMP%\rimworld-release-check\`.
3. Both runs must print `PASS`. Repeat on each other game version in `supportedVersions` that you
   can run (for example through Steam's beta branches); list any version you could not run in
   the release notes.
4. Spot-check in game with dev mode on: spawn Penicillin, Tetracycline and Luminomycin, check
   that they render, and have a pawn take one.
5. Tag the commit (`git tag v<Version.txt version>`), push the tag, and record the game versions
   tested and the summary lines in the GitHub release notes.
6. Upload to the Workshop from this folder, from the same clean checkout. RimWorld uploads the
   folder as it is.

## What the gate does not check

- Game versions you did not run it on.
- Behaviour in play (balance, whether the hediffs work as intended): that's what step 4 is for.
- Load-order interactions with other mods.
