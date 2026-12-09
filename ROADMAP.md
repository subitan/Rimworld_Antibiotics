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

## 0.3: The intended mechanic (needs C#)

Neither of the two stated goals can be done in XML: the game has no stat for how fast a disease
progresses, and `ImmunityGainSpeed` applies to every disease at once. This milestone adds the
mod's first assembly.

**Decided:**

- **No Harmony unless it becomes necessary.** Keep "no dependencies other than the base game".
- **Scope: bacterial infections and parasites, not mechanites** (mechanites maybe later).
  Malaria and viral diseases get their own drugs in 0.4.
- **Saves:** existing saves must keep loading. The current drugs become legacy items that are
  used up, not converted (see "Legacy drugs" below).
- **DLC and other mods' content is optional and non-breaking.** Every disease targeted so far is
  in Core (wound infection, plague, lung rot, gut worms, muscle parasites, malaria, sleeping
  sickness, flu, and the animal variants `Animal_Plague` and `Animal_Flu`). Anything that touches
  a DLC's or another mod's defs goes in patches that apply only when that content is loaded
  (`MayRequire` / `PatchOperationFindMod`), so the mod loads cleanly with or without it.

**How each target disease progresses** (from the 1.7 data). The game uses three mechanisms, so
the drug needs a different effect for each:

| Disease | Mechanism in game | What the antibiotic should do |
| --- | --- | --- |
| Wound infection, plague (+ animal plague) | Immunity race (`HediffComp_Immunizable`) | Slow the severity gain until the pawn becomes immune |
| Lung rot ("a bacterial disease" in its description) | Steady severity gain (`HediffComp_SeverityPerDay`), then goes away after a set time (`Disappears`) | Slow the severity gain |
| Gut worms, muscle parasites | No progression; cleared by enough tending (`HediffComp_TendDuration`) | Help clear them: count toward tend quality, or clear faster |

**Approach, without Harmony:** an XML patch swaps the targeted diseases' progression comp for a
subclass in this mod, which overrides the rate (`SeverityChangePerDay`) when an antibiotic is
active. Because the rate changes where the game computes it, the health tab, the immunity-race
readout and the lethal-severity check all see the slowed rate. The list of targeted diseases
lives in XML patches, so it can be tuned and extended for other mods' diseases.

- To verify first: that `HediffComp_Immunizable` and `HediffComp_SeverityPerDay` are subclassable
  and that `SeverityChangePerDay` can be overridden in 1.6 and 1.7, and how the parasites'
  accumulated tend quality can be reached.
- Fallback, still without Harmony: a comp on the antibiotic's own hediff that subtracts back
  part of each targeted disease's severity gain. It's less accurate: it acts after the game has
  already applied the rise, the health tab shows the unslowed rate, and near the lethal
  threshold the disease can kill before the correction runs.
- Harmony would only be needed if the overrides aren't possible, or to coexist with another mod
  that swaps the same comp on the same disease (Harmony patches stack; class swaps don't).

Also in 0.3:

- Rewrite the descriptions to match the new mechanic.
- Legacy drugs (below).
- Build pipeline: compile in CI, ship per-version `Assemblies` folders with a `LoadFolders.xml`
  when 1.6 and 1.7 need different builds, and extend the release gate to cover it.

### Legacy drugs

The new drugs get new defNames. The current three stay in the mod, unchanged in behaviour, as
legacy items: existing stock keeps working, but nothing makes more of them, so they are used up
and then gone.

Keep all legacy handling as isolated as possible: legacy defs, patches and converters in their
own files (for example `Defs/Legacy/` and a separate namespace in the assembly), with nothing in
the new mechanism depending on them, so final removal is deleting those files.

- **Keep** their ThingDefs and effect hediffs under the same defNames (`Penicillin`,
  `Tetracycline`, `Luminomycin`, `BasicAntibioticEffect`, `AdvancedAntibioticEffect`,
  `GlitterworldAntibioticEffect`). Saves load with no conversion, and colonists who are mid-dose
  finish the dose.
- **Relabel** them "Penicillin (Legacy)" and so on, and say in the description that they've been
  replaced and what by.
- **Stop new supply:**
  - Remove their `recipeMaker`, so there are no recipes to craft them.
  - Traders: they're in the `Drugs` thing category, which several Core and Royalty traders stock
    by category, so traders probably sell them today. Set `tradeability` to `Sellable`: colonists
    can still sell their stock, but traders never generate it.
  - Check the other ways items appear and exclude the legacy drugs there too: quest rewards,
    ancient caches and other loot, and pawn inventories.
- **Saved bills:** a colony's existing bills to make the old drugs would point at removed
  recipes. Map the old recipe defNames to the new drugs' recipes with a back-compatibility
  converter (`BackCompatibilityConverter`, C#), so those bills switch to the new drug instead of
  erroring.
- **Research:** keep the research projects' defNames and point them at the new recipes, so
  research already done in a save still counts.
- **Final removal**, a few releases later: delete the legacy defs and add a converter that maps
  any leftover legacy items to the new drugs, so the oldest saves still load.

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
