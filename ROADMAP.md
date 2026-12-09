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

## 0.3: The intended mechanic

Antibiotics slow the disease instead of boosting immunity, and only work on bacterial diseases and
parasites. This was expected to need C#, but the 1.7 game data can do all of it, so the mod stays
data only: no assembly, no Harmony.

| Disease | How the game runs it | What an antibiotic does | How (in `Patches/`) |
| --- | --- | --- | --- |
| Wound infection, plague, animal plague | Races against immunity | Slows it | The game's `severityFactorsFromHediffs` |
| Lung rot | Steady worsening, then goes away | Slows it | Same; its `SeverityPerDay` comp is swapped for an `Immunizable` one with the same rate and no immunity |
| Gut worms, muscle parasites | Go away after enough tending | May clear them | The dose gives a hidden hediff, and `RemoveIfOtherHediff` removes the parasites |

| Drug | Disease gets worse | Lasts | Chance per dose to clear parasites |
| --- | --- | --- | --- |
| Penicillin | 20% more slowly | 1 day | 20% |
| Tetracycline | 35% more slowly | 1 day | 40% |
| Luminomycin | 55% more slowly | 4 days | 100% |

Penicillin gives a colonist a shot, tetracycline usually saves them, and luminomycin is a miracle
drug. [docs/BALANCE.md](docs/BALANCE.md) has the odds behind that.

**Decided:** bacterial diseases and parasites only (malaria and viruses get their own drugs in 0.4,
mechanites maybe later). Existing saves keep loading. DLC and other mods' content is optional.

**Still to do:**

- [x] Check that RimWorld 1.4, 1.5 and 1.6 have the game features this uses. They do, going by their
  reference assemblies, except that 1.4 spells one setting differently, so it has its own
  `1.4/Patches/Parasites.xml` (see `LoadFolders.xml`).
- [x] Load a save made with 0.2 that has the old drugs, doses in progress, and bills for them.

**RimWorld 1.4 can't be tested.** We have no copy of it to run, so `1.4/Patches/Parasites.xml` is
written from its reference assembly alone. Players are told in the changelog. 1.5 and 1.6 haven't
been run either, but load the same files as 1.7.

**Known side effects:**

- The game applies the same factor to recovery. While a dose lasts, a colonist who is already immune
  also gets better more slowly (tending is not affected). The in-game reason is in
  [docs/BALANCE.md](docs/BALANCE.md): the drug makes bacteria dormant, or walls them off. Undoing it
  would need C#.
- Different antibiotics taken together stack.
- Resurrecting a colonist, and the game's other cures that look for diseases with immunity, now treat
  lung rot as one.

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

## 0.4: Antibiotics+ (anti-malarials and antivirals)

Same niche, for the non-bacterial diseases. Built on the 0.3 mechanism.

- **Anti-malarials:** malaria, and probably sleeping sickness (also a protozoan parasite in the
  real world).
- **Antivirals:** flu (+ animal flu).
- Not covered: Biotech's infant illness. Its description calls it "effects of various birth
  complications", and the game only adds it at birth, when the birth goes badly (in natural
  births and growth vats alike; `PregnancyUtility.ApplyBirthOutcome`). It isn't caught or
  spread. So it isn't bacterial, viral or mechanite, and no drug in this mod should target it.
  It also progresses by a fourth mechanism (severity phases that change at random,
  `HediffComp_RandomizeSeverityPhases`).
- Undecided: whether the glitterworld tier covers everything.
- Rename the display name to "Antibiotics+". **Keep `packageId` `subitan.antibiotics`**, so
  subscriptions, other mods' load-order rules and saves keep working.

## Later

- Mechanites (fibrous, sensory): a separate, glitterworld-tier treatment.
- Optional support for diseases added by popular mods. First survey which common mods add
  diseases and how they progress; then cover them with patches that apply only when that mod is
  loaded (`MayRequire` / `PatchOperationFindMod`). Not planned in detail yet.

## Ideas

- Traders: confirm in game which traders already sell antibiotics through the `Drugs` category,
  and whether tech levels limit it; tune with `tradeTags` or `TraderKindDef` patches if needed.
- Work with drug policies, so sick colonists are dosed automatically.
- Resistance or overuse: diminishing returns if a colonist takes antibiotics too often.
- Translations (move player-facing strings into `Languages/`).
