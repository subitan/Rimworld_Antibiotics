# Roadmap

Where Antibiotics is headed, and why. Items move between milestones as plans change; anything
under "Ideas" is a candidate, not a commitment. [docs/DESIGN.md](docs/DESIGN.md) describes how the
mod works today.

## Released

- **0.1.2:** support for RimWorld 1.6 and 1.7.
- **0.2:** descriptions that match what the drugs do, art for each drug, and a balance pass.
- **0.3:** drugs that treat particular diseases instead of boosting immunity, and six new drugs.

## 0.4: What Doesn't Kill You

A new name, antibiotic resistance, and snake oil. The numbers are starting guesses.

### The new name

**What Doesn't Kill You: Antibiotics & Medicines**, with the tagline *"Take two and call me in the
mourning."* It has two meanings: the drugs keep colonists alive long enough to get stronger, and
resistance does the same for the bacteria.

**Keep `packageId` `subitan.antibiotics`**, so subscriptions, other mods' load-order rules and saves
keep working. The research tab and the drugs' names don't change.

Draft opening for the description:

> *Take two and call me in the mourning.*
>
> Antibiotics, medicaments and curatives for the ailing colonist, from humble penicillin to
> glitterworld miracles. None of them replaces a good doctor, but they might buy your colonists
> enough time to pull through.
>
> Use them wisely: what doesn't kill the bacteria makes them stronger, too. And should a trader
> offer you snake oil, we make no claims.

### Antibiotic resistance

On a resistant strain, each of the cheaper antibiotics drops a tier:

| | Normal strain | Resistant strain |
| --- | --- | --- |
| Penicillin | Slows 20% | No effect |
| Tetracycline | Slows 35% | Slows 20% |
| Luminomycin | Slows 55% | Slows 55% |

- **Cause:** the colony keeps one count of penicillin and tetracycline doses. A dose counts triple
  if the person has nothing it treats. Luminomycin doesn't count.
- **Chance:** none until about 30 doses, then it rises to at most 15% of new bacterial diseases.
- **Fading:** the count halves each year without use.
- **Visibility:** the strain is decided when the colonist falls ill, and the disease is labeled
  "(resistant)". The first one sends a letter.
- **Only bacterial diseases.** Drug-resistant malaria is real, but left out to keep this simple.

**How:** this needs the mod's first C#, but no Harmony. A patch points each bacterial disease's
`Immunizable` comp at a subclass of the game's own (its `HediffComp_ImmunizableToxic` works the same
way), which rolls the strain and adjusts the drug's effect. Doses are best counted from the drug's
hediff, because the ingestion method changed after 1.4. The base classes are the same in 1.4-1.7.

### Snake oil

An expensive cure-all that does next to nothing. Colonists can make it and sell it, and traders will
happily sell it to you.

- **Placebo effect:** immunity builds 2% faster for a day, whatever the disease. Data only.
- **Made from** beer and chemfuel, with no research beyond brewing and drug production. No snakes are
  involved.
- **Price:** about 60 silver, with enough work that it earns less per hour than flake.
- It doesn't count toward resistance.

### Optional

- **Recovery:** the resistance code could also stop drugs slowing recovery once a colonist is immune.
  Decide after play-testing.
- **A chelator for toxic buildup:** pricey, and speeds up the body's own clearing instead of curing.
  Likely data only.

## Later

- Optional support for diseases added by popular mods. First survey which common mods add
  diseases and how they progress; then cover them with patches that apply only when that mod is
  loaded (`MayRequire` / `PatchOperationFindMod`). Not planned in detail yet.

## Ideas

- Traders: confirm in game which traders already sell antibiotics through the `Drugs` category,
  and whether tech levels limit it; tune with `tradeTags` or `TraderKindDef` patches if needed.
- Work with drug policies, so sick colonists are dosed automatically.
- Translations (move player-facing strings into `Languages/`).
