# Developing and releasing

The tooling is `scripts/release.py`. It needs Python 3.9+ (macOS ships 3.9), git and
Bazel, and works on Windows and macOS. Run it as `py -3 scripts/release.py …` on Windows and
`python3 scripts/release.py …` on macOS; the examples below use `release.py` for short.

## Testing

Checks and tests run in [Bazel](https://bazel.build), which fetches everything else it needs. Install
[Bazelisk](https://github.com/bazelbuild/bazelisk) as `bazel`; it picks the version in
`.bazelversion`. Then:

```
bazel test //...
```

On Windows, if you use Git Bash, first run `export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'`, or
it mangles names that start with `//`. Put your own settings, such as where Bazel keeps its files, in
`.bazelrc.user`.

The scripts have their own tests, outside Bazel: `py -3 scripts/test_release.py` and
`py -3 scripts/test_playtest.py` on Windows, or the same with `python3` on macOS.

`Source/PlayTests` holds tests that run inside RimWorld 1.7, so they don't run in CI. Run them after
changing anything the game loads. Close the game first, then run `py -3 scripts/playtest.py` on Windows, or
`python3 scripts/playtest.py` on macOS. It starts the game on a new colony and takes about half a
minute. It gives the game a save folder of its own, so it doesn't touch your saves, settings or mod
list, but it does replace the game's log. It leaves the mod in dev mode. Run it again with
`--include-expansions`, to turn on the expansions you own: blood rot is only tested with Royalty.

## How the game sees the mod

Keep the git checkout **outside** the game's Mods folder. The game sees the mod through a single
link, `Mods/Antibiotics` (a junction on Windows, a symlink on macOS), which points at one of two
places:

| Mode | The link points at | Use it for |
| --- | --- | --- |
| dev | the checkout | everyday work: the game loads your working tree as it is, uncommitted edits included |
| release | `dist/`, built from a clean commit | the release gate, the spawn test and the Workshop upload |

`dist/` holds only what ships (`About`, `Defs`, `Textures` and the other content folders, the folders
that `LoadFolders.xml` names, `LoadFolders.xml`, `LICENSE`, `LICENSE.md`, `README.md`, `Version.txt`), so scripts,
docs, CI and `.git` are never uploaded. It is git-ignored. `release.py build` builds it from
HEAD; `release.py build --worktree` builds your uncommitted working tree instead, for testing.

The mod's DLLs aren't in git: Bazel builds them (see [Testing](#testing) for how to install it). If
`bazel` isn't on your PATH, set `BAZEL` to where it is. `release.py build` puts them in `dist/`, and
`release.py link dev` in the checkout. In dev mode, close the game and run `release.py assemblies`
after changing the code.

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

## Branches

- **`main`** is always the latest: new features and fixes go there, by pull request.
- **`release/<major>.<minor>`** (for example `release/0.2`) is one release line. It's cut from
  `main` when that version is ready to stabilise, and its releases are tagged on it. New features
  stay on `main`.
- A fix for a released version goes into `main` first, then is cherry-picked onto its release
  branch. (If `main` no longer has the problem, fix it on the release branch alone.)

In dev mode the game loads whatever is checked out, so a checkout of `main` plays unreleased code.
Saves made with it may not load cleanly in an older version; check out a release branch to play
on a colony you care about. Before checking out `release/0.3` or older, delete the `Assemblies` folder in
each version's folder, such as `1.7/Assemblies`: those releases have no code, and the game might load
the DLLs there anyway.

## Versions and descriptions

Players see the mod's version, and what's new in it, in three places: the game's mod list, the
Workshop page's description, and the Workshop change note. All three come from these files:

| File | Holds |
| --- | --- |
| `Version.txt` | the version. It ends in `-dev`, such as `0.5.0-dev`, until that version is being released, so players and testers can tell. |
| `CHANGELOG.md` | what each version changes for players |
| `Descriptions/in-game.txt` | the mod list's description, with `{version}` and `{changes}` where those go |
| `Descriptions/workshop.txt` | the same for the Workshop page, in Steam's BBCode |

A pull request that changes something players would notice adds it to `CHANGELOG.md`, and updates both
descriptions if they're no longer right or complete. After changing any of these files, run
`release.py describe`, which puts the result into `About/About.xml` and shows the Workshop's, and
commit that too. After cherry-picking a change to them onto a release branch, run it there again. Don't edit
the description in `About.xml` by hand; CI and the release gate fail if it's out of date. `release.py upload`
fills in the Workshop page, replacing any edits made there by hand.

## Releasing

A release is a tagged commit on a release branch that has passed the release gate on RimWorld 1.7.
Older versions are supported on a best-effort basis: they aren't tested before a release, but a bug
reported on one is tested there. Static checks and the tooling's own tests run in CI on every PR
(`.github/workflows/validate.yml`); the gate needs the game, so it runs locally.

1. Merge everything for the release into `main`, with a `## <version>` section in `CHANGELOG.md`
   listing what changed for players, `Version.txt` set to that version without `-dev`, and
   `release.py describe` run. Cut
   `release/<major>.<minor>` from `main` and push it (for a patch release, use the branch that's
   there), and check it out. Then set `Version.txt` on `main` to the next version with `-dev`,
   and run `release.py describe`.

   A gate run on a version that ends in `-dev` doesn't count, and `upload` refuses it.

   Before going on, review everything on the release branch since the last release's tag, as
   [docs/REVIEW.md](docs/REVIEW.md) describes. Fix BLOCKING findings on `main` and cherry-pick them
   onto the release branch, until a review finds none.
2. Close RimWorld, then run the gate:

   ```
   release.py check
   release.py check --include-expansions
   ```

   It refuses uncommitted or untracked changes to shipped files or the mod's code. It builds `dist/` from HEAD,
   runs `scripts/validate_mod.py` on the build against the game's Defs, switches the link to
   release mode, and loads the game with only Core (or Core and the official expansions) and this
   mod. A temporary marker def proves the game loaded `dist/` and shows when loading has
   finished. It fails on load errors, and restores your mod list afterwards. The log and a
   summary are kept in `rimworld-release-check` in your temp folder. The link stays in release
   mode afterwards. (`--allow-dirty` builds the working tree instead, for a test run; such a run
   never qualifies a release.)
3. Both runs must print `PASS`. List the versions that weren't tested in the release notes.
4. Spawn test, still in release mode, so it tests the bytes you will upload. Start the game with
   dev mode on, and check that `release.py link status` shows release mode.
   - In the spawn menu, search for `Antibiotics_` and spawn every drug. (The names without that
     prefix, such as `Penicillin`, are the old Legacy drugs.) Check that singles and stacks render
     and the info cards open.
   - **Drugs that slow a disease:** on the Health tab, turn on **Dev tool... > Hediff debug
     tooltips**, then add the disease. Hover over it before and after the colonist takes the drug:
     the `severity/day` under `Immunizable` should drop by the amount in
     [docs/BALANCE.md](docs/BALANCE.md). (Drugs don't change the one under `TendDuration`.) Use a
     new colonist for each drug, because strong ones replace weak ones. Try plague and lung rot
     too (and blood rot, with Royalty), not only infections. Check that each drug lasts as long as
     it should.
   - **Drugs that clear a disease** (albendazole and decoherin, and luminomycin for parasites): set
     the colonist's medical care to none, then keep a dose active until a message says the disease
     has been "cleared out". It's random, so it can take a week or more. Use several
     colonists to see it sooner.
   - **Succimer:** indoors, on clean ground, add toxic buildup, give a dose, and check that it drops
     by about 24 points over a day, such as from 50% to 26% (16 from succimer, 8 from the body).
     Vitamin C instead: about 12 points (4 from it). Research Vitamin C Extraction, and check that
     its bill shows at a crafting spot.
   - Give a colonist a Legacy drug: it should raise their immunity gain speed.
   - The debug log must show no errors.
5. Tag the commit (`git tag v<version>`), push the tag, and create the GitHub release with the
   changelog entry, the game versions tested and the gate's summary lines.
6. Close RimWorld and upload:

   ```
   release.py upload --dry-run
   release.py upload
   ```

   This uploads `dist/` through the Steam client that is running and logged in on this machine,
   with the same Steamworks calls the game's own **Update on Steam Workshop** makes: title,
   preview, content and tags (`Mod` plus each version in `supportedVersions`). It also sets the
   description. It needs no
   password; it uses Steam's existing login. It refuses unless:
   - the shipped files and the mod's code are committed, and `dist/` is exactly the build of HEAD that passed
     both gate runs on the installed game version. Every file in `dist/` is compared with the
     build's checksums, so nothing added or edited since (for example through the link during
     the spawn test) can slip into the upload;
   - the tag `v<version>` (from `Version.txt`) is pushed to origin and points at a commit that
     ships exactly what HEAD ships, with the same code (later commits that change only tooling or
     docs are fine);
   - the logged-in Steam account owns the Workshop item (`About/PublishedFileId.txt`). This is
     checked through Steam's public web API, and the upload refuses if that check can't be made.

   `--dry-run` checks all of that and shows what would be uploaded. Without `--yes` it asks you
   to confirm. The change note is this version's section of `CHANGELOG.md` (as committed, in plain
   text) plus a link to the GitHub release, and the upload refuses if there is no such section.
   Use `--change-note` or `--change-note-file` to write your own instead. The Workshop description
   comes from `Descriptions/workshop.txt` (see [Versions and descriptions](#versions-and-descriptions));
   both commands show how it differs from the one on the page now.

   Fallback, if the script can't reach Steam: in game with dev mode on, open **Mods**, open the
   menu on **What Doesn't Kill You: Antibiotics** and choose **Update on Steam Workshop**. Untick **Build asset pack**
   (the gate tests the plain files, and packs are 1.7 only), leave the other boxes unticked, and
   confirm. That upload never changes the description and writes an auto-generated change note,
   so fix both on the Workshop page. `release.py describe` shows the description to paste.
7. Check the Workshop page: version, description, tags, preview and visibility.
8. Run `release.py link dev` to go back to everyday work.

## Looking into a bug on an older RimWorld version

1. Check out the tag of the mod version in the report, and run `release.py build` and
   `release.py link release`.
2. Switch RimWorld to the older version through Steam's beta branches.
3. Start the game by hand, check the debug log, and try what the report describes. (The gate only
   works on 1.7.)
4. Afterwards, switch RimWorld back, check out `main`, and run `release.py link dev`.

## Releasing from a distance

Everything except the spawn test (step 4) runs from a terminal, so it works over SSH on the
machine that has RimWorld and Steam: `check` starts and stops the game itself, and
`upload --yes` needs no prompts. What has to be true on that machine:

- Steam is running and logged in as the mod's owner, in the desktop session of the same user.
- The gate opens the game's window, so someone must be logged in to the desktop (a locked
  screen is fine).

Neither has been tried over SSH yet. On Windows, SSH sessions run apart from the desktop
session, so the game window and the Steam connection may not work from one; macOS is more
likely to. If they don't, run the commands in a terminal inside a remote-desktop session
instead.

## What the gate does not check

- Game versions you did not run it on.
- Behaviour in play (balance, whether the hediffs work as intended): that's what step 4 is for.
- Load-order interactions with other mods.
