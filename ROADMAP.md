# Roadmap

Where Antibiotics is headed, and why. Items move between milestones as plans change; anything
under "Ideas" is a candidate, not a commitment. [docs/DESIGN.md](docs/DESIGN.md) describes how the
mod works today.

## Released

- **0.1.2:** support for RimWorld 1.6 and 1.7.
- **0.2:** descriptions that match what the drugs do, art for each drug, and a balance pass.
- **0.3:** drugs that treat particular diseases instead of boosting immunity, and six new drugs.

## 0.4: What Doesn't Kill You

A new name, antibiotic resistance, options, and snake oil. The resistance numbers are starting guesses.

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

### Antibiotic resistance (done)

Using a lot of penicillin and tetracycline makes some new bacterial diseases resistant to them.
[docs/BALANCE.md](docs/BALANCE.md#resistance) has the numbers. Drug-resistant malaria is real, but
left out to keep this simple.

### Options (done)

A page in the game's mod options to change how strong the drugs are and how resistance works.
[docs/DESIGN.md](docs/DESIGN.md#options) says how it works.

### Snake oil (done)

An expensive cure-all that does next to nothing. It doesn't count toward resistance.

### Optional

- **Recovery:** the resistance code could also stop drugs slowing recovery once a colonist is immune.
  Decide after play-testing.
- **A chelator for toxic buildup:** pricey, and speeds up the body's own clearing instead of curing.
  Likely data only.

## Later

- Remove the Legacy drugs, a few releases after 0.3 (see [docs/DESIGN.md](docs/DESIGN.md)).
- Optional support for diseases added by popular mods. First survey which common mods add
  diseases and how they progress; then cover them with patches that apply only when that mod is
  loaded (`MayRequire` / `PatchOperationFindMod`). Not planned in detail yet.

## Ideas

- Traders: confirm in game which traders already sell antibiotics through the `Drugs` category,
  and whether tech levels limit it; tune with `tradeTags` or `TraderKindDef` patches if needed.
- Work with drug policies, so sick colonists are dosed automatically.
- Translations (move player-facing strings into `Languages/`).
