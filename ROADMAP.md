# Roadmap

Where Antibiotics is headed, and why. Items move between milestones as plans change; anything
under "Ideas" is a candidate, not a commitment.

## Where things stand (December 2026)

- Workshop: 140 subscribers, 11 favourites, in 49 collections; no ratings yet. No bug reports or
  discussion threads.
- Live release (0.1.2, Dec 2026) supports 1.4–1.7. Three drugs: Penicillin, Tetracycline and
  Luminomycin, each giving a short boost to `ImmunityGainSpeed` against *every* disease.
- The stated direction (Workshop description and the author's Dec 2024 comment) is different:
  **slow the disease's progress so the colonist has more time to gain immunity**, and **limit
  the effect to infections and parasites**. The immunity boost was a stand-in for the first
  release, because the preferred mechanic ran into problems.
- Player feedback so far:
  - Confusion about what the drugs do: the descriptions say they "reduce the progress of
    infection", but they actually raise immunity gain (Dec 2024 comment). Fixed in 0.2.
  - Interest in using them against malaria (Apr 2026 comment), which raises the question of
    which diseases antibiotics should cover.

## 0.1.2: RimWorld 1.6 and 1.7 (released)

- [x] Mark compatible with 1.6 and 1.7 (#1).
- [x] Static validation in CI, and an in-game release gate (#2, `RELEASE.md`).
- [x] Spawn and use the three drugs in game on 1.7 (`RELEASE.md` step 4).
- [x] Commit or set aside the in-progress Penicillin art, then run the gate on a clean tree.
- [x] Release; add 1.7 to the Workshop tags.

## 0.2: Say what it does (data only)

Make the mod honest and polished before changing how it works.

- [x] Rewrite the descriptions to match the current mechanic: `About.xml`, the three drugs, the
  shared hediff description ("Reduces the progress of infection"), and the Workshop page.
- [x] Fix copy-paste and typo text: Luminomycin's description ends with Tetracycline's paragraph;
  Tetracycline's is missing a verb; the Workshop page spells "Lunimomycin".
- [x] Art: distinct colors for each drug (all three shared placeholder art); remove the
  stray `Textures/Penicillin_a.png`.
- [x] Balance pass. Penicillin goes from +5% to +15% immunity gain and from 2 beers to 1;
  Tetracycline (+25%) and Luminomycin (+100% for 4 days) keep their strength; Penicillin's and
  Luminomycin's market values rise above the cost of their ingredients. `listOrder` puts all
  three next to Penoxycyline.
  (`descriptionHyperlinks` to the effect hediffs: done.)

## 0.3: The intended mechanic, and more drugs

The drugs treat the disease instead of boosting immunity, and each treats what it would in real
life, or close to it. This was expected to need C#, but the 1.7 game data can do all of it, so the
mod stays data only: no assembly, no Harmony.

[docs/BALANCE.md](docs/BALANCE.md) lists what each drug does, and how strong it's meant to feel.
[docs/MEDICINE.md](docs/MEDICINE.md) has the real medicine behind them.

| Disease | How the game runs it | What a drug does | How (in `Patches/`) |
| --- | --- | --- | --- |
| Wound infection, scaria infection, plague, malaria, sleeping sickness, flu | Races against immunity | Slows it | The game's `severityFactorsFromHediffs` |
| Lung rot, blood rot | Steady worsening, then goes away | Slows it | Same; its `SeverityPerDay` comp is swapped for an `Immunizable` one with the same rate and no immunity |
| Gut worms, muscle parasites | Go away after enough tending | Clears them sooner | `RemoveIfOtherHediff`, after a random time |
| Fibrous and sensory mechanites | Go away after 15-30 days | Clears them sooner | Same |

**Decided:** existing saves keep loading. DLC and other mods' content is optional.

**Still to do:**

- [x] Check that RimWorld 1.4, 1.5 and 1.6 have the game features this uses. They do, going by their
  reference assemblies, except that 1.4 spells one setting differently, so it has its own
  `1.4/Patches/Removals.xml` (see `LoadFolders.xml`).
- [x] Load a save made with 0.2 that has the old drugs, doses in progress, and bills for them.

**RimWorld 1.4 can't be tested.** We have no copy of it to run, so `1.4/Patches/Removals.xml` is
written from its reference assembly alone. Players are told in the changelog. 1.5 and 1.6 haven't
been run either, but load the same files as 1.7.

**Known side effects:**

- The game applies the same factor to recovery. While a dose lasts, a colonist who is already immune
  also gets better more slowly (tending is not affected). The in-game reason is in
  [docs/BALANCE.md](docs/BALANCE.md): what survives the drug is hidden from the immune
  system. Undoing it would need C#.
- Drugs for the same disease don't stack (the stronger one replaces the weaker), except quinine with
  tetracycline. On 1.4, penicillin and luminomycin do.
- Resurrecting a colonist, and the game's other cures that look for diseases with immunity, now treat
  lung rot and blood rot as one.

### Legacy drugs

The original three drugs stay as "(Legacy)" items in `Defs/Legacy/`: same defNames, same effects (as
of 0.2), so saves load with no conversion and stock can be used up. Nothing new supplies them:

- No recipes: they inherit from `DrugPillBase`, not `MakeableDrugPillBase`.
- `tradeability` is `Sellable`: colonists can sell them, traders never stock them.
- `techLevel` is `Archotech`: the game's random loot picks drugs up to a tech level.

Saved bills: the new drugs' recipes use the names the game generated for the old ones
(`Make_Penicillin`, `Make_PenicillinBulk` and so on), so old bills make the new drug. Research
projects keep their defNames.

Nothing outside `Defs/Legacy/` refers to these, so **final removal**, a few releases later, is
deleting that folder. Doing it cleanly, by turning leftover items into the new drugs, would need a
back-compatibility converter, which is C#. Without one, leftovers disappear with a load error.

## 0.4

Not planned yet. Undecided from before:

- Rename the display name to "Antibiotics+", now that it treats more than bacteria. **Keep
  `packageId` `subitan.antibiotics`**, so subscriptions, other mods' load-order rules and saves keep
  working.

## Later

- Optional support for diseases added by popular mods. First survey which common mods add
  diseases and how they progress; then cover them with patches that apply only when that mod is
  loaded (`MayRequire` / `PatchOperationFindMod`). Not planned in detail yet.

## Ideas

- Traders: confirm in game which traders already sell antibiotics through the `Drugs` category,
  and whether tech levels limit it; tune with `tradeTags` or `TraderKindDef` patches if needed.
- Work with drug policies, so sick colonists are dosed automatically.
- Resistance or overuse: diminishing returns if a colonist takes antibiotics too often.
- Translations (move player-facing strings into `Languages/`).
