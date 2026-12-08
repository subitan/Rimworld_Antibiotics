# Roadmap

Where Antibiotics is headed, and why. Items move between milestones as plans change; anything
under "Ideas" is a candidate, not a commitment.

## Where things stand (December 2026)

- Workshop: 140 subscribers, 11 favourites, in 49 collections; no ratings yet. No bug reports or
  discussion threads.
- Live release (Jul 2025) supports 1.4–1.6. Three drugs: Penicillin, Tetracycline and
  Luminomycin, each giving a short boost to `ImmunityGainSpeed` against *every* disease.
- The stated direction (Workshop description and the author's Dec 2024 comment) is different:
  **slow the disease's progress so the colonist has more time to gain immunity**, and **limit
  the effect to infections and parasites**. The immunity boost was a stand-in for the first
  release, because the preferred mechanic ran into problems.
- Player feedback so far:
  - Confusion about what the drugs do: the descriptions say they "reduce the progress of
    infection", but they actually raise immunity gain (Dec 2024 comment). Still unfixed.
  - Interest in using them against malaria (Apr 2026 comment), which raises the question of
    which diseases antibiotics should cover.

## 0.1.2: RimWorld 1.6 and 1.7

- [x] Mark compatible with 1.6 and 1.7 (#1).
- [x] Static validation in CI, and an in-game release gate (#2, `RELEASE.md`).
- [ ] Spawn and use the three drugs in game on 1.7 (`RELEASE.md` step 4).
- [ ] Commit or set aside the in-progress Penicillin art, then run the gate on a clean tree.
- [ ] Release; add 1.7 to the Workshop tags.

## 0.2: Say what it does (data only)

Make the mod honest and polished before changing how it works.

- Rewrite the descriptions to match the current mechanic: `About.xml`, the three drugs, the
  shared hediff description ("Reduces the progress of infection"), and the Workshop page.
- Fix copy-paste and typo text: Luminomycin's description ends with Tetracycline's paragraph;
  Tetracycline's is missing a verb; the Workshop page spells "Lunimomycin".
- Art: distinct textures for each drug (all three currently share placeholder art); remove the
  stray `Textures/Penicillin_a.png`.
- Balance pass. Today Penicillin gives +5% immunity gain for 1 day, Tetracycline +25% for 1 day,
  and Luminomycin +100% for 4 days. Compare with vanilla medicine and Penoxycyline on cost and
  research; consider `listOrder`, `possessionCount`, `techLevel`, and `descriptionHyperlinks`
  to the effect hediffs.

## 0.3: The intended mechanic (needs C#)

Neither of the two stated goals can be done in XML: the game has no stat for how fast a disease
progresses, and `ImmunityGainSpeed` applies to every disease at once. This milestone adds the
mod's first assembly.

**Decided:**

- **No Harmony unless it becomes necessary.** Keep "no dependencies other than the base game".
- **Scope: bacterial infections and parasites, not mechanites** (mechanites maybe later).
  Malaria and viral diseases get their own drugs in 0.4.
- **Saves:** existing saves must keep loading. Once there's code, use a deprecation cycle: old
  saves load and are migrated, new saves are written with the new defs, and the old defs are
  removed a few releases later.

**How each target disease progresses** (from the 1.7 data). The game uses three mechanisms, so
the drug needs a different effect for each:

| Disease | Mechanism in game | What the antibiotic should do |
| --- | --- | --- |
| Wound infection, plague (+ animal plague) | Immunity race (`HediffComp_Immunizable`) | Slow the severity gain while untreated by immunity |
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
- Back-compatibility: keep the effect hediffs' defNames, or migrate them on load with a
  back-compatibility converter as part of the deprecation cycle.
- Build pipeline: compile in CI, ship per-version `Assemblies` folders with a `LoadFolders.xml`
  when 1.6 and 1.7 need different builds, and extend the release gate to cover it.

## 0.4: Antibiotics+ (anti-malarials and antivirals)

Same niche, for the non-bacterial diseases. Built on the 0.3 mechanism.

- **Anti-malarials:** malaria, and probably sleeping sickness (also a protozoan parasite in the
  real world).
- **Antivirals:** flu (+ animal flu).
- Undecided: Biotech's infant illness (pathogen not stated), and whether the glitterworld tier
  covers everything.
- Rename the display name to "Antibiotics+". **Keep `packageId` `subitan.antibiotics`**, so
  subscriptions, other mods' load-order rules and saves keep working.

## Later

- Mechanites (fibrous, sensory): a separate, glitterworld-tier treatment.
- Optional support for diseases added by popular mods. First survey which common mods add
  diseases and how they progress; then cover them with patches that apply only when that mod is
  loaded (`MayRequire` / `PatchOperationFindMod`). Not planned in detail yet.

## Ideas

- Traders stock antibiotics (a `TraderKindDef` patch), so colonies without research can buy them.
- Work with drug policies, so sick colonists are dosed automatically.
- Resistance or overuse: diminishing returns if a colonist takes antibiotics too often.
- Translations (move player-facing strings into `Languages/`).
